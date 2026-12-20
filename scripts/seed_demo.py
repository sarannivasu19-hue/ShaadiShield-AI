"""Idempotent demo data seed script for ShaadiShield AI.

Creates:
- Demo Organizer: organizer@shaadishield.com / Demo@12345 (ORG1001)
- Demo Event: EVT1001 (Arun & Priya Wedding, 10 tables x 10 seats = 100 capacity)
- 15 sample Guests with varied statuses, attendee counts, and real seat assignments
- 5 sample Announcements (including personalized welcome)
- 1 sample Voice Announcement with clearly labelled demo transcript
"""

from __future__ import annotations

import json
import secrets
import uuid
import wave
import struct
import math
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.algorithms.seat_allocator import (
    allocate_seats_for_guest,
    generate_event_tables_and_seats,
)
from app.config import get_settings
from app.database.session import SessionLocal, init_db
from app.middleware.security import hash_guest_token, hash_password
from app.models.entities import (
    Announcement,
    Attendance,
    Event,
    Guest,
    GuestMember,
    Invitation,
    Notification,
    Organizer,
    Transcription,
    Translation,
    VoiceMessage,
)
from app.services.adapters import render_personalized_message


def _ensure_sample_wav_file(filename: str) -> str:
    """Create a tiny valid WAV chime file in uploads/ so audio playback works out of the box."""
    settings = get_settings()
    path = settings.upload_dir / filename
    if not path.exists():
        sample_rate = 16000
        duration = 1.5
        n_frames = int(sample_rate * duration)
        with wave.open(str(path), "w") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            frames = bytearray()
            for i in range(n_frames):
                t = i / sample_rate
                freq = 523.25 if t < 0.75 else 659.25
                amp = 9000 * math.exp(-2.2 * (t % 0.75))
                sample = int(amp * math.sin(2.0 * math.pi * freq * t))
                frames.extend(struct.pack("<h", sample))
            wav_file.writeframes(bytes(frames))
    return filename


def seed_database(db: Session | None = None) -> None:
    owns_session = db is None
    if db is None:
        init_db()
        db = SessionLocal()

    try:
        # 1. Demo Organizer
        org = db.query(Organizer).filter(Organizer.id == "ORG1001").first()
        if not org:
            org = Organizer(
                id="ORG1001",
                full_name="Ananya Krishnan (Demo Organizer)",
                email="organizer@shaadishield.com",
                password_hash=hash_password("Demo@12345"),
                organization_name="ShaadiShield Royal Celebrations",
                phone="+91-90000-10001",
                role="ORGANIZER",
                is_active=True,
                email_verified=True,
                is_demo=True,
            )
            db.add(org)
            db.flush()

        # 1B. Default Administrator from environment variables (never hardcoded)
        from app.api.auth import ensure_default_admin

        ensure_default_admin(db)

        # 2. Demo Event EVT1001
        evt = db.query(Event).filter(Event.id == "EVT1001").first()
        if not evt:
            schedule = [
                {"time": "09:00 AM", "title": "Guest Welcome & Traditional Reception", "location": "Grand Foyer"},
                {"time": "10:15 AM", "title": "Muhurtham / Wedding Ceremony", "location": "Main Mandapam Hall"},
                {"time": "12:00 PM", "title": "Couple Portraits & Blessings", "location": "Stage Deck"},
                {"time": "12:45 PM", "title": "Royal Wedding Feast (Dining)", "location": "Banquet Dining Hall"},
                {"time": "03:00 PM", "title": "Farewell & Return Gifts", "location": "East Exit Lounge"},
            ]
            evt = Event(
                id="EVT1001",
                organizer_id=org.id,
                name="Arun & Priya Wedding (Demo Event)",
                bride_name="Priya Nair",
                groom_name="Arun Kumar",
                event_date="2026-12-27",
                event_time="09:00 AM",
                venue_name="Lotus Palace Convention Hall",
                venue_address="42 Anna Salai, Guindy, Chennai, Tamil Nadu",
                total_capacity=100,
                num_tables=10,
                seats_per_table=10,
                description="Official demo wedding event showcasing QR registration, automatic seat allocation, real-time broadcasts, voice announcements, and weather alerts.",
                schedule_json=json.dumps(schedule),
                qr_token="evt1001-arun-priya-demo",
                weather_status="Clear",
                weather_temp_c=28,
                weather_updated_at=datetime.now(timezone.utc),
                weather_source="manual_entry",
                is_demo=True,
            )
            db.add(evt)
            db.flush()
            generate_event_tables_and_seats(db, evt.id, evt.num_tables, evt.seats_per_table)

        # 3. Invitations (if empty)
        if db.query(Invitation).filter(Invitation.event_id == evt.id).count() == 0:
            sample_invites = [
                ("Arun Kumar Family", "9876543210", 4, "CHECKED_IN"),
                ("Suresh & Lakshmi", "9876543211", 3, "CHECKED_IN"),
                ("Deepak Sharma", "9876543212", 2, "CONFIRMED"),
                ("Meenakshi Sundaram", "9876543213", 3, "CONFIRMED"),
                ("Karthik Raj", "9876543214", 2, "CHECKED_IN"),
                ("Priya Menon", "9876543215", 1, "CONFIRMED"),
                ("Vikram Verma", "9876543216", 4, "CONFIRMED"),
                ("Divya Balaji", "9876543217", 2, "CHECKED_IN"),
                ("Ramesh Iyer", "9876543218", 3, "CONFIRMED"),
                ("Neha Patel", "9876543219", 2, "CONFIRMED"),
                ("Siddharth Rao", "9876543220", 1, "CONFIRMED"),
                ("Kavitha Nathan", "9876543221", 3, "CONFIRMED"),
                ("Mohan Das", "9876543222", 2, "CHECKED_IN"),
                ("Aishwarya Krishnan", "9876543223", 2, "CONFIRMED"),
                ("Prakash Reddy", "9876543224", 4, "CONFIRMED"),
                ("Pending Invite: Sanjay", "9876543290", 2, "INVITED"),
                ("Pending Invite: Anitha", "9876543291", 3, "INVITED"),
                ("Pending Invite: Gopal", "9876543292", 2, "INVITED"),
            ]
            for i, (name, phone, exp, st) in enumerate(sample_invites, start=1):
                db.add(
                    Invitation(
                        id=f"INV{1000 + i}",
                        event_id=evt.id,
                        invitee_name=name,
                        mobile_number=phone,
                        expected_attendees=exp,
                        status=st,
                        is_demo=True,
                    )
                )
            db.flush()

        # 4. 15 Sample Guests with real seat allocation
        if db.query(Guest).filter(Guest.event_id == evt.id).count() == 0:
            demo_guests = [
                ("GST1001", "Arun Kumar", "9876543210", 4, "en", "CHECKED_IN", "Groom's cousin family"),
                ("GST1002", "Suresh Krishnan", "9876543211", 3, "ta", "CHECKED_IN", "Family friends"),
                ("GST1003", "Deepak Sharma", "9876543212", 2, "hi", "CONFIRMED", "Office colleague"),
                ("GST1004", "Meenakshi Sundaram", "9876543213", 3, "ta", "CONFIRMED", "Bride's aunt family"),
                ("GST1005", "Karthik Raj", "9876543214", 2, "en", "CHECKED_IN", "College friends"),
                ("GST1006", "Priya Menon", "9876543215", 1, "en", "CONFIRMED", "Solo guest"),
                ("GST1007", "Vikram Verma", "9876543216", 4, "hi", "CONFIRMED", "Relatives from Pune"),
                ("GST1008", "Divya Balaji", "9876543217", 2, "ta", "CHECKED_IN", "Neighbor family"),
                ("GST1009", "Ramesh Iyer", "9876543218", 3, "en", "CONFIRMED", "Elders group"),
                ("GST1010", "Neha Patel", "9876543219", 2, "hi", "CONFIRMED", "Friends"),
                ("GST1011", "Siddharth Rao", "9876543220", 1, "en", "CONFIRMED", "VIP guest"),
                ("GST1012", "Kavitha Nathan", "9876543221", 3, "ta", "CONFIRMED", "Bride's school friend"),
                ("GST1013", "Mohan Das", "9876543222", 2, "en", "CHECKED_IN", "Family elders"),
                ("GST1014", "Aishwarya Krishnan", "9876543223", 2, "ta", "CONFIRMED", "Cousin & spouse"),
                ("GST1015", "Prakash Reddy", "9876543224", 4, "en", "CONFIRMED", "Hyderabad family"),
            ]

            for gid, name, phone, count, lang, status, details in demo_guests:
                raw_token = f"demo-token-{gid.lower()}"
                guest = Guest(
                    id=gid,
                    event_id=evt.id,
                    full_name=name,
                    mobile_number=phone,
                    attendee_count=count,
                    family_details=details,
                    preferred_language=lang,
                    status=status,
                    access_token_hash=hash_guest_token(raw_token),
                    is_demo=True,
                )
                db.add(guest)
                db.flush()

                members: list[GuestMember] = []
                for idx in range(count):
                    m_name = name if idx == 0 else f"{name.split()[0]} Family Member {idx}"
                    mem = GuestMember(
                        id=f"{gid}-M{idx+1}",
                        guest_id=gid,
                        event_id=evt.id,
                        member_name=m_name,
                        is_primary=(idx == 0),
                    )
                    db.add(mem)
                    members.append(mem)
                db.flush()

                asns = allocate_seats_for_guest(db, evt.id, guest, members, "SEED_AUTO_ALGORITHM")

                if status == "CHECKED_IN":
                    db.add(
                        Attendance(
                            id=f"ATT{uuid.uuid4().hex[:8].upper()}",
                            event_id=evt.id,
                            guest_id=gid,
                            checked_in_count=count,
                            checked_in_by=org.id,
                        )
                    )
                    # Mark their seats OCCUPIED
                    from app.models.entities import Seat

                    for a in asns:
                        seat = db.query(Seat).filter(Seat.id == a.seat_id).first()
                        if seat:
                            seat.status = "OCCUPIED"
            db.flush()

        # 5. Sample Voice Message + Announcements
        if db.query(Announcement).filter(Announcement.event_id == evt.id).count() == 0:
            wav_name = _ensure_sample_wav_file("demo_welcome_chime.wav")
            vm = VoiceMessage(
                id="VM1001",
                event_id=evt.id,
                organizer_id=org.id,
                file_path=wav_name,
                content_type="audio/wav",
                duration_seconds=2,
                original_language="en",
                storage_provider="local",
                is_demo=True,
            )
            db.add(vm)
            db.flush()

            db.add(
                Transcription(
                    id="TRN1001",
                    voice_message_id=vm.id,
                    text="Welcome everyone to Arun & Priya's wedding! This is a demonstration audio chime with a sample transcript. Please proceed to your assigned tables.",
                    language="en",
                    provider="demo_manual",
                    is_demo_transcript=True,
                )
            )
            db.flush()

            sample_anns = [
                ("ANN1001", "Welcome to Our Wedding!", "Welcome, {guest_name}! Please proceed to {table_number} (Seats: {seat_numbers}) for {event_name}.", "WELCOME", True, None),
                ("ANN1002", "Proceed to Assigned Tables", "Please proceed to your assigned tables. Our reception team is ready to assist you.", "GENERAL", False, None),
                ("ANN1003", "Dinner Is Now Available", "Dinner is now available in the Banquet Dining Hall. Please enjoy the royal feast!", "GENERAL", False, None),
                ("ANN1004", "Ceremony Begins in 10 Minutes", "The wedding ceremony will begin in 10 minutes at the Main Mandapam Hall.", "GENERAL", False, None),
                ("ANN1005", "Weather Advisory: Indoor Hall", "Please move to the indoor wedding hall as an evening drizzle is expected.", "WEATHER", False, None),
                ("ANN1006", "Voice Welcome Announcement (Demo)", "Welcome everyone to Arun & Priya's wedding! Please listen to the voice note and proceed to your assigned tables.", "VOICE", False, vm.id),
            ]

            guests = db.query(Guest).filter(Guest.event_id == evt.id).all()
            from app.models.entities import Seat, SeatAssignment, SeatingTable

            for aid, title, tpl, cat, is_pers, vm_id in sample_anns:
                ann = Announcement(
                    id=aid,
                    event_id=evt.id,
                    organizer_id=org.id,
                    title=title,
                    message_template=tpl,
                    category=cat,
                    is_personalized=is_pers,
                    delivery_status="DELIVERED",
                    voice_message_id=vm_id,
                    weather_approved=True,
                    is_demo=True,
                )
                db.add(ann)
                db.flush()

                # Add sample Tamil & Hindi translations for welcome/dinner announcements
                if aid == "ANN1001":
                    db.add(
                        Translation(
                            id=f"TRL{uuid.uuid4().hex[:8].upper()}",
                            announcement_id=aid,
                            source_language="en",
                            target_language="ta",
                            translated_text="[DEMO TA TRANSLATION] திருமணத்திற்கு வருக! தயவுசெய்து உங்கள் ஒதுக்கப்பட்ட மேசைக்குச் செல்லவும்.",
                            provider="demo_mock",
                            is_demo_translation=True,
                        )
                    )
                    db.add(
                        Translation(
                            id=f"TRL{uuid.uuid4().hex[:8].upper()}",
                            announcement_id=aid,
                            source_language="en",
                            target_language="hi",
                            translated_text="[DEMO HI TRANSLATION] हमारी शादी में आपका स्वागत है! कृपया अपनी निर्धारित मेज़ पर पधारें।",
                            provider="demo_mock",
                            is_demo_translation=True,
                        )
                    )

                for g in guests:
                    asns = (
                        db.query(SeatAssignment)
                        .filter(SeatAssignment.guest_id == g.id, SeatAssignment.is_active.is_(True))
                        .all()
                    )
                    tbl_labels = sorted({
                        db.query(SeatingTable).filter(SeatingTable.id == a.table_id).first().table_label
                        for a in asns
                    })
                    seat_labels = sorted(
                        db.query(Seat).filter(Seat.id == a.seat_id).first().seat_label
                        for a in asns
                    )
                    rendered = render_personalized_message(
                        tpl,
                        guest_name=g.full_name,
                        table_number=", ".join(tbl_labels) or "Unassigned",
                        seat_numbers=", ".join(seat_labels) or "Pending",
                        event_name=evt.name,
                        event_date=evt.event_date,
                        event_time=evt.event_time,
                    )
                    db.add(
                        Notification(
                            id=f"NTF{uuid.uuid4().hex[:10].upper()}",
                            event_id=evt.id,
                            announcement_id=aid,
                            guest_id=g.id,
                            rendered_message=rendered,
                            status="DELIVERED",
                            delivered_at=datetime.now(timezone.utc),
                        )
                    )

        _seed_thank_you_and_winter_demo(db, evt)
        db.commit()
    finally:
        if owns_session:
            db.close()


def _svg_card_uri(bg1: str, bg2: str, title: str, subtitle: str) -> str:
    import urllib.parse

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{bg1}"/><stop offset="100%" stop-color="{bg2}"/>'
        f'</linearGradient></defs>'
        f'<rect width="800" height="450" fill="url(#g)"/>'
        f'<circle cx="650" cy="110" r="70" fill="rgba(255,255,255,0.14)"/>'
        f'<path d="M0,330 Q200,260 400,320 T800,300 L800,450 L0,450 Z" fill="rgba(15,23,42,0.28)"/>'
        f'<text x="48" y="365" font-family="Georgia,serif" font-size="30" font-weight="bold" fill="#fff">{title}</text>'
        f'<text x="48" y="402" font-family="sans-serif" font-size="16" fill="#fde68a">{subtitle}</text>'
        f'</svg>'
    )
    return "data:image/svg+xml;utf8," + urllib.parse.quote(svg)


def _seed_thank_you_and_winter_demo(db: Session, evt: Event) -> None:
    from app.models.thank_you_winter import (
        ThankYouDelivery,
        ThankYouMessage,
        WinterPlaceRecommendation,
    )

    now = datetime.now(timezone.utc)

    if not db.query(ThankYouMessage).filter(ThankYouMessage.event_id == evt.id).first():
        tym_id = "TYM1001"
        template = (
            "Dear {guest_name},\n\n"
            "Thank you so much for joining us at {event_name}! Your presence, laughter, and warm blessings "
            "made our winter wedding celebration truly special.\n\n"
            "If you have free time before heading home, we have curated a few optional winter sightseeing "
            "and cozy café recommendations nearby.\n\n"
            "With warmest gratitude,\n"
            "{bride_name} & {groom_name}"
        )
        db.add(
            ThankYouMessage(
                id=tym_id,
                event_id=evt.id,
                title="Heartfelt Thanks from Arun & Priya (Demo Sample)",
                message_text=template,
                bride_name=evt.bride_name,
                groom_name=evt.groom_name,
                photo_url=_svg_card_uri("#1e1b4b", "#831843", "Arun &amp; Priya", "Demo Wedding Keepsake • Winter 2026"),
                target_mode="ALL",
                selected_guest_ids_json="[]",
                status="SENT",
                organizer_approved=True,
                approved_at=now,
                sent_at=now,
                is_demo=True,
            )
        )
        db.flush()
        guests = db.query(Guest).filter(Guest.event_id == evt.id).all()
        for g in guests:
            rendered = (
                template.replace("{guest_name}", g.full_name)
                .replace("{bride_name}", evt.bride_name)
                .replace("{groom_name}", evt.groom_name)
                .replace("{event_name}", evt.name)
            )
            db.add(
                ThankYouDelivery(
                    id=f"TYD{uuid.uuid4().hex[:10].upper()}",
                    thank_you_id=tym_id,
                    event_id=evt.id,
                    guest_id=g.id,
                    rendered_message=rendered,
                    status="DELIVERED",
                    delivered_at=now,
                )
            )

    if not db.query(WinterPlaceRecommendation).filter(WinterPlaceRecommendation.event_id == evt.id).first():
        demo_places = [
            {
                "id": "WPR1001",
                "place_name": "Mistcrest Sunset Overlook (Demo Sample)",
                "category": "Scenic viewpoints",
                "winter_experience_tag": "Sunset photography",
                "photo_url": _svg_card_uri("#0f172a", "#b45309", "Mistcrest Overlook (Demo)", "Sunset Photography • Scenic Viewpoint"),
                "description": "Fictional demo viewpoint overlooking winter valley mist and golden-hour hills. Ideal for peaceful evening photos after the ceremony.",
                "full_address": "14 Ridge View Road, Demo Hilltop, Coimbatore (Sample)",
                "google_maps_url": "https://maps.google.com/?q=11.0168,76.9558",
                "distance_from_venue": "4.2 km",
                "estimated_travel_time": "12 mins by car",
                "suggested_visiting_time": "4:30 PM – 6:15 PM (Sunset)",
                "opening_hours": "Unverified (Demo Sample — please confirm locally)",
                "transport_info": "Optional: Local cabs and auto-rickshaws are available near the main gate.",
                "organizer_notes": "Carry a light shawl or jacket for the evening breeze.",
            },
            {
                "id": "WPR1002",
                "place_name": "Royal Cedar Botanical Garden (Demo Sample)",
                "category": "Gardens and parks",
                "winter_experience_tag": "Morning photography",
                "photo_url": _svg_card_uri("#064e3b", "#0f766e", "Royal Cedar Garden (Demo)", "Morning Photography • Nature Walk"),
                "description": "Fictional demo winter flower garden with dew-kissed pathways, seasonal blooms, and quiet benches for families.",
                "full_address": "88 Heritage Park Avenue, Demo Town (Sample)",
                "google_maps_url": "https://maps.google.com/?q=11.0200,76.9600",
                "distance_from_venue": "2.5 km",
                "estimated_travel_time": "8 mins by car",
                "suggested_visiting_time": "7:30 AM – 10:00 AM (Morning)",
                "opening_hours": "Unverified (Demo Sample — please confirm locally)",
                "transport_info": "Short 8-minute ride from the wedding venue.",
                "organizer_notes": "Great spot for morning family portraits.",
            },
            {
                "id": "WPR1003",
                "place_name": "Silverpine Lakeside Promenade (Demo Sample)",
                "category": "Lakeside locations",
                "winter_experience_tag": "Family outings",
                "photo_url": _svg_card_uri("#1e3a8a", "#0369a1", "Silverpine Lake (Demo)", "Family Outings • Lakeside Walk"),
                "description": "Fictional demo lakeside walkway with calm winter reflections, open lawns for children, and scenic benches.",
                "full_address": "Lakeside Loop, Demo Valley (Sample)",
                "google_maps_url": "https://maps.google.com/?q=11.0120,76.9500",
                "distance_from_venue": "6.0 km",
                "estimated_travel_time": "15 mins by car",
                "suggested_visiting_time": "3:30 PM – 5:30 PM",
                "opening_hours": "Unverified (Demo Sample — please confirm locally)",
                "transport_info": "",
                "organizer_notes": "Recommended for families with kids and relaxed walks.",
            },
            {
                "id": "WPR1004",
                "place_name": "Hearth & Cardamom Winter Café (Demo Sample)",
                "category": "Cafés and restaurants",
                "winter_experience_tag": "Cozy cafés",
                "photo_url": _svg_card_uri("#451a03", "#9a3412", "Hearth &amp; Cardamom (Demo)", "Cozy Cafés • Warm Winter Beverages"),
                "description": "Fictional demo artisan café known for spiced filter coffee, hot chocolate, and warm indoor seating.",
                "full_address": "22 Spice Market Lane, Demo Quarter (Sample)",
                "google_maps_url": "https://maps.google.com/?q=11.0185,76.9580",
                "distance_from_venue": "1.8 km",
                "estimated_travel_time": "6 mins by car",
                "suggested_visiting_time": "11:00 AM – 1:00 PM or 6:30 PM – 8:30 PM",
                "opening_hours": "Unverified (Demo Sample — please confirm locally)",
                "transport_info": "Walkable or quick 5-minute cab ride.",
                "organizer_notes": "Optional cozy stop; no reservation required for demo.",
            },
        ]
        for p in demo_places:
            db.add(
                WinterPlaceRecommendation(
                    event_id=evt.id,
                    organizer_approved=True,
                    is_demo=True,
                    **p,
                )
            )


def _seed_multiday_demo_event(db: Session, org: Organizer) -> None:
    from app.models.hospitality import (
        AccommodationProperty,
        KidsActivity,
        LeisureDestination,
        MealSchedule,
        Room,
        RoomAllocation,
        TransportAssignment,
        TransportRoute,
        TransportVehicle,
        WeddingDay,
        WeddingFunction,
        WeddingVenue,
        WinterRecommendation,
    )

    if db.query(Event).filter(Event.id == "EVT1002").first():
        return

    evt2 = Event(
        id="EVT1002",
        organizer_id=org.id,
        name="Arun & Priya 3-Day Winter Celebration (Demo)",
        bride_name="Priya Nair",
        groom_name="Arun Kumar",
        bride_father_name="Rajan Nair",
        bride_mother_name="Meera Nair",
        groom_father_name="Suresh Kumar",
        groom_mother_name="Lakshmi Kumar",
        primary_wedding_person="BRIDE",
        event_date="2026-12-27",
        end_date="2026-12-29",
        duration_days=3,
        expected_guests=100,
        expected_children=15,
        guests_requiring_accommodation=60,
        guests_requiring_transport=80,
        winter_mode_enabled=True,
        location_details="Ooty & Coonoor Winter Estate Venues (Demo)",
        event_time="10:00 AM",
        venue_name="Main Wedding Hall (Demo)",
        venue_address="18 Heritage Estate Road, Ooty, Tamil Nadu",
        total_capacity=100,
        num_tables=10,
        seats_per_table=10,
        description="3-Day Winter Wedding Experience demo showcasing multi-day functions, venues, rooms, dining, transport, winter comfort, and kids activities.",
        schedule_json="[]",
        qr_token="evt1002-3day-winter-demo",
        weather_status="Cold Weather",
        weather_temp_c=12,
        weather_updated_at=datetime.now(timezone.utc),
        weather_source="manual_entry",
        is_demo=True,
    )
    db.add(evt2)
    db.flush()
    generate_event_tables_and_seats(db, evt2.id, 10, 10)

    # 3 Days
    days_meta = [
        (1, "Day 1 – Guest Arrival & Welcome", "2026-12-27"),
        (2, "Day 2 – Mehendi, Photography & Sangeet", "2026-12-28"),
        (3, "Day 3 – Wedding Ceremony & Reception", "2026-12-29"),
    ]
    day_ids = {}
    for dnum, title, dt in days_meta:
        did = f"DAY2-{dnum}"
        day_ids[dnum] = did
        db.add(WeddingDay(id=did, event_id=evt2.id, day_number=dnum, title=title, date=dt))

    # 5 Demo Venues
    venues_meta = [
        ("VEN2-HALL", "Main Wedding Hall (Demo)", "18 Heritage Estate Road, Ooty", 200, "Heated indoor hall, valet parking", True),
        ("VEN2-GARDEN", "Garden Venue (Demo)", "Botanical Lawn East, Ooty", 150, "Covered marquee, outdoor heaters", True),
        ("VEN2-FAMILY", "Family Guest House (Demo)", "12 Valley View Lane, Ooty", 60, "24h hot water, blankets", True),
        ("VEN2-MAIN-GH", "Main Guest House (Demo)", "14 Valley View Lane, Ooty", 100, "Reception desk, warm lobby", True),
        ("VEN2-PHOTO", "Photography Garden (Demo)", "Pine Ridge Overlook, Ooty", 80, "Scenic winter backdrop", False),
    ]
    for vid, name, addr, cap, fac, conf in venues_meta:
        db.add(WeddingVenue(id=vid, event_id=evt2.id, name=name, address=addr, capacity=cap, facilities=fac, is_confirmed=conf, is_demo=True))
    db.flush()

    # Functions across Day 1, Day 2, Day 3
    funcs_meta = [
        (1, "VEN2-MAIN-GH", "Guest Arrival & Check-In", "Social", "2026-12-27", "10:00", "12:00"),
        (1, "VEN2-HALL", "Welcome Ceremony", "Ceremony", "2026-12-27", "18:00", "19:30"),
        (1, "VEN2-HALL", "Welcome Dinner", "Dining", "2026-12-27", "20:00", "21:30"),
        (2, "VEN2-GARDEN", "Mehendi Function", "Pre-Wedding", "2026-12-28", "10:00", "13:00"),
        (2, "VEN2-PHOTO", "Family Photography Session", "Photography", "2026-12-28", "15:30", "17:00"),
        (2, "VEN2-HALL", "Sangeet Night", "Celebration", "2026-12-28", "19:00", "21:30"),
        (3, "VEN2-HALL", "Main Wedding Ceremony", "Main Ceremony", "2026-12-29", "09:30", "12:00"),
        (3, "VEN2-HALL", "Wedding Lunch", "Dining", "2026-12-29", "13:00", "14:30"),
        (3, "VEN2-HALL", "Grand Reception", "Reception", "2026-12-29", "18:30", "21:00"),
    ]
    for idx, (dnum, vid, fname, cat, fdt, st, et) in enumerate(funcs_meta, start=1):
        db.add(
            WeddingFunction(
                id=f"FNC2-{idx:02d}",
                event_id=evt2.id,
                day_id=day_ids[dnum],
                day_number=dnum,
                venue_id=vid,
                name=fname,
                category=cat,
                function_date=fdt,
                start_time=st,
                end_time=et,
                guest_arrival_time=st,
                expected_guests=100,
                is_demo=True,
            )
        )

    # Accommodation: 20 rooms in Main Wedding Guest House + 10 rooms in Nearby Family Guest House
    p1 = AccommodationProperty(id="PRP2-MAIN", event_id=evt2.id, name="Main Wedding Guest House (Demo)", property_type="Guest House", address="14 Valley View Lane, Ooty", total_rooms=20, facilities="Heating, extra blankets, hot water", is_demo=True)
    p2 = AccommodationProperty(id="PRP2-FAM", event_id=evt2.id, name="Nearby Family Guest House (Demo)", property_type="Family Accommodation", address="12 Valley View Lane, Ooty", total_rooms=10, facilities="Family suites, warm dining lounge", is_demo=True)
    db.add_all([p1, p2])
    db.flush()

    first_room_id = None
    for i in range(1, 21):
        rid = f"ROM2-M{i:02d}"
        if i == 1:
            first_room_id = rid
        db.add(Room(id=rid, event_id=evt2.id, property_id=p1.id, room_number=f"1{i:02d}", room_type="Double Room", capacity=3, status="Assigned" if i == 1 else "Available"))
    for i in range(1, 11):
        db.add(Room(id=f"ROM2-F{i:02d}", event_id=evt2.id, property_id=p2.id, room_number=f"2{i:02d}", room_type="Family Room", capacity=4, status="Available"))

    # Sample guest in EVT1002 with approved room & transport
    demo_g2 = Guest(
        id="GST2001",
        event_id=evt2.id,
        full_name="Saran Kumar (Demo Guest)",
        mobile_number="9876543200",
        attendee_count=3,
        preferred_language="en",
        requires_accommodation=True,
        requires_transport=True,
        children_count=1,
        attending_days_json="[1,2,3]",
        status="CONFIRMED",
        access_token_hash=hash_guest_token("demo-token-gst2001"),
        is_demo=True,
    )
    db.add(demo_g2)
    db.flush()
    mems = [
        GuestMember(id="GST2001-M1", guest_id="GST2001", event_id=evt2.id, member_name="Saran Kumar", is_primary=True),
        GuestMember(id="GST2001-M2", guest_id="GST2001", event_id=evt2.id, member_name="Saran Family 1", is_primary=False),
        GuestMember(id="GST2001-M3", guest_id="GST2001", event_id=evt2.id, member_name="Saran Family 2", is_primary=False),
    ]
    db.add_all(mems)
    db.flush()
    allocate_seats_for_guest(db, evt2.id, demo_g2, mems, "SEED_AUTO_ALGORITHM")

    db.add(RoomAllocation(id="RAL2-01", event_id=evt2.id, property_id=p1.id, room_id=first_room_id, guest_id=demo_g2.id, occupants_count=3, checkin_date="2026-12-27", checkout_date="2026-12-29", status="Approved", qr_checkin_code="RM-EVT1002-DEMO01"))

    # Meals (100 guests)
    meals_meta = [
        (1, "2026-12-27", "Dinner", "20:00", "21:30", "Main Dining Hall", "Paneer Butter Masala, Veg Pulao"),
        (2, "2026-12-28", "Breakfast", "07:30", "09:30", "Guest House Lawn", "Idli, Pongal, Filter Coffee"),
        (2, "2026-12-28", "Lunch", "13:00", "14:30", "Garden Dining Pavilion", "Traditional Veg Sadya"),
        (3, "2026-12-29", "Wedding Lunch", "13:00", "15:00", "Main Dining Hall", "Royal Wedding Feast"),
    ]
    for idx, (dnum, mdt, mtype, st, et, loc, veg) in enumerate(meals_meta, start=1):
        db.add(MealSchedule(id=f"MEL2-{idx:02d}", event_id=evt2.id, day_number=dnum, meal_date=mdt, meal_type=mtype, start_time=st, end_time=et, dining_location=loc, expected_guests=100, hall_capacity=100, veg_options=veg, kids_food_options="Mild Khichdi & Fruit Cups", is_demo=True))

    # 2 Buses x 50 seats
    b1 = TransportVehicle(id="VEH2-01", event_id=evt2.id, vehicle_name="Bus 01 (Demo)", vehicle_type="Bus", seating_capacity=50, driver_name="Raju", driver_contact="+91-90000-20001", status="Scheduled", is_demo=True)
    b2 = TransportVehicle(id="VEH2-02", event_id=evt2.id, vehicle_name="Bus 02 (Demo)", vehicle_type="Bus", seating_capacity=50, driver_name="Murugan", driver_contact="+91-90000-20002", status="Scheduled", is_demo=True)
    db.add_all([b1, b2])
    db.flush()

    r1 = TransportRoute(id="RTE2-01", event_id=evt2.id, vehicle_id=b1.id, route_name="Main Wedding House -> Main Wedding Hall", pickup_location="Main Wedding Guest House", drop_location="Main Wedding Hall", departure_time="08:30 AM", return_time="10:00 PM", day_number=1)
    r2 = TransportRoute(id="RTE2-02", event_id=evt2.id, vehicle_id=b2.id, route_name="Guest House -> Garden Venue", pickup_location="Main Wedding Guest House", drop_location="Garden Venue", departure_time="09:15 AM", return_time="05:30 PM", day_number=2)
    db.add_all([r1, r2])
    db.flush()
    db.add(TransportAssignment(id="TAS2-01", event_id=evt2.id, route_id=r1.id, vehicle_id=b1.id, guest_id=demo_g2.id, seats_reserved=3))

    # Winter Recommendations & Photography
    db.add_all([
        WinterRecommendation(id="WNT2-01", event_id=evt2.id, category="COMFORT", title="Warm Drinking Water & Hot Beverage Counters (Demo)", description="Recommended warm ginger tea, coffee, and hot water stations near main foyer.", location="Main Wedding Hall Foyer", is_demo=True),
        WinterRecommendation(id="WNT2-02", event_id=evt2.id, category="COMFORT", title="Extra Blankets & Indoor Waiting Area (Demo)", description="Suggested warm blankets in guest rooms and indoor waiting lounge for elders.", location="Guest House", is_demo=True),
        WinterRecommendation(id="WNT2-03", event_id=evt2.id, category="PHOTOGRAPHY", title="Golden Hour Winter Garden Photoshoot (Demo)", description="Recommended sunset & pine ridge portrait session.", location="Photography Garden", recommended_time="04:30 PM - 05:45 PM", is_demo=True),
    ])

    # Leisure Destinations
    db.add_all([
        LeisureDestination(id="LSR2-01", event_id=evt2.id, name="Botanical Garden Viewpoint (Optional Demo)", description="Scenic winter botanical walk during afternoon break.", address="Garden Road, Ooty", distance_from_venue="3.2 km", travel_time="12 mins", suggested_duration="1.5 hours", transport_note="Optional self-arranged visit", is_demo=True),
        LeisureDestination(id="LSR2-02", event_id=evt2.id, name="Ooty Lake Promenade (Optional Demo)", description="Family-friendly lakeside stroll.", address="Lake Road, Ooty", distance_from_venue="4.5 km", travel_time="15 mins", suggested_duration="1 hour", transport_note="Optional self-arranged visit", is_demo=True),
    ])

    # Kids Activities
    db.add_all([
        KidsActivity(id="KID2-01", event_id=evt2.id, day_number=2, activity_date="2026-12-28", name="Drawing & Colouring Corner (Demo)", start_time="10:30", end_time="12:00", location="Indoor Kids Zone", age_group="4-12 years", capacity=25, supervisor_contact="Coordinator Priya (+91-90000-30001)", is_demo=True),
        KidsActivity(id="KID2-02", event_id=evt2.id, day_number=2, activity_date="2026-12-28", name="Indoor Games & Storytelling (Demo)", start_time="15:00", end_time="16:30", location="Indoor Kids Zone", age_group="4-12 years", capacity=25, supervisor_contact="Coordinator Priya (+91-90000-30001)", is_demo=True),
    ])


if __name__ == "__main__":
    seed_database()
    print("ShaadiShield AI demo database seeded successfully.")
