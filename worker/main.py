import asyncio
import json
import logging
import signal
from datetime import datetime, timezone

import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, update
from sqlalchemy.orm import DeclarativeBase, Column, Integer, String, Boolean, DateTime, ForeignKey, Enum, Text, Table
from sqlalchemy.sql import func

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("taskflow-worker")

import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost:5432/taskflow")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
QUEUE_NAME = "task_notifications"
DEAD_LETTER_QUEUE = "task_notifications:dead"
MAX_RETRIES = 3

engine = create_async_engine(DATABASE_URL, pool_size=5, max_overflow=10)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

shutdown_event = asyncio.Event()


def handle_shutdown(sig, frame):
    logger.info(f"Received signal {sig}, shutting down gracefully...")
    shutdown_event.set()


signal.signal(signal.SIGTERM, handle_shutdown)
signal.signal(signal.SIGINT, handle_shutdown)


class EventHandler:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def handle_task_created(self, payload: dict):
        task_id = payload["task_id"]
        project_id = payload["project_id"]
        logger.info(f"Task created: task_id={task_id} project_id={project_id}")

    async def handle_task_updated(self, payload: dict):
        task_id = payload["task_id"]
        new_status = payload.get("new_status")
        logger.info(f"Task updated: task_id={task_id} new_status={new_status}")

        if new_status == "done":
            await self._on_task_completed(task_id)

    async def _on_task_completed(self, task_id: int):
        logger.info(f"Task {task_id} marked done — running completion hook")

    async def dispatch(self, event: str, payload: dict):
        handler = getattr(self, f"handle_{event}", None)
        if handler:
            await handler(payload)
        else:
            logger.warning(f"No handler for event: {event}")


async def process_event(raw_message: str, redis: aioredis.Redis):
    try:
        payload = json.loads(raw_message)
        event = payload.pop("event", None)
        if not event:
            logger.warning(f"Message missing 'event' field: {raw_message}")
            return

        async with AsyncSessionLocal() as db:
            handler = EventHandler(db)
            await handler.dispatch(event, payload)
            await db.commit()

        logger.info(f"Processed event: {event}")

    except json.JSONDecodeError:
        logger.error(f"Invalid JSON in message: {raw_message}")
        await redis.lpush(DEAD_LETTER_QUEUE, raw_message)
    except Exception as e:
        logger.exception(f"Error processing message: {e}")
        await redis.lpush(DEAD_LETTER_QUEUE, raw_message)


async def run_worker():
    logger.info("Worker starting up...")
    redis = aioredis.from_url(REDIS_URL, decode_responses=True)

    try:
        await redis.ping()
        logger.info("Connected to Redis")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise

    logger.info(f"Listening on queue: {QUEUE_NAME}")

    while not shutdown_event.is_set():
        try:
            result = await redis.brpop(QUEUE_NAME, timeout=2)
            if result:
                _, message = result
                logger.debug(f"Received message: {message}")
                await process_event(message, redis)
        except aioredis.RedisError as e:
            logger.error(f"Redis error: {e}")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            break

    await redis.aclose()
    logger.info("Worker shut down cleanly")


if __name__ == "__main__":
    asyncio.run(run_worker())
