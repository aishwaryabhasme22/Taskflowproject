import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from main import process_event, EventHandler


@pytest.mark.asyncio
async def test_process_valid_task_created():
    redis_mock = AsyncMock()
    message = json.dumps({"event": "task_created", "task_id": 1, "project_id": 2})
    with patch("main.AsyncSessionLocal") as mock_session:
        mock_db = AsyncMock()
        mock_session.return_value.__aenter__.return_value = mock_db
        await process_event(message, redis_mock)
    redis_mock.lpush.assert_not_called()


@pytest.mark.asyncio
async def test_process_invalid_json():
    redis_mock = AsyncMock()
    await process_event("not-valid-json{{{", redis_mock)
    redis_mock.lpush.assert_called_once()
    args = redis_mock.lpush.call_args[0]
    assert args[0] == "task_notifications:dead"


@pytest.mark.asyncio
async def test_process_missing_event():
    redis_mock = AsyncMock()
    message = json.dumps({"task_id": 1})
    with patch("main.AsyncSessionLocal") as mock_session:
        mock_db = AsyncMock()
        mock_session.return_value.__aenter__.return_value = mock_db
        await process_event(message, redis_mock)
    redis_mock.lpush.assert_not_called()


@pytest.mark.asyncio
async def test_event_handler_dispatch_unknown():
    db_mock = AsyncMock()
    handler = EventHandler(db_mock)
    await handler.dispatch("unknown_event", {"foo": "bar"})


@pytest.mark.asyncio
async def test_event_handler_task_updated_done():
    db_mock = AsyncMock()
    handler = EventHandler(db_mock)
    with patch.object(handler, "_on_task_completed", new_callable=AsyncMock) as mock_complete:
        await handler.handle_task_updated({"task_id": 5, "new_status": "done"})
        mock_complete.assert_called_once_with(5)


@pytest.mark.asyncio
async def test_event_handler_task_updated_not_done():
    db_mock = AsyncMock()
    handler = EventHandler(db_mock)
    with patch.object(handler, "_on_task_completed", new_callable=AsyncMock) as mock_complete:
        await handler.handle_task_updated({"task_id": 5, "new_status": "in_progress"})
        mock_complete.assert_not_called()
