from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import redis
import json
from dotenv import load_dotenv
load_dotenv()

# Redis Configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
FRAME_QUEUE = "proctor.frames"

redis_client = redis.StrictRedis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True
)

app = FastAPI(title="AI Proctoring API")

class FramePayload(BaseModel):
    session_id: str
    user_id: str
    timestamp: str
    frame_data: str
    metadata: dict = {}

@app.post("/frames")
async def receive_frame(
    session_id: str = Form(...),
    user_id: str = Form(...),
    timestamp: str = Form(...),
    frame_data: UploadFile = File(...),
    metadata: str = Form("{}")  # optional, but must be string when sent
):
    """
    Receives a webcam frame (as image file) and enqueues it into Redis.
    """
    try:
        # Read image file as bytes
        image_bytes = await frame_data.read()
        # Optionally encode to base64 to match your worker expectation
        import base64
        frame_data_b64 = base64.b64encode(image_bytes).decode("utf-8")

        # Parse metadata, if provided
        try:
            metadata_dict = json.loads(metadata)
        except Exception:
            metadata_dict = {}

        frame_dict = {
            "session_id": session_id,
            "user_id": user_id,
            "timestamp": timestamp,
            "frame_data": frame_data_b64,
            "metadata": metadata_dict,
        }

        redis_client.rpush(FRAME_QUEUE, json.dumps(frame_dict))
        return JSONResponse(content={"status": "success", "message": "Frame enqueued."})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to enqueue frame: {str(e)}")

@app.get("/")
async def root():
    return {"message": "AI Proctoring API is running."}
