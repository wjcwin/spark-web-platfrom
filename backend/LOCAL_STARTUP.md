# Local Development Guide

This guide explains how to run the Spark Task Management Platform locally without Kubernetes.

## Prerequisites

- Python 3.11+
- Node.js 18+ (for frontend)
- pip or uv package manager

## Quick Start

### Backend

```bash
cd backend

# Create virtual environment (if not exists)
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# or: .venv\Scripts\activate  # Windows

# Install dependencies
pip install -e .[dev]

# Run the server (uses SQLite by default)
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend

# Install dependencies (if not done)
npm install

# Run development server
npm run dev
```

Access the application at http://localhost:5173

## Configuration

The backend uses **SQLite** by default for local development, so no PostgreSQL is required.

Default configuration in `src/lib/config.py`:
- Database: `sqlite+aiosqlite:///./spark_platform.db`
- CORS: Allows `http://localhost:5173` and `http://localhost:3000`

### Optional: PostgreSQL

If you want to use PostgreSQL instead:

1. Create `.env` file in backend directory:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/spark_platform
DATABASE_SYNC_URL=postgresql://postgres:postgres@localhost:5432/spark_platform
```

2. Run PostgreSQL (via Docker):
```bash
docker run -d --name postgres -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres:15-alpine
```

3. Run migrations:
```bash
alembic upgrade head
```

## Kubernetes Integration

### Running Without Kubernetes

The platform now supports **lazy initialization** for Kubernetes clients. This means:

- The backend starts successfully without kubeconfig
- Kubernetes is only connected when you actually execute a Spark task
- Shell tasks work without Kubernetes
- Other features (task management, workflow definitions, etc.) work without Kubernetes

When you try to execute a Spark task without Kubernetes:
- The execution will fail with a clear error message: "Kubernetes is not available"
- The task definition is still saved and can be executed later when Kubernetes is configured

### Connecting to Kubernetes

To enable Spark task execution:

1. **Local kubeconfig** (recommended for development):
```bash
# Ensure ~/.kube/config exists
kubectl cluster-info
```

2. **Custom kubeconfig path** (optional):
```env
KUBE_CONFIG_PATH=/path/to/kubeconfig
```

3. **Verify connection**:
```bash
# Check health endpoint
curl http://localhost:8000/api/v1/ready
# Response will show kubernetes: true/false
```

### Using kind/minikube for Local K8s

If you want full Spark functionality locally:

```bash
# Install kind (Kubernetes in Docker)
kind create cluster --name spark-test

# Install Spark Operator
kubectl apply -f https://github.com/kubeflow/spark-operator/releases/download/v1beta2-1.2.0/spark-operator.yaml

# Create spark namespace
kubectl create namespace spark
```

## Feature Availability Without K8s

| Feature | Available | Notes |
|---------|-----------|-------|
| Task Management (CRUD) | ✅ Yes | Create, view, edit, delete tasks |
| Shell Task Execution | ✅ Yes | Runs locally on the server |
| Spark Task Execution | ❌ No | Requires Kubernetes |
| Workflow Definitions | ✅ Yes | Define workflows without execution |
| Spark Workflow Execution | ❌ No | Requires Kubernetes |
| Log Collection (Spark) | ❌ No | Requires Kubernetes |
| WebUI Access (Spark) | ❌ No | Requires Kubernetes |
| AI Analysis | ⚠️ Partial | Requires OpenAI API key |

## API Endpoints

All endpoints are accessible at http://localhost:8000/api/v1/

Key endpoints:
- `GET /api/v1/health` - Health check
- `GET /api/v1/ready` - Readiness check (shows K8s status)
- `GET /api/v1/tasks` - List all tasks
- `POST /api/v1/tasks` - Create Spark task
- `POST /api/v1/tasks/shell` - Create Shell task
- `POST /api/v1/tasks/{id}/execute` - Execute a task
- `GET /api/v1/executions` - List executions

## Troubleshooting

### Backend won't start

1. Check Python version: `python --version` (needs 3.11+)
2. Check dependencies: `pip list`
3. Check for import errors: `python -c "from src.main import app"`

### Frontend can't connect to backend

1. Ensure backend is running on port 8000
2. Check CORS settings in backend config
3. Verify frontend `.env` has correct API URL:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

### Kubernetes connection issues

1. Verify kubeconfig: `kubectl cluster-info`
2. Check health endpoint: `curl http://localhost:8000/api/v1/ready`
3. Review logs for connection errors

### Database errors

SQLite database file `spark_platform.db` will be created automatically in the backend directory.

If you see database errors:
1. Delete the db file and restart: `rm spark_platform.db`
2. Check file permissions