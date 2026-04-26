# TaskFlow — Production Docker + Kubernetes App

A full-stack task management system with React, FastAPI, Redis worker, PostgreSQL. Built for hands-on Docker/Kubernetes learning.

## Stack
- **Frontend**: React 18 + TypeScript + Vite + Zustand + React Query
- **Backend**: FastAPI + SQLAlchemy (async) + PostgreSQL
- **Worker**: Python async Redis queue consumer
- **Infra**: Docker, Kubernetes, NGINX, Redis

## Quick start (local dev)

```bash
# 1. Clone and start everything
docker compose up --build

# App is at:
# Frontend  → http://localhost:3000
# API docs  → http://localhost:8000/api/docs
```

## Run tests

```bash
# Backend tests
cd backend
pip install -r requirements.txt
pytest app/tests/ -v

# Worker tests
cd worker
pip install -r requirements.txt
pytest tests/ -v

# Frontend tests
cd frontend
npm install
npm test
```

## Deploy to Kubernetes

```bash
# Apply all manifests
kubectl apply -f k8s/ --recursive

# Watch pods
kubectl get pods -n taskflow -w

# Port-forward API locally
kubectl port-forward svc/backend-svc 8000:80 -n taskflow
```

## Project structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── api/          # Route handlers (auth, tasks, projects, users)
│   │   ├── core/         # Config, DB, security/JWT
│   │   ├── models/       # SQLAlchemy models (User, Project, Task)
│   │   ├── schemas/      # Pydantic request/response schemas
│   │   └── tests/        # pytest-asyncio test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/        # LoginPage, RegisterPage, BoardPage
│   │   ├── services/     # Axios API client with token refresh
│   │   ├── store/        # Zustand auth store
│   │   └── tests/        # Vitest + Testing Library tests
│   ├── Dockerfile
│   └── nginx.conf
├── worker/
│   ├── main.py           # Async Redis queue worker
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── k8s/                  # Kubernetes manifests
└── docker-compose.yml    # Local dev
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/auth/register | Register |
| POST | /api/auth/login | Login → JWT |
| POST | /api/auth/refresh | Refresh token |
| GET | /api/users/me | Current user |
| GET | /api/projects/ | List projects |
| POST | /api/projects/ | Create project |
| GET | /api/tasks/?project_id= | List tasks |
| POST | /api/tasks/ | Create task |
| PATCH | /api/tasks/{id} | Update/move task |
| DELETE | /api/tasks/{id} | Delete task |
