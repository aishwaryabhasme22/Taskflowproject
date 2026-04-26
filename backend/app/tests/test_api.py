import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.main import app
from app.core.database import get_db, Base
from app.core.config import settings

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_headers(client):
    await client.post("/api/auth/register", json={
        "email": "test@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "password": "securepass123",
    })
    resp = await client.post(
        "/api/auth/login",
        params={"email": "test@example.com", "password": "securepass123"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register(client):
    resp = await client.post("/api/auth/register", json={
        "email": "new@example.com",
        "username": "newuser",
        "full_name": "New User",
        "password": "securepass123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new@example.com"
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    payload = {"email": "dup@example.com", "username": "user1", "full_name": "U", "password": "pass1234"}
    await client.post("/api/auth/register", json=payload)
    payload["username"] = "user2"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_login(client):
    await client.post("/api/auth/register", json={
        "email": "login@example.com", "username": "loginuser",
        "full_name": "Login User", "password": "securepass123",
    })
    resp = await client.post("/api/auth/login", params={
        "email": "login@example.com", "password": "securepass123"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_get_me(client, auth_headers):
    resp = await client.get("/api/users/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_create_project(client, auth_headers):
    resp = await client.post("/api/projects/", json={
        "name": "Test Project", "description": "A test project"
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test Project"


@pytest.mark.asyncio
async def test_create_and_list_tasks(client, auth_headers):
    proj = await client.post("/api/projects/", json={"name": "P1"}, headers=auth_headers)
    project_id = proj.json()["id"]

    resp = await client.post("/api/tasks/", json={
        "title": "My Task",
        "project_id": project_id,
        "priority": "high",
    }, headers=auth_headers)
    assert resp.status_code == 201
    assert resp.json()["title"] == "My Task"

    list_resp = await client.get(f"/api/tasks/?project_id={project_id}", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1


@pytest.mark.asyncio
async def test_update_task_status(client, auth_headers):
    proj = await client.post("/api/projects/", json={"name": "P2"}, headers=auth_headers)
    project_id = proj.json()["id"]
    task = await client.post("/api/tasks/", json={
        "title": "Task to move", "project_id": project_id
    }, headers=auth_headers)
    task_id = task.json()["id"]

    resp = await client.patch(f"/api/tasks/{task_id}", json={"status": "in_progress"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"


@pytest.mark.asyncio
async def test_delete_task(client, auth_headers):
    proj = await client.post("/api/projects/", json={"name": "P3"}, headers=auth_headers)
    project_id = proj.json()["id"]
    task = await client.post("/api/tasks/", json={
        "title": "Delete me", "project_id": project_id
    }, headers=auth_headers)
    task_id = task.json()["id"]

    resp = await client.delete(f"/api/tasks/{task_id}", headers=auth_headers)
    assert resp.status_code == 204
