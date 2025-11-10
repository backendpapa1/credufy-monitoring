# AI Proctoring System

A real-time AI-powered proctoring system that detects suspicious activities during remote exams using webcam-based behavior detection.

## Features

- **Face Detection**: Monitors presence/absence and multiple faces
- **Gaze Tracking**: Detects if user is looking away from screen
- **Eye State Monitoring**: Identifies prolonged eye closure (possible dozing)
- **Object Detection**: Basic detection of phones or unauthorized objects
- **Real-time Processing**: Uses Redis for frame processing
- **External Webhook Integration**: Sends all detections to configurable webhook

## Prerequisites

- Python 3.8+
- Redis Server
- Webcam
- OpenCV dependencies:
  ```bash
  # Ubuntu/Debian
  sudo apt-get update && sudo apt-get install -y \
      libsm6 \
      libxext6 \
      libxrender-dev \
      libgl1-mesa-glx
  ```

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd monitoring
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment variables:
   ```bash
   cp config.env .env
   # Edit .env with your settings
   ```

## Configuration

Update `.env` with your settings:

```env
# Redis configuration
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# External webhook URL
WEBHOOK_URL=http://your-webhook-url/endpoint

# Worker settings
WORKER_POLL_INTERVAL=0.2
DEBUG_MODE=false
SAVE_DEBUG_FRAMES=false
DEBUG_OUTPUT_DIR=debug_frames
```

## Running the System

1. Start Redis server:
   ```bash
   redis-server
   ```

2. Start the API server:
   ```bash
   uvicorn api.main:app --reload
   ```

3. Start the worker:
   ```bash
   python worker/main.py
   ```

4. (Optional) Run the test script:
   ```bash
   python examples/test_detection.py
   ```

## Architecture

### Components

1. **API Server (FastAPI)**
   - Receives frames from clients
   - Enqueues frames to Redis
   - Manages exam sessions

2. **Worker Service**
   - Consumes frames from Redis
   - Runs detection algorithms
   - Sends results to webhook
   - Enqueues actions back to Redis

3. **Detection Modules**
   - `GazeDetector`: Head pose estimation
   - `EyeDetector`: Eye state monitoring
   - `ObjectDetector`: Phone/object detection

### Data Flow

1. Client captures webcam frame
2. Frame sent to API endpoint
3. API enqueues frame to Redis
4. Worker processes frame through detectors
5. Detections sent to webhook
6. Actions enqueued back to Redis

## Detection Types

| Type | Description | Severity |
|------|-------------|----------|
| `no_face` | No face detected in frame | High |
| `multiple_faces` | Multiple faces detected | High |
| `looking_away` | User not looking at screen | Medium |
| `eyes_closed` | Prolonged eye closure | Medium/High |
| `phone_detected` | Phone-like object detected | High |

## Development

### Adding New Detectors

1. Create new detector in `worker/detectors/`
2. Implement required methods:
   - Detection logic
   - Debug visualization
3. Update `worker/detectors/__init__.py`
4. Import and use in `worker/main.py`

### Debug Mode

Enable debug mode in `.env`:
```env
DEBUG_MODE=true
SAVE_DEBUG_FRAMES=true
```

Debug frames will be saved to `DEBUG_OUTPUT_DIR` with annotations.

## Testing

Run the example script to test the system:
```bash
python examples/test_detection.py
```

This will:
1. Open your webcam
2. Send frames to the API
3. Display the video feed
4. Press 'q' to quit

## Webhook Format

Detections are sent as JSON:
```json
{
  "session_id": "string",
  "user_id": "string",
  "timestamp": "ISO-8601 string",
  "detection": {
    "type": "string",
    "severity": "string",
    "description": "string",
    "confidence": "float",
    "metadata": {}
  }
}
```

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

[Your License Here]