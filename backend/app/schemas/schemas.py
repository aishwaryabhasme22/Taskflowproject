from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
from app.models.user import TaskStatus, TaskPriority, ProjectStatus


class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str


class UserCreate(UserBase):
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserOut(UserBase):
    id: int
    is_active: bool
    avatar_url: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    color: Optional[str] = "#534AB7"


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    color: Optional[str] = None


class ProjectOut(ProjectBase):
    id: int
    status: ProjectStatus
    owner_id: int
    owner: UserOut
    members: List[UserOut] = []
    created_at: datetime
    task_count: Optional[int] = 0

    model_config = {"from_attributes": True}


class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: Optional[TaskStatus] = TaskStatus.backlog
    priority: Optional[TaskPriority] = TaskPriority.medium
    due_date: Optional[datetime] = None
    tag: Optional[str] = None
    assignee_id: Optional[int] = None


class TaskCreate(TaskBase):
    project_id: int


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    tag: Optional[str] = None
    assignee_id: Optional[int] = None
    position: Optional[int] = None


class TaskOut(TaskBase):
    id: int
    project_id: int
    creator_id: int
    assignee: Optional[UserOut]
    creator: UserOut
    position: int
    created_at: datetime
    updated_at: Optional[datetime]

    model_config = {"from_attributes": True}
