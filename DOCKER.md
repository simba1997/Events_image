# Docker Setup - Zero Installation Required!

Run the entire platform in Docker - no need to install Python, face_recognition, or any dependencies on your machine.

## Prerequisites

Only need Docker installed:
- **Docker Desktop** (Windows/Mac): https://www.docker.com/products/docker-desktop
- **Docker Engine** (Linux): `sudo apt install docker.io docker-compose`

## Quick Start

### 1. Start Everything

```bash
docker-compose up --build
```

That's it! Docker will:
- Build the image (first time only, ~5-10 mins)
- Install all dependencies
- Seed test data automatically
- Start the API server

### 2. Access Swagger UI

Once you see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

Open your browser:
**http://localhost:8000/docs**

### 3. View Logs & OTP Codes

OTP codes are printed in the Docker logs. You'll see:
```
📱 OTP for +1-555-100-0001: 123456
```

## Common Commands

```bash
# Start (in background)
docker-compose up -d

# View logs (including OTP codes)
docker-compose logs -f

# Stop
docker-compose down

# Restart
docker-compose restart

# Rebuild after code changes
docker-compose up --build

# Shell into container
docker-compose exec api bash

# Reset database
docker-compose down -v
docker-compose up --build
```

## Test Data

After first startup, you'll have:
- **Photographer**: `+1-555-100-0001` / `photographer@example.com`
- **2 Events**: Smith Wedding, Johnson Anniversary
- **5 Guests** per event
- **3 Albums** per event

Check Docker logs for OTP codes!

## File Persistence

These directories are mounted from your local machine:
- `./app` - Code (hot reload enabled)
- `./uploads` - Uploaded files
- `./wedding_photos.db` - SQLite database

## Ports

- **8000** - API server (http://localhost:8000)
- **8000/docs** - Swagger UI
- **8000/redoc** - ReDoc

## Troubleshooting

**Port already in use:**
```bash
# Change port in docker-compose.yml
ports:
  - "8001:8000"  # Use 8001 instead
```

**Build fails:**
```bash
# Clean build
docker-compose down
docker system prune -a
docker-compose up --build
```

**Can't see OTP codes:**
```bash
docker-compose logs -f api
```

**Reset everything:**
```bash
docker-compose down -v
rm wedding_photos.db
docker-compose up --build
```

## Development Workflow

The container has hot reload enabled. Just edit files locally:

```bash
# Edit app/main.py on your machine
# Changes auto-reload in Docker!
```

## What's Included in the Container

- Python 3.11
- FastAPI + Uvicorn
- SQLAlchemy + SQLite
- face_recognition + dlib
- All dependencies from requirements.txt
- Pre-seeded test data

## Production Notes

For production deployment:
1. Remove `--reload` from docker-compose.yml
2. Use PostgreSQL instead of SQLite
3. Add nginx reverse proxy
4. Set secure SECRET_KEY
5. Use proper volumes for uploads
6. Add health checks

## Next Steps

1. Visit http://localhost:8000/docs
2. Test authentication with OTP (check Docker logs)
3. Upload photos and test face recognition
4. See QUICKSTART.md for API testing guide

Everything runs in Docker - zero installation on your host machine! 🐳
