from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..core.config import get_settings
from ..core.database import get_db
from ..schemas.gmail import GmailAuthorizationResponse, GmailConnectionStatus
from ..services.gmail import (
    GmailConnectionError,
    create_authorization_url,
    disconnect_gmail,
    exchange_authorization_code,
    gmail_status,
)

router = APIRouter(prefix="/gmail", tags=["gmail"])


@router.get("/status", response_model=GmailConnectionStatus)
def gmail_connection_status(db: Session = Depends(get_db)) -> GmailConnectionStatus:
    return GmailConnectionStatus.model_validate(gmail_status(db))


@router.post("/oauth/start", response_model=GmailAuthorizationResponse)
def gmail_oauth_start(db: Session = Depends(get_db)) -> GmailAuthorizationResponse:
    try:
        authorization_url, _ = create_authorization_url(db)
        return GmailAuthorizationResponse(authorization_url=authorization_url)
    except GmailConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/oauth/callback")
def gmail_oauth_callback(
    code: str = Query(min_length=1),
    state: str = Query(min_length=32),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    try:
        exchange_authorization_code(db, code=code, state=state)
        return RedirectResponse(
            f"{settings.gmail_frontend_url}?gmail=connected",
            status_code=status.HTTP_302_FOUND,
        )
    except GmailConnectionError:
        return RedirectResponse(
            f"{settings.gmail_frontend_url}?gmail=error",
            status_code=status.HTTP_302_FOUND,
        )


@router.delete("")
def disconnect_gmail_account(db: Session = Depends(get_db)) -> dict[str, bool]:
    disconnect_gmail(db)
    return {"connected": False}
