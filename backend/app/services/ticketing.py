from __future__ import annotations

import hashlib
import hmac
import json
from datetime import UTC, datetime
from io import BytesIO

import qrcode
import qrcode.image.svg

from app.core.config import settings
from app.models.enrollment import Enrollment
from app.models.event import Event
from app.models.user import User


def _normalize_datetime(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def build_ticket_payload(*, event: Event, enrollment: Enrollment, user: User) -> str:
    payload = {
        "ticket_version": 1,
        "event_id": event.id,
        "enrollment_id": enrollment.id,
        "user_id": user.id,
        "student_email": user.email,
        "status": enrollment.status.value,
        "event_start_at": _normalize_datetime(event.start_at).isoformat(),
        "issued_at": datetime.now(UTC).isoformat(),
    }
    payload_json = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    signature = hmac.new(
        settings.session_secret_key.encode("utf-8"),
        payload_json.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return json.dumps({"payload": payload, "signature": signature}, ensure_ascii=True, separators=(",", ":"))


def generate_ticket_qr_svg(value: str) -> str:
    image = qrcode.make(value, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    buffer = BytesIO()
    image.save(buffer)
    return buffer.getvalue().decode("utf-8")


def build_ticket_html(*, event: Event, enrollment: Enrollment, user: User, qr_svg: str) -> str:
    start_at = _normalize_datetime(event.start_at).astimezone(UTC).strftime("%d.%m.%Y %H:%M UTC")
    end_at = _normalize_datetime(event.end_at).astimezone(UTC).strftime("%d.%m.%Y %H:%M UTC")
    return f"""<!DOCTYPE html>
<html lang="ro">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Bilet TWAAOS-SIC - {event.title}</title>
    <style>
      :root {{
        color-scheme: light;
        font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif;
        color: #14213d;
        background: #eef4fb;
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 24px;
        background:
          radial-gradient(circle at top, rgba(252, 163, 17, 0.18), transparent 24%),
          linear-gradient(135deg, #f6f3eb 0%, #edf3f8 100%);
      }}
      .ticket {{
        width: min(780px, 100%);
        background: rgba(255, 255, 255, 0.96);
        border: 1px solid rgba(20, 33, 61, 0.08);
        border-radius: 28px;
        box-shadow: 0 28px 60px rgba(20, 33, 61, 0.12);
        overflow: hidden;
      }}
      .ticket-header {{
        padding: 28px 28px 18px;
        background: #14213d;
        color: #ffffff;
      }}
      .ticket-header p {{
        margin: 0 0 10px;
        text-transform: uppercase;
        letter-spacing: 0.18em;
        font-size: 0.78rem;
        opacity: 0.8;
      }}
      .ticket-header h1 {{
        margin: 0;
        font-size: clamp(2rem, 4vw, 3rem);
      }}
      .ticket-body {{
        display: grid;
        grid-template-columns: minmax(0, 1.25fr) 280px;
        gap: 24px;
        padding: 28px;
      }}
      .details {{
        display: grid;
        gap: 14px;
      }}
      .details-card {{
        padding: 16px 18px;
        border-radius: 18px;
        background: rgba(20, 33, 61, 0.05);
      }}
      .details-card strong {{
        display: block;
        margin-bottom: 6px;
        color: #243b53;
      }}
      .qr-panel {{
        border-left: 1px dashed rgba(20, 33, 61, 0.18);
        padding-left: 24px;
        display: grid;
        gap: 14px;
        align-content: start;
      }}
      .qr-card {{
        padding: 16px;
        border-radius: 22px;
        background: #ffffff;
        border: 1px solid rgba(20, 33, 61, 0.08);
        display: grid;
        place-items: center;
      }}
      .qr-card svg {{
        width: 100%;
        height: auto;
      }}
      .status {{
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 8px 12px;
        border-radius: 999px;
        background: rgba(252, 163, 17, 0.16);
        color: #9c5a00;
        font-weight: 700;
      }}
      .footnote {{
        margin: 0;
        color: #52606d;
        line-height: 1.6;
      }}
      @media (max-width: 760px) {{
        .ticket-body {{
          grid-template-columns: 1fr;
        }}
        .qr-panel {{
          border-left: none;
          border-top: 1px dashed rgba(20, 33, 61, 0.18);
          padding-left: 0;
          padding-top: 24px;
        }}
      }}
    </style>
  </head>
  <body>
    <article class="ticket">
      <header class="ticket-header">
        <p>TWAAOS-SIC Student Ticket</p>
        <h1>{event.title}</h1>
      </header>
      <section class="ticket-body">
        <div class="details">
          <span class="status">Confirmat pentru acces</span>
          <div class="details-card">
            <strong>Student</strong>
            <span>{user.full_name} ({user.email})</span>
          </div>
          <div class="details-card">
            <strong>Locatie</strong>
            <span>{event.location}</span>
          </div>
          <div class="details-card">
            <strong>Interval</strong>
            <span>{start_at} - {end_at}</span>
          </div>
          <div class="details-card">
            <strong>Bilet</strong>
            <span>Enrollment #{enrollment.id} | Event #{event.id}</span>
          </div>
          <p class="footnote">
            Acest bilet a fost generat automat pe baza inscrierii confirmate in platforma.
            Codul QR poate fi folosit pentru identificare rapida la intrare sau pentru validarea participarii.
          </p>
        </div>
        <aside class="qr-panel">
          <div class="qr-card">{qr_svg}</div>
          <p class="footnote">
            Pastreaza acest bilet disponibil pe telefon sau tiparit. Codul este unic pentru studentul si evenimentul selectat.
          </p>
        </aside>
      </section>
    </article>
  </body>
</html>
"""
