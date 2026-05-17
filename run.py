"""
NexusAI Runner - Entry point for the Level 100 platform
"""
import uvicorn
from fastapi.staticfiles import StaticFiles
from app.main import app
import os

# Create static directory if it doesn't exist
if not os.path.exists("static"):
    os.makedirs("static")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Serve index.html at root
from fastapi.responses import FileResponse

@app.get("/", include_in_schema=False)
async def serve_index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    print("🚀 NexusAI Level 100 Starting...")
    print("Visit http://localhost:8000 to start chatting")
    uvicorn.run(app, host="0.0.0.0", port=8000)
