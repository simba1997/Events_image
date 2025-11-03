"""
Seed script to populate database with test data
Run with: python seed_data.py
"""
import os
import sys
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, init_db
from app.models import User, Event, Guest, Album, RSVPStatus
from app.auth import generate_otp

def create_test_users(db: Session):
    """Create test users"""
    print("Creating test users...")

    # Photographer user
    photographer = User(
        id=str(uuid.uuid4()),
        phone="+1-555-100-0001",
        email="photographer@example.com",
        name="John Photographer",
        otp_code=generate_otp(),
        otp_created_at=datetime.utcnow()
    )
    db.add(photographer)

    # Guest users
    guests_data = [
        ("+1-555-100-0002", "alice@example.com", "Alice Smith"),
        ("+1-555-100-0003", "bob@example.com", "Bob Johnson"),
        ("+1-555-100-0004", "carol@example.com", "Carol Williams"),
    ]

    guest_users = []
    for phone, email, name in guests_data:
        user = User(
            id=str(uuid.uuid4()),
            phone=phone,
            email=email,
            name=name,
            otp_code=generate_otp(),
            otp_created_at=datetime.utcnow()
        )
        db.add(user)
        guest_users.append(user)

    db.commit()

    print(f"✓ Created photographer: {photographer.phone} (OTP: {photographer.otp_code})")
    for user in guest_users:
        print(f"✓ Created guest user: {user.phone} (OTP: {user.otp_code})")

    return photographer, guest_users


def create_test_events(db: Session, photographer: User):
    """Create test events"""
    print("\nCreating test events...")

    events_data = [
        {
            "name": "Smith Wedding",
            "description": "Beautiful ceremony at Sunset Gardens",
            "start_time": datetime.now() + timedelta(days=30),
            "end_time": datetime.now() + timedelta(days=30, hours=8)
        },
        {
            "name": "Johnson Anniversary",
            "description": "50th Anniversary celebration",
            "start_time": datetime.now() + timedelta(days=60),
            "end_time": datetime.now() + timedelta(days=60, hours=5)
        }
    ]

    events = []
    for event_data in events_data:
        event = Event(
            id=str(uuid.uuid4()),
            owner_id=photographer.id,
            **event_data
        )
        db.add(event)
        events.append(event)

    db.commit()

    for event in events:
        print(f"✓ Created event: {event.name} (ID: {event.id})")

    return events


def create_test_guests(db: Session, events: list):
    """Create test guests for events"""
    print("\nCreating test guests...")

    guests_data = [
        {"name": "Alice Smith", "email": "alice@example.com", "phone": "+1-555-100-0002", "rsvp": RSVPStatus.yes},
        {"name": "Bob Johnson", "email": "bob@example.com", "phone": "+1-555-100-0003", "rsvp": RSVPStatus.yes},
        {"name": "Carol Williams", "email": "carol@example.com", "phone": "+1-555-100-0004", "rsvp": RSVPStatus.yes},
        {"name": "David Brown", "email": "david@example.com", "phone": "+1-555-100-0005", "rsvp": RSVPStatus.maybe},
        {"name": "Emma Davis", "email": "emma@example.com", "phone": "+1-555-100-0006", "rsvp": RSVPStatus.yes},
    ]

    all_guests = []
    for event in events:
        event_guests = []
        for guest_data in guests_data:
            guest = Guest(
                id=str(uuid.uuid4()),
                event_id=event.id,
                name=guest_data["name"],
                email=guest_data["email"],
                phone=guest_data["phone"],
                rsvp_status=guest_data["rsvp"]
            )
            db.add(guest)
            event_guests.append(guest)

        all_guests.extend(event_guests)
        print(f"✓ Added {len(event_guests)} guests to {event.name}")

    db.commit()
    return all_guests


def create_test_albums(db: Session, events: list):
    """Create test albums"""
    print("\nCreating test albums...")

    albums_data = [
        {"name": "Ceremony", "description": "Ceremony photos"},
        {"name": "Reception", "description": "Reception photos"},
        {"name": "Getting Ready", "description": "Pre-event photos"},
    ]

    all_albums = []
    for event in events:
        for album_data in albums_data:
            album = Album(
                id=str(uuid.uuid4()),
                event_id=event.id,
                name=album_data["name"],
                description=album_data["description"]
            )
            db.add(album)
            all_albums.append(album)

    db.commit()

    for album in all_albums:
        print(f"✓ Created album: {album.name}")

    return all_albums


def print_summary(photographer: User, events: list, guests: list):
    """Print summary of created data"""
    print("\n" + "="*60)
    print("SEED DATA CREATED SUCCESSFULLY!")
    print("="*60)

    print(f"\n📸 PHOTOGRAPHER LOGIN:")
    print(f"   Phone: {photographer.phone}")
    print(f"   Email: {photographer.email}")
    print(f"   Current OTP: {photographer.otp_code}")

    print(f"\n🎉 EVENTS ({len(events)}):")
    for event in events:
        print(f"   • {event.name} (ID: {event.id})")

    print(f"\n👥 TOTAL GUESTS: {len(guests)}")

    print(f"\n\n🚀 TO START TESTING:")
    print(f"   1. Install dependencies: pip install -r requirements.txt")
    print(f"   2. Start the server: uvicorn app.main:app --reload")
    print(f"   3. Visit: http://localhost:8000/docs")
    print(f"   4. Use /auth/login with phone: {photographer.phone}")
    print(f"   5. Use /auth/verify with code: {photographer.otp_code}")
    print(f"   6. Copy the token and click 'Authorize' button")
    print(f"   7. Test all endpoints!")

    print("\n" + "="*60 + "\n")


def main():
    """Main seed function"""
    # Check for auto mode (Docker)
    auto_mode = len(sys.argv) > 1 and sys.argv[1] == '--auto'

    print("\n" + "="*60)
    print("SEEDING DATABASE WITH TEST DATA")
    print("="*60 + "\n")

    # Initialize database
    init_db()
    print("✓ Database initialized\n")

    # Create session
    db = SessionLocal()

    try:
        # Check if data already exists
        existing_users = db.query(User).count()
        if existing_users > 0:
            print(f"⚠️  Database already has {existing_users} users.")
            if auto_mode:
                print("Auto mode: Skipping re-seed.")
                return
            response = input("Do you want to recreate the database? (yes/no): ")
            if response.lower() != 'yes':
                print("Aborted.")
                return

            # Clear existing data
            from app.database import Base, engine
            print("Dropping all tables...")
            Base.metadata.drop_all(bind=engine)
            print("Recreating tables...")
            Base.metadata.create_all(bind=engine)

        # Create test data
        photographer, guest_users = create_test_users(db)
        events = create_test_events(db, photographer)
        guests = create_test_guests(db, events)
        albums = create_test_albums(db, events)

        # Print summary
        print_summary(photographer, events, guests)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
