# Wedding Photography Platform with Face Recognition

A complete FastAPI-based platform for wedding photographers featuring automatic face recognition, guest photo galleries, and event management.

## Features

### Core Features
- **OTP Authentication** - Phone/email-based login with JWT tokens
- **Event Management** - Create and manage wedding events
- **Media Upload** - Single and batch photo/video uploads
- **Face Recognition** - Automatic face detection and recognition
- **Guest Management** - Add guests and track their photos
- **Albums** - Organize photos into collections
- **Guest Portal** - Personalized photo galleries for guests

### Face Recognition Workflow
1. Upload wedding photos
2. Automatic face detection on upload
3. Upload reference photos for guests
4. Automatic face-to-guest matching
5. Manual assignment for unmatched faces
6. Guests can view their photos via portal

## Tech Stack

- **FastAPI** - Modern Python web framework
- **SQLAlchemy** - ORM with SQLite database
- **face_recognition** - Face detection and recognition
- **JWT** - Secure authentication
- **Pydantic** - Data validation
- **Pillow** - Image processing

## Installation

### Prerequisites
- Python 3.8+
- pip

### Setup

1. **Clone or navigate to the project**
   ```bash
   cd moaad
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env if needed (defaults work for development)
   ```

4. **Seed test data**
   ```bash
   python seed_data.py
   ```

5. **Start the server**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Open API documentation**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## Testing the API

### 1. Authentication

**Request OTP:**
```bash
POST /auth/login
{
  "phone": "+1-555-100-0001"
}
```

Check console output for the OTP code (e.g., `123456`)

**Verify OTP:**
```bash
POST /auth/verify
{
  "phone": "+1-555-100-0001",
  "code": "123456"
}
```

Returns JWT token - use this for all authenticated requests.

### 2. Using Swagger UI (Easiest Way)

1. Visit http://localhost:8000/docs
2. Click "Authorize" button (top right)
3. Enter token as: `Bearer <your-token>`
4. Click "Authorize"
5. Now test any endpoint by clicking "Try it out"

### 3. Test Workflow

**Create an Event:**
```bash
POST /events
{
  "name": "Smith Wedding",
  "description": "Beautiful ceremony",
  "start_time": "2024-12-25T14:00:00",
  "end_time": "2024-12-25T23:00:00"
}
```

**Add Guests:**
```bash
POST /events/{event_id}/guests
{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1-555-999-8888",
  "rsvp_status": "yes"
}
```

**Upload Photos:**
- Single: `POST /events/{event_id}/media`
- Batch: `POST /events/{event_id}/media/batch-upload`

Face detection happens automatically on upload!

**Upload Reference Photo for Guest:**
```bash
POST /events/{event_id}/guests/{guest_id}/reference-photos
(Upload a clear photo of the guest's face)
```

This triggers automatic face matching.

**View Unassigned Faces:**
```bash
GET /events/{event_id}/faces?unassigned_only=true
```

**Manually Assign Face to Guest:**
```bash
POST /events/{event_id}/faces/{face_id}/assign
{
  "guest_id": "guest-uuid"
}
```

**Get All Photos of a Guest:**
```bash
GET /events/{event_id}/media?guest_id={guest_id}
```

**Create Albums:**
```bash
POST /events/{event_id}/albums
{
  "name": "Ceremony",
  "description": "Ceremony photos"
}
```

**Check Processing Status:**
```bash
GET /events/{event_id}/processing-status
```

### 4. Guest Portal

Guests can log in and view their photos:

1. Guest requests OTP with their phone/email
2. Guest verifies OTP
3. Guest accesses:
   - `GET /guest-portal/my-photos` - All photos they appear in
   - `GET /guest-portal/events` - Events they're invited to

## API Endpoints

### Authentication
- `POST /auth/login` - Request OTP
- `POST /auth/verify` - Verify OTP and get token

### Events
- `GET /events` - List events
- `POST /events` - Create event
- `GET /events/{id}` - Get event
- `PUT /events/{id}` - Update event
- `DELETE /events/{id}` - Delete event

### Media
- `GET /events/{id}/media` - List media (with filters)
- `POST /events/{id}/media` - Upload single file
- `GET /events/{id}/media/{id}/download` - Download file
- `DELETE /events/{id}/media/{id}` - Delete file
- `GET /events/{id}/media/ids` - Get media IDs

### Guests
- `GET /events/{id}/guests` - List guests
- `POST /events/{id}/guests` - Add guest
- `GET /events/{id}/guests/{id}` - Get guest
- `PUT /events/{id}/guests/{id}` - Update guest
- `DELETE /events/{id}/guests/{id}` - Delete guest

### Face Recognition
- `GET /events/{id}/faces` - List detected faces
- `POST /events/{id}/faces/{id}/assign` - Assign face to guest
- `POST /events/{id}/process-faces` - Trigger face processing
- `GET /events/{id}/processing-status` - Get processing status
- `POST /events/{id}/guests/{id}/reference-photos` - Upload reference photo

### Albums
- `GET /events/{id}/albums` - List albums
- `POST /events/{id}/albums` - Create album
- `PUT /events/{id}/albums/{id}` - Update album
- `DELETE /events/{id}/albums/{id}` - Delete album
- `POST /events/{id}/albums/{id}/media` - Add media to album

### Batch Operations
- `POST /events/{id}/media/batch-upload` - Upload multiple files
- `POST /events/{id}/media/batch-delete` - Delete multiple files

### Guest Portal
- `GET /guest-portal/my-photos` - Get guest's photos
- `GET /guest-portal/events` - Get guest's events

## Project Structure

```
moaad/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app & routes
│   ├── database.py          # Database configuration
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic schemas
│   ├── auth.py              # Authentication logic
│   ├── storage.py           # File storage
│   └── face_service.py      # Face recognition
├── uploads/                 # File storage
├── tests/                   # Tests
├── requirements.txt         # Dependencies
├── seed_data.py            # Test data generator
├── .env                     # Environment config
└── README.md               # This file
```

## Development

### Running Tests
```bash
pytest tests/
```

### Database Reset
```bash
rm wedding_photos.db
python seed_data.py
```

### Face Recognition Notes

- Uses `face_recognition` library (based on dlib)
- Requires clear, front-facing photos for best results
- Reference photos improve automatic matching
- Matching threshold: 0.6 (configurable in `face_service.py`)

## OTP in Development

In development mode, OTP codes are printed to the console instead of being sent via SMS/email:

```
==================================================
📱 OTP for +1-555-100-0001: 123456
==================================================
```

For production, integrate Twilio (SMS) or SendGrid (email) in `app/auth.py`.

## Local Storage

Files are stored in `./uploads/` directory:
- Original files: `./uploads/{event_id}/{filename}`
- Thumbnails: `./uploads/{event_id}/thumbnails/thumb_{filename}`
- Reference photos: `./uploads/reference_photos/{guest_id}/{filename}`

For production, migrate to S3/CloudFlare R2/similar.

## Seeded Test Data

After running `seed_data.py`:
- **Photographer**: `+1-555-100-0001` / `photographer@example.com`
- **2 Events**: Smith Wedding, Johnson Anniversary
- **5 Guests per event**
- **3 Albums per event**

Check console output for OTP codes.

## Troubleshooting

**Face recognition installation fails:**
```bash
# On Ubuntu/Debian:
sudo apt-get install cmake libopenblas-dev liblapack-dev

# On macOS:
brew install cmake

# Then retry:
pip install face-recognition
```

**Port 8000 already in use:**
```bash
uvicorn app.main:app --reload --port 8001
```

**Database locked error:**
Close all connections and restart the server.

## Production Considerations

Before deploying to production:

1. Change `SECRET_KEY` in `.env` to a secure random string
2. Use PostgreSQL instead of SQLite
3. Integrate real SMS/email providers for OTP
4. Use cloud storage (S3) instead of local filesystem
5. Add rate limiting
6. Set up HTTPS
7. Configure CORS properly
8. Add background task queue (Celery) for face processing
9. Set up monitoring and logging
10. Add comprehensive tests

## License

MIT License - Feel free to use for your projects!

## Support

For issues or questions, check the API documentation at `/docs` or refer to the source code comments.
