from __future__ import annotations

import secrets
from urllib.parse import urlencode

import httpx
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.core.config import settings

GOOGLE_AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"


def build_google_authorization_url(state: str) -> str:
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "access_type": "online",
            "include_granted_scopes": "true",
            "prompt": "select_account",
            "hd": settings.google_hosted_domain,
        }
    )
    return f"{GOOGLE_AUTHORIZATION_ENDPOINT}?{query}"


def generate_oauth_state() -> str:
    return secrets.token_urlsafe(32)


async def exchange_code_for_tokens(code: str) -> dict:
    payload = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(GOOGLE_TOKEN_ENDPOINT, data=payload)
        response.raise_for_status()
        return response.json()


def verify_google_id_token(token_value: str) -> dict:
    request = google_requests.Request()
    claims = id_token.verify_oauth2_token(
        token_value,
        request,
        settings.google_client_id,
    )

    hosted_domain = claims.get("hd")
    email = claims.get("email", "")
    email_verified = claims.get("email_verified", False)

    if not email_verified:
        raise ValueError("Google account email is not verified.")
    if hosted_domain != settings.google_hosted_domain:
        raise ValueError("Hosted domain is not allowed.")
    if not email.endswith(f"@{settings.google_hosted_domain}"):
        raise ValueError("Email domain is not allowed.")

    return claims
