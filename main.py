import os
from datetime import datetime, timedelta
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables
load_dotenv()

app = FastAPI(title="Contest & Internship Calendar API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or specify e.g. ["http://localhost:3000", "https://yourapp.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGODB_URI = os.getenv("MONGODB_URI")
if not MONGODB_URI:
    raise ValueError("MONGODB_URI not found in environment variables")

client = AsyncIOMotorClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=30000,
    connectTimeoutMS=30000,
    socketTimeoutMS=30000
)

db = client.calendar_db
events_collection = db.events

# CLIST API configuration
CLIST_URL = "https://clist.by/api/v4/contest/"

def clist_params(limit: int = 50, upcoming_only: bool = True, days_ago: int = None) -> dict:
    """Helper function to build CLIST API parameters"""
    p = {
        "limit": limit,
        "order_by": "-start",
        "username": os.getenv("CLIST_USERNAME"),
        "api_key": os.getenv("CLIST_TOKEN"),
    }
    
    if upcoming_only:
        p["start__gt"] = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    elif days_ago is not None:
        # Filter contests from X days ago to now
        p["start__gte"] = (datetime.utcnow() - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    
    return p

# Pydantic models
class Event(BaseModel):
    title: str
    date: datetime
    endDate: Optional[datetime] = None
    duration: Optional[int] = None
    url: Optional[str] = None
    category: str  # "DSA", "ML", "Internship"
    platform: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    tags: list[str] = []
    lastUpdated: datetime = datetime.utcnow()
    userAdded: bool = False

class EventResponse(BaseModel):
    id: str
    title: str
    date: datetime
    endDate: Optional[datetime] = None
    duration: Optional[int] = None
    url: Optional[str] = None
    category: str
    platform: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    tags: list[str] = []
    lastUpdated: datetime
    userAdded: bool = False

# API Endpoints
@app.get("/")
async def root():
    return {"message": "Contest & Internship Calendar API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Check if the API and database are working"""
    try:
        await client.admin.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

@app.get("/events", response_model=list[EventResponse])
async def get_events(category: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None, search: Optional[str] = None, limit: int = 200):
    """Get all events, with optional filters for category, date range, and search"""
    query = {}
    if category:
        query["category"] = category
    if start_date:
        query["date"] = {"$gte": datetime.fromisoformat(start_date)}
    if end_date:
        if "date" in query:
            query["date"]["$lte"] = datetime.fromisoformat(end_date)
        else:
            query["date"] = {"$lte": datetime.fromisoformat(end_date)}
    if search:
        query["$or"] = [{"title": {"$regex": search, "$options": "i"}}, {"description": {"$regex": search, "$options": "i"}}]
    
    try:
        cursor = events_collection.find(query).limit(limit)
        events = await cursor.to_list(length=limit)
        result = []
        for event in events:
            event_dict = {k: v for k, v in event.items() if k != "_id"}
            event_dict["id"] = str(event["_id"])
            result.append(event_dict)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching events: {str(e)}")

@app.post("/events")
async def add_event(event: Event):
    """Add a new user event"""
    try:
        event.userAdded = True
        event.lastUpdated = datetime.utcnow()
        result = await events_collection.insert_one(event.dict())
        
        if result.inserted_id:
            return {
                "message": "Event added successfully", 
                "id": str(result.inserted_id)
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to insert event")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error adding event: {str(e)}")

@app.get("/refresh-contests")
async def refresh_contests(limit: int = 200, upcoming_only: bool = False, days_ago: int = 10):
    """Fetch and add contests from CLIST API (includes contests from the past X days)"""
    try:
        # Check if CLIST credentials are configured
        if not os.getenv("CLIST_USERNAME") or not os.getenv("CLIST_TOKEN"):
            raise HTTPException(status_code=500, detail="CLIST credentials not configured in environment")

        # Build request parameters
        params = clist_params(limit=limit, upcoming_only=upcoming_only, days_ago=days_ago)

        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(CLIST_URL, params=params)
        
        if r.status_code != 200:
            raise HTTPException(r.status_code, r.text)

        contests = r.json().get("objects", [])

        # De-duplicate and insert (minimal)
        existing = {d["url"] async for d in events_collection.find({}, {"url": 1}) if d.get("url")}
        new_events = []
        
        for c in contests:
            if len(new_events) >= limit:
                break
            if c.get("href") in existing:
                continue
            
            # Safe date parsing
            try:
                start_date = datetime.fromisoformat(c["start"])
            except Exception:
                start_date = datetime.utcnow()
            
            end_date = None
            try:
                if c.get("end"):
                    end_date = datetime.fromisoformat(c["end"])
            except Exception:
                pass
            
            # Determine category based on platform
            platform = c.get("resource", "")
            if any(p in platform.lower() for p in ["codeforces", "leetcode", "atcoder", "codechef"]):
                category = "DSA"
            elif "kaggle" in platform.lower():
                category = "ML"
            else:
                category = "Contest"
            
            new_events.append(
                Event(
                    title=c.get("event", "Unknown Contest"),
                    date=start_date,
                    endDate=end_date,
                    duration=c.get("duration"),
                    url=c.get("href"),
                    category=category,
                    platform=platform,
                    description=c.get("event", ""),
                    location="Online",
                    lastUpdated=datetime.utcnow(),
                    userAdded=False,
                ).dict()
            )
        
        if new_events:
            await events_collection.insert_many(new_events)
        
        return {"added": len(new_events), "total_fetched": len(contests)}

    except Exception as e:
        print(f"ERROR in refresh_contests: {str(e)}")  # Log to terminal for debugging
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/events/{event_id}")
async def delete_event(event_id: str):
    """Delete an event (only user-added events)"""
    try:
        from bson import ObjectId
        result = await events_collection.delete_one({
            "_id": ObjectId(event_id),
            "userAdded": True
        })
        
        if result.deleted_count:
            return {"message": "Event deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Event not found or cannot be deleted")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting event: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
