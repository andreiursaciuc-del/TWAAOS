from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.event import Event, EventStatus, ParticipationMode
from app.models.feedback import Feedback
from app.models.user import AuthProvider, User, UserRole
from app.services.security import hash_password


def seed_local_auth_users(db: Session) -> None:
    legacy_email_aliases = {
        settings.seed_admin_email: ["admin@twaaos.local"],
        settings.seed_organizer_email: ["organizer@twaaos.local"],
    }
    seed_specs = [
        {
            "email": settings.seed_admin_email,
            "password": settings.seed_admin_password,
            "full_name": settings.seed_admin_full_name,
            "role": UserRole.ADMIN,
        },
        {
            "email": settings.seed_organizer_email,
            "password": settings.seed_organizer_password,
            "full_name": settings.seed_organizer_full_name,
            "role": UserRole.ORGANIZER,
        },
    ]

    for spec in seed_specs:
        if not spec["email"] or not spec["password"]:
            continue

        user = db.scalar(select(User).where(User.email == spec["email"]))
        for legacy_email in legacy_email_aliases.get(spec["email"], []):
            legacy_user = db.scalar(select(User).where(User.email == legacy_email))
            if legacy_user is None:
                continue

            if user is not None and legacy_user.id != user.id:
                legacy_user.email = f"legacy-{legacy_user.role.value}-{legacy_user.id}@twaaos-sic.ro"
                legacy_user.is_active = False
                continue

            legacy_user.email = spec["email"]
            user = legacy_user

        if user is None:
            user = User(
                full_name=spec["full_name"],
                email=spec["email"],
                password_hash=hash_password(spec["password"]),
                role=spec["role"],
                auth_provider=AuthProvider.LOCAL,
                is_active=True,
            )
            db.add(user)
            continue

        if user.auth_provider != AuthProvider.LOCAL:
            continue

        user.full_name = spec["full_name"]
        user.role = spec["role"]
        user.is_active = True
        if user.password_hash is None:
            user.password_hash = hash_password(spec["password"])

    db.commit()


def seed_demo_events(db: Session) -> None:
    organizer = db.scalar(select(User).where(User.email == settings.seed_organizer_email))
    if organizer is None:
        return

    base_date = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0)
    demo_specs = [
        {
            "title": "Retro proiecte studentesti",
            "description": "Sesiune de prezentare si retrospectiva pentru proiectele finalizate in semestrul anterior.",
            "start_at": base_date - timedelta(days=10),
            "end_at": base_date - timedelta(days=10) + timedelta(hours=2),
            "faculty": "FIESC",
            "category": "academic",
            "location": "Amfiteatrul B",
            "participation_mode": ParticipationMode.ONSITE,
            "capacity": 90,
            "is_free_entry": True,
            "registration_url": None,
            "qr_code_url": "https://example.com/qr/retro-proiecte",
            "sponsors": ["USV"],
            "materials_url": "https://example.com/materiale/retro-proiecte",
        },
        {
            "title": "Workshop React pentru studenti",
            "description": "Sesiune practica despre dezvoltarea de interfete moderne pentru aplicatii universitare.",
            "start_at": base_date + timedelta(days=2),
            "end_at": base_date + timedelta(days=2, hours=2),
            "faculty": "FIESC",
            "category": "academic",
            "location": "Corpul E, Sala 201",
            "participation_mode": ParticipationMode.HYBRID,
            "capacity": 60,
            "is_free_entry": True,
            "registration_url": "https://forms.google.com/workshop-react-usv",
            "qr_code_url": "https://example.com/qr/react-workshop",
            "sponsors": ["USV", "ACM Student Chapter"],
            "materials_url": "https://example.com/materiale/react-workshop",
        },
        {
            "title": "Targ de cariere IT&C",
            "description": "Eveniment dedicat oportunitatilor de internship si job pentru studentii din domeniul IT&C.",
            "start_at": base_date + timedelta(days=5),
            "end_at": base_date + timedelta(days=5, hours=4),
            "faculty": "FIESC",
            "category": "cariera",
            "location": "Aula mare",
            "participation_mode": ParticipationMode.ONSITE,
            "capacity": 150,
            "is_free_entry": True,
            "registration_url": "https://events.usv.ro/targ-cariere",
            "qr_code_url": "https://example.com/qr/targ-cariere",
            "sponsors": ["USV", "Partners Tech"],
            "materials_url": "https://example.com/materiale/targ-cariere",
        },
        {
            "title": "Hackathon civic USV",
            "description": "Competitie de echipe cu provocari practice, mentorat si prezentari finale in aceeasi zi.",
            "start_at": base_date + timedelta(days=11),
            "end_at": base_date + timedelta(days=11, hours=8),
            "faculty": "Informatica",
            "category": "voluntariat",
            "location": "Online + Laborator Cloud",
            "participation_mode": ParticipationMode.HYBRID,
            "capacity": 80,
            "is_free_entry": False,
            "registration_url": "https://hackathon.usv.ro/register",
            "qr_code_url": "https://example.com/qr/hackathon-usv",
            "sponsors": ["USV", "Open Source Hub"],
            "materials_url": "https://example.com/materiale/hackathon",
        },
    ]

    created_any = False
    for spec in demo_specs:
        existing = db.scalar(
            select(Event).where(
                Event.organizer_id == organizer.id,
                Event.title == spec["title"],
            )
        )
        if existing is not None:
            continue

        db.add(
            Event(
                **spec,
                organizer_id=organizer.id,
                status=EventStatus.APPROVED,
                is_published=True,
            )
        )
        created_any = True

    if created_any:
        db.commit()

    student = db.scalar(select(User).where(User.role == UserRole.STUDENT))
    past_event = db.scalar(
        select(Event).where(
            Event.title == "Retro proiecte studentesti",
            Event.organizer_id == organizer.id,
        )
    )
    if student is not None and past_event is not None:
        existing_feedback = db.scalar(
            select(Feedback).where(
                Feedback.user_id == student.id,
                Feedback.event_id == past_event.id,
            )
        )
        if existing_feedback is None:
            db.add(
                Feedback(
                    user_id=student.id,
                    event_id=past_event.id,
                    rating=5,
                    comment="Eveniment bine organizat si util pentru orientarea in proiectele viitoare.",
                )
            )
            db.commit()
