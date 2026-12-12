"""Resend API email notification service for VIGIL Contact Us submissions."""
from __future__ import annotations

import html
import logging
from dataclasses import dataclass

import httpx

from app.core import config
from app.models import ContactMessage

logger = logging.getLogger("vigil.email")

RESEND_EMAILS_URL = "https://api.resend.com/emails"


@dataclass
class EmailDeliveryResult:
    status: str  # sent | failed | skipped
    provider_id: str | None = None
    error: str = ""


def build_contact_email_payload(msg: ContactMessage, *, from_addr: str, to_addr: str) -> dict:
    """Build VIGIL-branded HTML + plain-text Resend email payload with safe HTML escaping."""
    safe_name = html.escape(msg.name)
    safe_email = html.escape(msg.email)
    safe_company = html.escape(msg.company or "Not specified")
    safe_subject = html.escape(msg.subject or "General Inquiry")
    safe_message = html.escape(msg.message).replace("\n", "<br />")
    submitted_at = msg.at.isoformat() if msg.at else ""

    email_subject = f"[VIGIL Contact #{msg.id}] {msg.subject or f'New inquiry from {msg.name}'}"

    html_body = f"""\
<!doctype html>
<html>
  <body style="margin:0;padding:24px;background-color:#030612;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#e2e8f0;">
    <div style="max-width:620px;margin:0 auto;background:#0b1229;border:1px solid rgba(34,211,238,0.25);border-radius:14px;overflow:hidden;">
      <div style="padding:20px 24px;background:linear-gradient(135deg,#070c1d 0%,#101a38 100%);border-bottom:1px solid rgba(34,211,238,0.2);">
        <div style="font-size:11px;letter-spacing:0.18em;text-transform:uppercase;color:#22d3ee;font-weight:700;">VIGIL Enterprise Threat Defense</div>
        <h1 style="margin:6px 0 0;font-size:18px;color:#ffffff;">New Contact Us Submission (#{msg.id})</h1>
      </div>
      <div style="padding:24px;font-size:14px;line-height:1.6;">
        <table style="width:100%;border-collapse:collapse;margin-bottom:18px;font-size:13px;">
          <tr><td style="padding:6px 0;color:#94a3b8;width:130px;">Sender Name</td><td style="padding:6px 0;color:#ffffff;font-weight:600;">{safe_name}</td></tr>
          <tr><td style="padding:6px 0;color:#94a3b8;">Sender Email</td><td style="padding:6px 0;color:#22d3ee;">{safe_email}</td></tr>
          <tr><td style="padding:6px 0;color:#94a3b8;">Organization</td><td style="padding:6px 0;color:#e2e8f0;">{safe_company}</td></tr>
          <tr><td style="padding:6px 0;color:#94a3b8;">Subject</td><td style="padding:6px 0;color:#ffffff;">{safe_subject}</td></tr>
          <tr><td style="padding:6px 0;color:#94a3b8;">Submitted (UTC)</td><td style="padding:6px 0;color:#cbd5e1;font-family:monospace;">{html.escape(submitted_at)}</td></tr>
          <tr><td style="padding:6px 0;color:#94a3b8;">Message ID</td><td style="padding:6px 0;color:#cbd5e1;font-family:monospace;">#{msg.id}</td></tr>
        </table>
        <div style="padding:16px;background:#050814;border:1px solid #1e293b;border-radius:10px;color:#f1f5f9;">
          <div style="font-size:11px;text-transform:uppercase;letter-spacing:0.12em;color:#94a3b8;margin-bottom:8px;">Message</div>
          <div>{safe_message}</div>
        </div>
        <p style="margin:18px 0 0;font-size:12px;color:#94a3b8;">
          Reply directly to this email to respond to {safe_name} ({safe_email}).
        </p>
      </div>
    </div>
  </body>
</html>"""

    text_body = (
        f"VIGIL Enterprise Threat Defense — New Contact Submission (#{msg.id})\n"
        f"------------------------------------------------------------\n"
        f"Message ID:    #{msg.id}\n"
        f"Submitted UTC: {submitted_at}\n"
        f"Sender Name:   {msg.name}\n"
        f"Sender Email:  {msg.email}\n"
        f"Organization:  {msg.company or 'Not specified'}\n"
        f"Subject:       {msg.subject or 'General Inquiry'}\n\n"
        f"Message:\n{msg.message}\n"
    )

    return {
        "from": from_addr,
        "to": [to_addr],
        "reply_to": msg.email,
        "subject": email_subject[:200],
        "html": html_body,
        "text": text_body,
    }


def send_contact_notification(msg: ContactMessage) -> EmailDeliveryResult:
    """Send contact notification email via Resend REST API. Never raises on delivery error."""
    api_key = config.RESEND_API_KEY
    from_addr = config.EMAIL_FROM
    to_addr = config.CONTACT_NOTIFICATION_EMAIL

    if not api_key or not from_addr or not to_addr:
        return EmailDeliveryResult(
            status="skipped",
            error="Email notification not configured (RESEND_API_KEY or EMAIL_FROM missing).",
        )

    payload = build_contact_email_payload(msg, from_addr=from_addr, to_addr=to_addr)

    try:
        resp = httpx.post(
            RESEND_EMAILS_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=config.RESEND_TIMEOUT_SECONDS,
        )
        if 200 <= resp.status_code < 300:
            data = resp.json() if resp.content else {}
            provider_id = str(data.get("id") or "")[:120] or None
            return EmailDeliveryResult(status="sent", provider_id=provider_id, error="")

        detail = ""
        try:
            err_json = resp.json()
            detail = str(err_json.get("message") or err_json.get("name") or "")[:240]
        except Exception:
            detail = ""
        err_msg = f"Resend API returned HTTP {resp.status_code}" + (f": {detail}" if detail else "")
        logger.warning("Contact #%s email delivery failed: %s", msg.id, err_msg)
        return EmailDeliveryResult(status="failed", error=err_msg)
    except httpx.HTTPError as exc:
        err_msg = f"Resend request error ({type(exc).__name__})"
        logger.warning("Contact #%s email delivery failed: %s", msg.id, err_msg)
        return EmailDeliveryResult(status="failed", error=err_msg)
    except Exception as exc:
        err_msg = f"Unexpected email error ({type(exc).__name__})"
        logger.warning("Contact #%s email delivery failed: %s", msg.id, err_msg)
        return EmailDeliveryResult(status="failed", error=err_msg)
