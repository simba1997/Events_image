# Quick Start Guide

Get up and running in 5 minutes!

## 1. Install & Setup

```bash
# Option A: Automated setup (Linux/Mac)
./setup.sh

# Option B: Manual setup
pip install -r requirements.txt
python seed_data.py
```

## 2. Start Server

```bash
uvicorn app.main:app --reload
```

## 3. Open Swagger UI

Visit: **http://localhost:8000/docs**

## 4. Test Authentication

### Step 1: Request OTP
Click on **POST /auth/login** → Try it out

```json
{
  "phone": "+1-555-100-0001"
}
```

### Step 2: Check Console
Look at your terminal output for the OTP:
```
📱 OTP for +1-555-100-0001: 123456
```

### Step 3: Verify OTP
Click on **POST /auth/verify** → Try it out

```json
{
  "phone": "+1-555-100-0001",
  "code": "123456"
}
```

Copy the `token` from the response.

### Step 4: Authorize
Click the **"Authorize"** button (🔓 icon at top)
Paste your token and click "Authorize"

## 5. Test the API

Now you can test any endpoint! Here are some examples:

### List Events
**GET /events** → Try it out → Execute

### Create Event
**POST /events** → Try it out
```json
{
  "name": "My Wedding",
  "description": "Beautiful ceremony",
  "start_time": "2024-12-25T14:00:00",
  "end_time": "2024-12-25T23:00:00"
}
```

### Add Guest
**POST /events/{event_id}/guests**
```json
{
  "name": "Jane Doe",
  "email": "jane@example.com",
  "phone": "+1-555-999-0000",
  "rsvp_status": "yes"
}
```

### Upload Photo
**POST /events/{event_id}/media**
- Select a photo file
- Set type to "photo"
- Execute

Face detection will run automatically!

### View Detected Faces
**GET /events/{event_id}/faces?unassigned_only=true**

### Assign Face to Guest
**POST /events/{event_id}/faces/{face_id}/assign**
```json
{
  "guest_id": "your-guest-id"
}
```

### Get Photos of a Guest
**GET /events/{event_id}/media?guest_id={guest_id}**

## 6. Test Guest Portal

### As a Guest:
1. Use **POST /auth/login** with guest phone (e.g., `+1-555-100-0002`)
2. Get OTP from console
3. Verify OTP to get guest token
4. Authorize with guest token
5. Call **GET /guest-portal/my-photos** to see your photos!

## All Available Endpoints

### 🔐 Authentication
- POST /auth/login
- POST /auth/verify

### 📅 Events
- GET /events
- POST /events
- GET /events/{id}
- PUT /events/{id}
- DELETE /events/{id}

### 📸 Media
- GET /events/{id}/media
- POST /events/{id}/media
- DELETE /events/{id}/media/{id}
- GET /events/{id}/media/{id}/download
- POST /events/{id}/media/batch-upload
- POST /events/{id}/media/batch-delete

### 👥 Guests
- GET /events/{id}/guests
- POST /events/{id}/guests
- GET /events/{id}/guests/{id}
- PUT /events/{id}/guests/{id}
- DELETE /events/{id}/guests/{id}

### 🤖 Face Recognition
- GET /events/{id}/faces
- POST /events/{id}/faces/{id}/assign
- POST /events/{id}/process-faces
- GET /events/{id}/processing-status
- POST /events/{id}/guests/{id}/reference-photos

### 📂 Albums
- GET /events/{id}/albums
- POST /events/{id}/albums
- PUT /events/{id}/albums/{id}
- DELETE /events/{id}/albums/{id}
- POST /events/{id}/albums/{id}/media

### 🎭 Guest Portal
- GET /guest-portal/my-photos
- GET /guest-portal/events

## Tips

- **All list endpoints support pagination:** Add `?limit=20&offset=0`
- **Filter media by guest:** `GET /events/{id}/media?guest_id={id}`
- **Filter by album:** `GET /events/{id}/media?album_id={id}`
- **OTP codes are in the console** - look for 📱 or 📧 icons
- **Face recognition runs automatically** on photo upload
- **Reference photos improve matching** - upload clear face shots

## Troubleshooting

**403 Forbidden?**
- Did you click "Authorize" with your token?

**OTP expired?**
- OTPs expire in 10 minutes, request a new one

**Face detection not working?**
- Make sure face_recognition is installed properly
- Photos need clear, visible faces
- Check console for error messages

**Can't upload files?**
- Ensure `uploads/` directory exists
- Check file permissions

## What's Next?

1. Test the complete workflow
2. Upload real wedding photos
3. Try face recognition with reference photos
4. Test the guest portal
5. Create albums and organize photos
6. Explore batch operations

For detailed documentation, see **README.md**
