"""OTP generation, Redis (Upstash REST) storage, and Brevo email delivery."""

import json
import secrets
import time
import requests

from app.config import get_settings

# Fallback in-memory store if Upstash REST URL/Token are not configured yet
_MEMORY_OTP_STORE: dict[str, tuple[str, float]] = {}
OTP_TTL_SECONDS = 300  # 5 minutes


def _otp_key(purpose: str, email: str) -> str:
    return f"otp:{purpose}:{email.lower().strip()}"


def generate_otp() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def store_otp(purpose: str, email: str, otp: str) -> None:
    settings = get_settings()
    key = _otp_key(purpose, email)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}/{otp}?EX={OTP_TTL_SECONDS}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_OTP_STORE[key] = (otp, time.time() + OTP_TTL_SECONDS)


def verify_and_consume_otp(purpose: str, email: str, otp: str) -> bool:
    settings = get_settings()
    key = _otp_key(purpose, email)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        stored = resp.json().get("result")
        if stored and str(stored) == str(otp).strip():
            requests.post(f"{base}/del/{key}", headers=headers, timeout=5)
            return True
        return False

    entry = _MEMORY_OTP_STORE.get(key)
    if not entry:
        return False
    stored_otp, expires_at = entry
    if time.time() > expires_at:
        _MEMORY_OTP_STORE.pop(key, None)
        return False
    if str(stored_otp) == str(otp).strip():
        _MEMORY_OTP_STORE.pop(key, None)
        return True
    return False


def send_otp_email(email: str, otp: str, purpose: str) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    subject = (
        "Verify your SplitMate email"
        if purpose == "signup"
        else "Reset your SplitMate password"
    )
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 480px; margin: auto; padding: 24px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate</h2>
      <p style="color: #374151; font-size: 14px;">Your one-time verification code is:</p>
      <div style="font-size: 32px; font-weight: 800; letter-spacing: 6px; color: #111827; margin: 16px 0;">{otp}</div>
      <p style="color: #6b7280; font-size: 12px;">This code expires in 5 minutes. If you didn't request this, you can safely ignore this email.</p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": email}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


INVITE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
_MEMORY_INVITE_STORE: dict[str, tuple[dict, float]] = {}


def store_invite(token: str, group_id: int, email: str) -> None:
    settings = get_settings()
    key = f"invite:{token}"
    payload = json.dumps({"group_id": group_id, "email": email.lower().strip()})

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            params={"EX": INVITE_TTL_SECONDS},
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_INVITE_STORE[key] = (
        {"group_id": group_id, "email": email.lower().strip()},
        time.time() + INVITE_TTL_SECONDS,
    )


def consume_invite(token: str) -> dict | None:
    settings = get_settings()
    key = f"invite:{token}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        if not raw:
            return None
        requests.post(f"{base}/del/{key}", headers=headers, timeout=5)
        return json.loads(raw)

    entry = _MEMORY_INVITE_STORE.pop(key, None)
    if not entry:
        return None
    data, expires_at = entry
    if time.time() > expires_at:
        return None
    return data


def send_pending_invite_email(
    to_email: str, inviter_name: str, group_name: str, invite_link: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">{inviter_name} invited you to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Click the button below to verify your email with OTP, create your account, and automatically join <strong>{group_name}</strong>:
      </p>
      <div style="margin: 22px 0;">
        <a href="{invite_link}" style="background: #059669; color: #ffffff; padding: 12px 22px; border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 14px; display: inline-block;">
          Accept Invite &amp; Join Group
        </a>
      </div>
      <p style="color: #6b7280; font-size: 12px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email}],
            "subject": f"{inviter_name} invited you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_group_invite_email(
    to_email: str, to_name: str, inviter_name: str, group_name: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">You've been added to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{inviter_name}</strong> added you to the group <strong>{group_name}</strong> on SplitMate. Log in to view shared expenses and settle up effortlessly.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"{inviter_name} added you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


INVITE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
_MEMORY_INVITE_STORE: dict[str, tuple[dict, float]] = {}


def store_invite(token: str, group_id: int, email: str) -> None:
    settings = get_settings()
    key = f"invite:{token}"
    payload = json.dumps({"group_id": group_id, "email": email.lower().strip()})

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            params={"EX": INVITE_TTL_SECONDS},
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_INVITE_STORE[key] = (
        {"group_id": group_id, "email": email.lower().strip()},
        time.time() + INVITE_TTL_SECONDS,
    )


def consume_invite(token: str) -> dict | None:
    settings = get_settings()
    key = f"invite:{token}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        if not raw:
            return None
        requests.post(f"{base}/del/{key}", headers=headers, timeout=5)
        return json.loads(raw)

    entry = _MEMORY_INVITE_STORE.pop(key, None)
    if not entry:
        return None
    data, expires_at = entry
    if time.time() > expires_at:
        return None
    return data


def send_pending_invite_email(
    to_email: str, inviter_name: str, group_name: str, invite_link: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">{inviter_name} invited you to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Click the button below to verify your email with OTP, create your account, and automatically join <strong>{group_name}</strong>:
      </p>
      <div style="margin: 22px 0;">
        <a href="{invite_link}" style="background: #059669; color: #ffffff; padding: 12px 22px; border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 14px; display: inline-block;">
          Accept Invite &amp; Join Group
        </a>
      </div>
      <p style="color: #6b7280; font-size: 12px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email}],
            "subject": f"{inviter_name} invited you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_welcome_email(email: str, name: str) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">Welcome to SplitMate, {first_name}! 🎉</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Your account is all set. You can now create groups, track shared expenses, and settle balances with friends effortlessly.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": email, "name": name}],
            "subject": "Welcome to SplitMate! 🎉",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


INVITE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
_MEMORY_INVITE_STORE: dict[str, tuple[dict, float]] = {}


def store_invite(token: str, group_id: int, email: str) -> None:
    settings = get_settings()
    key = f"invite:{token}"
    payload = json.dumps({"group_id": group_id, "email": email.lower().strip()})

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            params={"EX": INVITE_TTL_SECONDS},
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_INVITE_STORE[key] = (
        {"group_id": group_id, "email": email.lower().strip()},
        time.time() + INVITE_TTL_SECONDS,
    )


def consume_invite(token: str) -> dict | None:
    settings = get_settings()
    key = f"invite:{token}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        if not raw:
            return None
        requests.post(f"{base}/del/{key}", headers=headers, timeout=5)
        return json.loads(raw)

    entry = _MEMORY_INVITE_STORE.pop(key, None)
    if not entry:
        return None
    data, expires_at = entry
    if time.time() > expires_at:
        return None
    return data


def send_pending_invite_email(
    to_email: str, inviter_name: str, group_name: str, invite_link: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">{inviter_name} invited you to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Click the button below to verify your email with OTP, create your account, and automatically join <strong>{group_name}</strong>:
      </p>
      <div style="margin: 22px 0;">
        <a href="{invite_link}" style="background: #059669; color: #ffffff; padding: 12px 22px; border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 14px; display: inline-block;">
          Accept Invite &amp; Join Group
        </a>
      </div>
      <p style="color: #6b7280; font-size: 12px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email}],
            "subject": f"{inviter_name} invited you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_group_invite_email(
    to_email: str, to_name: str, inviter_name: str, group_name: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">You've been added to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{inviter_name}</strong> added you to the group <strong>{group_name}</strong> on SplitMate. Log in to view shared expenses and settle up effortlessly.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"{inviter_name} added you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


INVITE_TTL_SECONDS = 7 * 24 * 3600  # 7 days
_MEMORY_INVITE_STORE: dict[str, tuple[dict, float]] = {}


def store_invite(token: str, group_id: int, email: str) -> None:
    settings = get_settings()
    key = f"invite:{token}"
    payload = json.dumps({"group_id": group_id, "email": email.lower().strip()})

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            params={"EX": INVITE_TTL_SECONDS},
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_INVITE_STORE[key] = (
        {"group_id": group_id, "email": email.lower().strip()},
        time.time() + INVITE_TTL_SECONDS,
    )


def consume_invite(token: str) -> dict | None:
    settings = get_settings()
    key = f"invite:{token}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        if not raw:
            return None
        requests.post(f"{base}/del/{key}", headers=headers, timeout=5)
        return json.loads(raw)

    entry = _MEMORY_INVITE_STORE.pop(key, None)
    if not entry:
        return None
    data, expires_at = entry
    if time.time() > expires_at:
        return None
    return data


def send_pending_invite_email(
    to_email: str, inviter_name: str, group_name: str, invite_link: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">{inviter_name} invited you to "{group_name}" on SplitMate!</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Click the button below to verify your email with OTP, create your account, and automatically join <strong>{group_name}</strong>:
      </p>
      <div style="margin: 22px 0;">
        <a href="{invite_link}" style="background: #059669; color: #ffffff; padding: 12px 22px; border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 14px; display: inline-block;">
          Accept Invite &amp; Join Group
        </a>
      </div>
      <p style="color: #6b7280; font-size: 12px;">
        Share. Track. Settle.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email}],
            "subject": f"{inviter_name} invited you to {group_name} on SplitMate",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_expense_split_email(
    to_email: str,
    to_name: str,
    title: str,
    total_rupees: float,
    share_rupees: float,
    paid_by_name: str,
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">New Expense Added: {title}</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        <strong>{paid_by_name}</strong> added <strong>{title}</strong> (Total: ₹{total_rupees:,.2f}).<br/>
        Your share is <strong style="color: #059669;">₹{share_rupees:,.2f}</strong>.
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to mark it paid or upload a payment screenshot.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": f"SplitMate: {paid_by_name} added '{title}' (Your share: ₹{share_rupees:,.2f})",
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def send_settlement_notification_email(
    to_email: str, to_name: str, subject: str, body_text: str
) -> bool:
    settings = get_settings()
    if not settings.brevo_api_key or not settings.brevo_sender_email:
        return False

    first_name = (to_name or "there").strip().split()[0]
    html_content = f"""
    <div style="font-family: Inter, sans-serif; max-width: 520px; margin: auto; padding: 28px; border: 1px solid #e5e7eb; border-radius: 16px;">
      <h2 style="color: #059669; margin-bottom: 8px;">SplitMate Settlement Update</h2>
      <p style="color: #374151; font-size: 14px; line-height: 1.6;">
        Hi {first_name},<br/><br/>
        {body_text}
      </p>
      <p style="color: #6b7280; font-size: 12px; margin-top: 20px;">
        Log in to SplitMate to view details.<br/>— Team SplitMate
      </p>
    </div>
    """

    resp = requests.post(
        "https://api.brevo.com/v3/smtp/email",
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
        },
        json={
            "sender": {
                "name": settings.brevo_sender_name,
                "email": settings.brevo_sender_email,
            },
            "to": [{"email": to_email, "name": to_name}],
            "subject": subject,
            "htmlContent": html_content,
        },
        timeout=8,
    )
    return resp.status_code in (200, 201, 202)


_MEMORY_PROOF_STORE: dict[int, dict] = {}


def set_proof_state(settlement_id: int, data: dict) -> None:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"
    payload = json.dumps(data)

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=payload,
            timeout=5,
        )
        resp.raise_for_status()
        return

    _MEMORY_PROOF_STORE[settlement_id] = data


def get_proof_state(settlement_id: int) -> dict:
    settings = get_settings()
    key = f"settlement_proof:{settlement_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        resp.raise_for_status()
        raw = resp.json().get("result")
        return json.loads(raw) if raw else {}

    return _MEMORY_PROOF_STORE.get(settlement_id, {})


_MEMORY_NOTIF_STORE: dict[int, list[dict]] = {}


def add_user_notification(
    user_id: int, title: str, subtitle: str, link: str = "/settlements"
) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    item = {
        "id": f"n-{int(time.time() * 1000)}-{secrets.token_hex(3)}",
        "title": title,
        "subtitle": subtitle,
        "link": link,
        "unread": True,
    }
    items = get_user_notifications(user_id)
    items.insert(0, item)
    items = items[:30]

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items


def get_user_notifications(user_id: int) -> list[dict]:
    settings = get_settings()
    key = f"notifications:{user_id}"

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        base = settings.upstash_redis_rest_url.rstrip("/")
        headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
        resp = requests.get(f"{base}/get/{key}", headers=headers, timeout=5)
        if resp.ok:
            raw = resp.json().get("result")
            return json.loads(raw) if raw else []
        return []

    return list(_MEMORY_NOTIF_STORE.get(user_id, []))


def mark_user_notifications_read(user_id: int) -> None:
    settings = get_settings()
    key = f"notifications:{user_id}"
    items = get_user_notifications(user_id)
    for item in items:
        item["unread"] = False

    if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
        url = f"{settings.upstash_redis_rest_url.rstrip('/')}/set/{key}"
        requests.post(
            url,
            headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            data=json.dumps(items),
            timeout=5,
        )
        return

    _MEMORY_NOTIF_STORE[user_id] = items
