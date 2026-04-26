from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import redis.asyncio as aioredis
import json

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings
from app.models.user import Task, Project, TaskStatus, project_members, User
from app.schemas.schemas import TaskCreate, TaskUpdate, TaskOut

router = APIRouter()


async def get_redis():
    r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    try:
        yield r
    finally:
        await r.aclose()


async def check_project_access(project_id: int, user: User, db: AsyncSession):
    result = await db.execute(
        select(Project).where(Project.id == project_id).options(
            selectinload(Project.members)
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    member_ids = [m.id for m in project.members]
    if user.id != project.owner_id and user.id not in member_ids:
        raise HTTPException(status_code=403, detail="Access denied")
    return project


@router.get("/", response_model=List[TaskOut])
async def list_tasks(
    project_id: Optional[int] = Query(None),
    status: Optional[TaskStatus] = Query(None),
    assignee_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Task)
        .options(selectinload(Task.assignee), selectinload(Task.creator))
        .order_by(Task.position, Task.created_at)
    )
    if project_id:
        await check_project_access(project_id, current_user, db)
        query = query.where(Task.project_id == project_id)
    else:
        accessible = select(project_members.c.project_id).where(
            project_members.c.user_id == current_user.id
        )
        owned = select(Project.id).where(Project.owner_id == current_user.id)
        query = query.where(Task.project_id.in_(accessible.union(owned)))

    if status:
        query = query.where(Task.status == status)
    if assignee_id:
        query = query.where(Task.assignee_id == assignee_id)

    result = await db.execute(query)
    return result.scalars().all()


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    redis: aioredis.Redis = Depends(get_redis),
):
    await check_project_access(payload.project_id, current_user, db)

    count_result = await db.execute(
        select(func.count(Task.id)).where(Task.project_id == payload.project_id)
    )
    position = count_result.scalar() or 0

    task = Task(**payload.model_dump(), creator_id=current_user.id, position=position)
    db.add(task)
    await db.flush()
    await db.refresh(task, ["assignee", "creator"])

    await redis.lpush(
        "task_notifications",
        json.dumps({"event": "task_created", "task_id": task.id, "project_id": task.project_id}),
    )
    return task


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(
            selectinload(Task.assignee), selectinload(Task.creator)
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await check_project_access(task.project_id, current_user, db)
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    redis: aioredis.Redis = Depends(get_redis),
):
    result = await db.execute(
        select(Task).where(Task.id == task_id).options(
            selectinload(Task.assignee), selectinload(Task.creator)
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await check_project_access(task.project_id, current_user, db)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    await db.flush()
    await db.refresh(task, ["assignee", "creator"])

    if payload.status:
        await redis.lpush(
            "task_notifications",
            json.dumps({"event": "task_updated", "task_id": task.id, "new_status": payload.status}),
        )
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    project = await check_project_access(task.project_id, current_user, db)
    if task.creator_id != current_user.id and project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the creator or owner can delete tasks")
    await db.delete(task)
