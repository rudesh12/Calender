# Contest & Internship Calendar API

![FastAPI](https://img.shields.io/badge/FastAPI-0.100.0+-blue?style=flat&logo=fastapi)
![Python](https://img.shields.io/badge/python-3.9+-blue.svg?logo=python)
![MongoDB](https://img.shields.io/badge/MongoDB-green?style=flat&logo=mongodb)

A FastAPI-based backend service that manages programming contests and internship opportunities calendar data.

## Overview

This API provides endpoints to manage and retrieve information about upcoming programming contests, machine learning challenges, and internship opportunities. It integrates with the CLIST API to automatically fetch programming contest information and stores everything in MongoDB for quick retrieval.

## Features

- 📅 Fetch programming contests from CLIST API
- 💾 Store and retrieve events from MongoDB
- 🔍 Filter events by category, date range, and search terms
- ➕ Add user-created events
- 🗑️ Delete user-added events
- 🔄 Auto-refresh contest data
- 🔒 Validation of event data

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root endpoint with API information |
| GET | `/health` | Health check endpoint to verify API and database connectivity |
| GET | `/events` | Retrieve events with optional filters (category, date range, search) |
| POST | `/events` | Add a new user event |
| GET | `/refresh-contests` | Fetch and store the latest contests from CLIST API |
| DELETE | `/events/{event_id}` | Delete a user-added event |

## Technical Stack

- **FastAPI**: Web framework for building the API
- **MongoDB** (via Motor): Async database for storing events
- **HTTPX**: Async HTTP client for external API calls
- **Pydantic**: Data validation and settings management
- **Python-dotenv**: Environment variable management

## Prerequisites

- Python 3.9 or higher
- MongoDB instance (local or remote)
- CLIST API credentials (for fetching contest data)

## Installation

1. Clone the repository
    ```bash
    git clone <repository-url>
    cd Calender
    ```

2. Create a virtual environment
    ```bash
    python -m venv env
    source env/bin/activate  # On Windows: env\Scripts\activate
    ```

3. Install dependencies
    ```bash
    pip install -r requirements.txt
    ```

4. Create a `.env` file with the following variables
    ```
    MONGODB_URI=your_mongodb_connection_string
    CLIST_USERNAME=your_clist_username
    CLIST_TOKEN=your_clist_api_token
    ```

## Running the Application

Start the application with:

```bash
uvicorn main:app --reload
```

The API will be available at http://localhost:8000

## API Documentation

Once the application is running, you can access:

- Interactive API documentation (Swagger UI): http://localhost:8000/docs
- Alternative API documentation (ReDoc): http://localhost:8000/redoc

## Event Model

Events in the system have the following structure:

```python
{
    "title": "Event title",
    "date": "2023-06-30T18:00:00Z",
    "endDate": "2023-06-30T20:00:00Z",
    "duration": 7200,  # Duration in seconds
    "url": "https://contest-url.com",
    "category": "DSA",  # "DSA", "ML", "Contest", "Internship"
    "platform": "LeetCode",
    "description": "Weekly contest",
    "location": "Online",
    "tags": ["algorithms", "data structures"],
    "lastUpdated": "2023-06-28T12:00:00Z",
    "userAdded": false  # Whether added by a user or fetched from CLIST
}
```

## Usage Examples

### Get all upcoming DSA contests

```bash
curl -X GET "http://localhost:8000/events?category=DSA"
```

### Add a new event

```bash
curl -X POST "http://localhost:8000/events" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Google Summer Internship",
    "date": "2023-09-01T00:00:00Z",
    "category": "Internship",
    "platform": "Google",
    "description": "Summer internship opportunity",
    "location": "Remote",
    "tags": ["internship", "google"]
  }'
```

### Refresh contest data from CLIST

```bash
curl -X GET "http://localhost:8000/refresh-contests"
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `MONGODB_URI` | MongoDB connection string |
| `CLIST_USERNAME` | Username for CLIST API |
| `CLIST_TOKEN` | API key for CLIST API |

## Event Categories

- **DSA**: Data Structures & Algorithms contests
- **ML**: Machine Learning competitions
- **Contest**: General programming contests
- **Internship**: Internship opportunities

## Troubleshooting

- If you encounter connection issues with MongoDB, ensure your connection string is correct and that your IP is whitelisted in MongoDB Atlas.
- For CLIST API issues, verify your credentials and check if you have exceeded API rate limits.
- If the application fails to start, check for proper Python version and installation of all dependencies.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
