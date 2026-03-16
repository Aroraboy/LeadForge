"""
Email Service
Handles personalized email delivery via SMTP (Gmail) or SendGrid.
Enforces daily send limits to avoid spam flags.
"""
import asyncio
import random
from datetime import datetime, date
from typing import Dict, Optional
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.core.config import settings


class EmailService:
    """Send personalized outreach emails with rate limiting."""

    _sent_today: int = 0
    _reset_date: Optional[date] = None

    def _check_and_reset_counter(self):
        today = date.today()
        if self._reset_date != today:
            self._sent_today = 0
            self._reset_date = today

    def can_send(self) -> bool:
        self._check_and_reset_counter()
        return self._sent_today < settings.MAX_EMAILS_PER_DAY

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        sender_name: Optional[str] = None,
        sender_email: Optional[str] = None,
    ) -> Dict[str, bool | str]:
        """Send a single email with rate limiting."""
        if not self.can_send():
            return {
                "success": False,
                "error": f"Daily email limit ({settings.MAX_EMAILS_PER_DAY}) reached",
            }

        _sender_name = sender_name or settings.SENDER_NAME
        _sender_email = sender_email or settings.SMTP_USER

        if settings.EMAIL_PROVIDER == "sendgrid":
            result = await self._send_sendgrid(
                to_email, subject, body, _sender_name, _sender_email
            )
        else:
            result = await self._send_smtp(
                to_email, subject, body, _sender_name, _sender_email
            )

        if result["success"]:
            self._sent_today += 1
            # Human-like delay between emails (3-8 seconds)
            await asyncio.sleep(random.uniform(3, 8))

        return result

    async def _send_smtp(
        self,
        to_email: str,
        subject: str,
        body: str,
        sender_name: str,
        sender_email: str,
    ) -> Dict:
        """Send via SMTP (Gmail, etc.)."""
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{sender_name} <{sender_email}>"
        msg["To"] = to_email

        # Plain text version
        text_part = MIMEText(body, "plain")
        # HTML version (simple formatting)
        html_body = body.replace("\n", "<br>")
        html_part = MIMEText(
            f"<html><body style='font-family:sans-serif;max-width:600px'>{html_body}</body></html>",
            "html",
        )

        msg.attach(text_part)
        msg.attach(html_part)

        try:
            smtp = aiosmtplib.SMTP(
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                start_tls=True,
            )
            await smtp.connect()
            await smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            await smtp.send_message(msg)
            await smtp.quit()

            return {"success": True, "sent_at": datetime.utcnow().isoformat()}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _send_sendgrid(
        self,
        to_email: str,
        subject: str,
        body: str,
        sender_name: str,
        sender_email: str,
    ) -> Dict:
        """Send via SendGrid API."""
        try:
            import sendgrid as sg_module
            from sendgrid.helpers.mail import Mail, Email, To, Content

            sg = sg_module.SendGridAPIClient(api_key=settings.SENDGRID_API_KEY)
            mail = Mail(
                from_email=Email(sender_email, sender_name),
                to_emails=To(to_email),
                subject=subject,
                plain_text_content=Content("text/plain", body),
            )

            response = sg.client.mail.send.post(request_body=mail.get())
            success = response.status_code in (200, 201, 202)

            return {
                "success": success,
                "sent_at": datetime.utcnow().isoformat(),
                "status_code": response.status_code,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_remaining_quota(self) -> Dict[str, int]:
        self._check_and_reset_counter()
        return {
            "sent_today": self._sent_today,
            "remaining": settings.MAX_EMAILS_PER_DAY - self._sent_today,
            "daily_limit": settings.MAX_EMAILS_PER_DAY,
        }


# Singleton
email_service = EmailService()
