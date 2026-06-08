from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.user import AuthProvider, UserRole


class AuthenticatedUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: UserRole
    auth_provider: AuthProvider
    faculty: str | None
    created_at: datetime


class AuthConfigRead(BaseModel):
    google_configured: bool
    google_redirect_uri: str
    google_hosted_domain: str
