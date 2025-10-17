# 🔄 MIRIEL Pipeline Setup Guide

Simple step-by-step setup for the Celery-based pipeline system.

## 📋 Prerequisites

1. **Redis Server** (for Celery broker)
2. **Python dependencies** installed

## 🛠️ Setup Steps

### 1. Install Redis

**Windows (via Chocolatey):**

```bash
choco install redis-64
```

**macOS:**

```bash
brew install redis
```

**Ubuntu/Debian:**

```bash
sudo apt update
sudo apt install redis-server
```

### 2. Install Python Dependencies

```bash
# From the project root
pip install -r requirements.txt
```

### 3. Start Redis

```bash
# Default Redis on port 6379
redis-server
```

### 4. Start Celery Worker

```bash
# From the project root
celery -A app.core.celery_app worker --loglevel=info -Q pipeline
```

### 5. Start FastAPI Server

```bash
# From the project root
uvicorn main:app --reload
```

## 🧪 Testing the Pipeline

### 1. Start a Pipeline

```bash
# POST to /api/v1/pipeline/run
curl -X POST "http://localhost:8000/api/v1/pipeline/run" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "tenant_site_id": 1,
    "run_immediately": true
  }'
```

### 2. Check Pipeline Status

```bash
# GET /api/v1/pipeline/status/{pipeline_run_id}
curl -X GET "http://localhost:8000/api/v1/pipeline/status/1" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 📊 Database Migration

You'll need to create a migration for the new pipeline tables:

```bash
# Create migration
alembic revision --autogenerate -m "Add pipeline tables"

# Apply migration
alembic upgrade head
```

## 🔧 Configuration

Add to your `.env` file:

```env
REDIS_URL=redis://localhost:6379/0
```

## 📝 API Endpoints

- `POST /api/v1/pipeline/run` - Start pipeline
- `GET /api/v1/pipeline/status/{id}` - Get status
- `GET /api/v1/pipeline/site/{site_id}/runs` - Get site runs
- `GET /api/v1/pipeline/run/{id}` - Get run details

## 🎯 Next Steps

1. **Test the basic pipeline** with a simple site
2. **Add scheduling** (cron-like functionality)
3. **Add monitoring** (failed task alerts)
4. **Scale workers** as needed

The system is designed to be simple but scalable!
