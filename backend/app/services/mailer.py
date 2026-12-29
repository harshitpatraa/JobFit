import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import get_settings

log = logging.getLogger(__name__)


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class ConsoleMailer:
    """Dev default: prints the email (including the link) to the server log."""

    def send(self, to: str, subject: str, body: str) -> None:
        log.info("EMAIL to=%s subject=%s\n%s", to, subject, body)


class SMTPMailer:
    def send(self, to: str, subject: str, body: str) -> None:
        s = get_settings()
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = s.mail_from, to, subject
        msg.set_content(body)
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
                smtp.starttls()
                if s.smtp_user:
                    smtp.login(s.smtp_user, s.smtp_password or "")
                smtp.send_message(msg)
        except Exception:  # never let a mail failure break the request
            log.exception("failed to send email to %s", to)


def get_mailer() -> Mailer:
    return SMTPMailer() if get_settings().smtp_host else ConsoleMailer()


def verification_email(link: str) -> tuple[str, str]:
    return "Verify your email", f"Welcome to Resume Analyzer.\n\nConfirm your email address:\n{link}\n\nThe link expires in 24 hours."


def reset_email(link: str) -> tuple[str, str]:
    return "Reset your password", f"Someone asked to reset your Resume Analyzer password.\n\nChoose a new one here:\n{link}\n\nThe link expires in 30 minutes and works once. If this wasn't you, ignore this email."
