from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import Project, User, Task, project_members
from app.schemas.schemas import ProjectCreate, ProjectUpdate, ProjectOut

router = APIRouter()


@router.get("/", response_model=List[ProjectOut])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    accessible = select(project_members.c.project_id).where(
        project_members.c.user_id == current_user.id
    )
    result = await db.execute(
        select(Project)
        .where((Project.owner_id == current_user.id) | Project.id.in_(accessible))
        .options(selectinload(Project.owner), selectinload(Project.members))
        .order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()

    for p in projects:
        count_result = await db.execute(
            select(func.count(Task.id)).where(Task.project_id == p.id)
        )
        p.task_count = count_result.scalar()
    return projects


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = Project(**payload.model_dump(), owner_id=current_user.id)
    project.members.append(current_user)
    db.add(project)
    await db.flush()
    await db.refresh(project, ["owner", "members"])
    project.task_count = 0
    return project


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id).options(
            selectinload(Project.owner), selectinload(Project.members)
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    member_ids = [m.id for m in project.members]
    if current_user.id != project.owner_id and current_user.id not in member_ids:
        raise HTTPException(status_code=403, detail="Access denied")
    count_result = await db.execute(
        select(func.count(Task.id)).where(Task.project_id == project_id)
    )
    project.task_count = count_result.scalar()
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id).options(
            selectinload(Project.owner), selectinload(Project.members)
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the owner can update the project")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    await db.flush()
    await db.refresh(project, ["owner", "members"])
    count_result = await db.execute(
        select(func.count(Task.id)).where(Task.project_id == project_id)
    )
    project.task_count = count_result.scalar()
    return project


@router.post("/{project_id}/members/{user_id}", response_model=ProjectOut)
async def add_member(
    project_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).where(Project.id == project_id).options(
            selectinload(Project.owner), selectinload(Project.members)
        )
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the owner can add members")
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user not in project.members:
        project.members.append(user)
    await db.flush()
    project.task_count = 0
    return project
