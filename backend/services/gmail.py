from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Protocol
from urllib.parse import urlencode

import requests
from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.encryption import (
    CredentialEncryptionError,
    decrypt_secret,
    encrypt_secret,
)
from ..models import GmailIntegration

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def _google_auth_expiry(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=None)
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _database_expiry(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class GmailServiceError(RuntimeError):
    pass


class GmailConnectionError(GmailServiceError):
    pass


class GmailProvider(Protocol):
    def send(self, *, recipient: str, subject: str, body: str) -> str: ...


class GoogleGmailProvider:
    def __init__(self, credentials: Credentials) -> None:
        self.credentials = credentials

    def send(self, *, recipient: str, subject: str, body: str) -> str:
        from base64 import urlsafe_b64encode
        from email.message import EmailMessage

        message = EmailMessage()
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        raw = urlsafe_b64encode(message.as_bytes()).decode()
        service = build("gmail", "v1", credentials=self.credentials, cache_discovery=False)
        response = service.users().messages().send(
            userId="me",
            body={"raw": raw},
        ).execute()
        message_id = response.get("id")
        if not message_id:
            raise GmailServiceError("Gmail did not return a message ID.")
        return message_id


def get_integration(db: Session) -> GmailIntegration | None:
    return db.scalar(select(GmailIntegration).order_by(GmailIntegration.id).limit(1))


def create_authorization_url(db: Session) -> tuple[str, str]:
    settings = get_settings()
    if not settings.gmail_client_id or not settings.gmail_client_secret:
        raise GmailConnectionError(
            "Gmail OAuth credentials are not configured."
        )
    try:
        encrypt_secret("configuration-check")
    except CredentialEncryptionError as exc:
        raise GmailConnectionError(str(exc)) from exc
    state = secrets.token_urlsafe(32)
    query = urlencode(
        {
            "client_id": settings.gmail_client_id,
            "redirect_uri": settings.gmail_redirect_uri,
            "response_type": "code",
            "scope": " ".join(GMAIL_SCOPES),
            "access_type": "offline",
            "include_granted_scopes": "true",
            "prompt": "consent",
            "state": state,
        }
    )
    authorization_url = f"https://accounts.google.com/o/oauth2/v2/auth?{query}"
    integration = get_integration(db)
    if integration is None:
        integration = GmailIntegration(
            encrypted_access_token=b"",
            scopes=" ".join(GMAIL_SCOPES),
            oauth_state_hash=hashlib.sha256(state.encode()).hexdigest(),
        )
        db.add(integration)
    else:
        integration.oauth_state_hash = hashlib.sha256(state.encode()).hexdigest()
    db.commit()
    return authorization_url, state


def exchange_authorization_code(
    db: Session,
    *,
    code: str,
    state: str,
) -> GmailIntegration:
    settings = get_settings()
    integration = get_integration(db)
    state_hash = hashlib.sha256(state.encode()).hexdigest()
    if (
        integration is None
        or integration.oauth_state_hash is None
        or not secrets.compare_digest(integration.oauth_state_hash, state_hash)
    ):
        raise GmailConnectionError("Invalid or expired OAuth state.")
    state_updated_at = integration.updated_at
    if state_updated_at.tzinfo is not None:
        state_updated_at = state_updated_at.replace(tzinfo=None)
    if state_updated_at < datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=10):
        integration.oauth_state_hash = None
        db.commit()
        raise GmailConnectionError("Invalid or expired OAuth state.")
    if not settings.gmail_client_id or not settings.gmail_client_secret:
        raise GmailConnectionError("Gmail OAuth credentials are not configured.")
    try:
        response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.gmail_client_id,
                "client_secret": settings.gmail_client_secret,
                "redirect_uri": settings.gmail_redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=10,
        )
        response.raise_for_status()
        token_data = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise GmailConnectionError("Google rejected the OAuth authorization.") from exc
    refresh_token = token_data.get("refresh_token")
    if not refresh_token:
        raise GmailConnectionError(
            "Google did not return a refresh token. Reconnect and approve access again."
        )
    credentials = Credentials(
        token=token_data["access_token"],
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.gmail_client_id,
        client_secret=settings.gmail_client_secret,
        scopes=GMAIL_SCOPES,
        expiry=_google_auth_expiry(
            datetime.now(timezone.utc)
            + timedelta(seconds=int(token_data.get("expires_in", 3600)))
        ),
    )
    integration.account_email = _account_email(credentials)
    integration.encrypted_access_token = encrypt_secret(credentials.token)
    integration.encrypted_refresh_token = encrypt_secret(credentials.refresh_token)
    integration.access_token_expiry = _database_expiry(credentials.expiry)
    integration.scopes = " ".join(credentials.scopes or GMAIL_SCOPES)
    integration.oauth_state_hash = None
    db.commit()
    db.refresh(integration)
    return integration


def _account_email(credentials: Credentials) -> str | None:
    try:
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        return service.users().getProfile(userId="me").execute().get("emailAddress")
    except (HttpError, OSError):
        return None


def get_credentials(db: Session) -> Credentials:
    integration = get_integration(db)
    if integration is None or not integration.encrypted_access_token:
        raise GmailConnectionError("Gmail is not connected.")
    try:
        credentials = Credentials(
            token=decrypt_secret(integration.encrypted_access_token),
            refresh_token=decrypt_secret(integration.encrypted_refresh_token)
            if integration.encrypted_refresh_token
            else None,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=get_settings().gmail_client_id,
            client_secret=get_settings().gmail_client_secret,
            scopes=integration.scopes.split(),
            expiry=_google_auth_expiry(integration.access_token_expiry),
        )
    except (CredentialEncryptionError, TypeError, ValueError) as exc:
        raise GmailConnectionError("Stored Gmail credentials are invalid.") from exc

    if credentials.expired or credentials.token is None:
        if not credentials.refresh_token:
            raise GmailConnectionError("Gmail authorization must be renewed.")
        try:
            credentials.refresh(Request())
        except RefreshError as exc:
            raise GmailConnectionError(
                "Gmail authorization was revoked. Reconnect your account."
            ) from exc
        integration.encrypted_access_token = encrypt_secret(credentials.token)
        integration.access_token_expiry = _database_expiry(credentials.expiry)
        db.commit()
    return credentials


def disconnect_gmail(db: Session) -> None:
    integration = get_integration(db)
    if integration is not None:
        db.delete(integration)
        db.commit()


def gmail_status(db: Session) -> dict[str, object]:
    integration = get_integration(db)
    if integration is None or not integration.encrypted_access_token:
        return {
            "connected": False,
            "account_email": None,
            "scopes": [],
            "access_token_expiry": None,
        }
    return {
        "connected": True,
        "account_email": integration.account_email,
        "scopes": integration.scopes.split(),
        "access_token_expiry": integration.access_token_expiry,
    }
