from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.user import AuthProvider, User, UserRole
from app.schemas.auth import AuthConfigRead, AuthenticatedUserRead
from app.schemas.user import LocalLoginRequest
from app.services.google_oauth import (
    build_google_authorization_url,
    exchange_code_for_tokens,
    generate_oauth_state,
    verify_google_id_token,
)
from app.services.security import verify_password

router = APIRouter()


def _frontend_redirect(path: str, **params: str) -> str:
    query = urlencode(params)
    suffix = f"{path}?{query}" if query else path
    return f"{settings.frontend_url}{suffix}"


@router.get("/google/login")
async def google_login(request: Request) -> RedirectResponse:
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google OAuth is not configured on the server.",
        )

    state = generate_oauth_state()
    request.session["google_oauth_state"] = state
    authorization_url = build_google_authorization_url(state)
    return RedirectResponse(url=authorization_url, status_code=status.HTTP_302_FOUND)


@router.get("/config", response_model=AuthConfigRead)
def auth_config() -> AuthConfigRead:
    return AuthConfigRead(
        google_configured=bool(settings.google_client_id and settings.google_client_secret),
        google_redirect_uri=settings.google_redirect_uri,
        google_hosted_domain=settings.google_hosted_domain,
    )


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
) -> RedirectResponse:
    if error:
        return RedirectResponse(
            url=_frontend_redirect("/auth/callback", status="error", reason=error),
            status_code=status.HTTP_302_FOUND,
        )

    expected_state = request.session.get("google_oauth_state")
    if not code or not state or not expected_state or state != expected_state:
        return RedirectResponse(
            url=_frontend_redirect("/auth/callback", status="error", reason="invalid_state"),
            status_code=status.HTTP_302_FOUND,
        )

    try:
        tokens = await exchange_code_for_tokens(code)
        claims = verify_google_id_token(tokens["id_token"])
    except Exception:
        return RedirectResponse(
            url=_frontend_redirect("/auth/callback", status="error", reason="oauth_verification_failed"),
            status_code=status.HTTP_302_FOUND,
        )

    statement = select(User).where(
        or_(User.google_sub == claims["sub"], User.email == claims["email"])
    )
    user = db.scalar(statement)

    if user is None:
        user = User(
            full_name=claims.get("name") or claims["email"].split("@")[0],
            email=claims["email"],
            role=UserRole.STUDENT,
            auth_provider=AuthProvider.GOOGLE,
            google_sub=claims["sub"],
            faculty=None,
            is_active=True,
        )
        db.add(user)
    else:
        user.full_name = claims.get("name") or user.full_name
        user.email = claims["email"]
        user.auth_provider = AuthProvider.GOOGLE
        user.role = UserRole.STUDENT
        user.is_active = True

    db.commit()
    db.refresh(user)

    request.session.pop("google_oauth_state", None)
    request.session["user_id"] = user.id
    request.session["user_role"] = user.role.value

    return RedirectResponse(
        url=_frontend_redirect("/auth/callback", status="success"),
        status_code=status.HTTP_302_FOUND,
    )


@router.get("/me", response_model=AuthenticatedUserRead)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/login", response_model=AuthenticatedUserRead)
def local_login(
    payload: LocalLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    statement = select(User).where(User.email == payload.email)
    user = db.scalar(statement)

    if user is None or user.auth_provider != AuthProvider.LOCAL:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.role not in {UserRole.ORGANIZER, UserRole.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Local authentication is available only for organizers and administrators.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    request.session.clear()
    request.session["user_id"] = user.id
    request.session["user_role"] = user.role.value
    return user


@router.post("/logout")
def logout(request: Request) -> dict[str, str]:
    request.session.clear()
    return {"status": "logged_out"}
