import redis
import os
from dotenv import load_dotenv
load_dotenv()

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)


FRAME_QUEUE = "proctor.frames"
ACTION_QUEUE = "proctor.actions"

redis_client = redis.StrictRedis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    password=REDIS_PASSWORD,
    decode_responses=True
)

def enqueue_frame(frame_data):
    """
    Enqueue a frame into the Redis frame queue.

    Args:
        frame_data (dict): The frame data to enqueue.
    """
    redis_client.rpush(FRAME_QUEUE, frame_data)

def enqueue_action(action_data):
    """
    Enqueue an action into the Redis action queue.

    Args:
        action_data (dict): The action data to enqueue.
    """
    redis_client.rpush(ACTION_QUEUE, action_data)

def dequeue_frame():
    """
    Dequeue a frame from the Redis frame queue.

    Returns:
        dict: The dequeued frame data, or None if the queue is empty.
    """
    return redis_client.lpop(FRAME_QUEUE)

def dequeue_action():
    """
    Dequeue an action from the Redis action queue.

    Returns:
        dict: The dequeued action data, or None if the queue is empty.
    """
    return redis_client.lpop(ACTION_QUEUE)
