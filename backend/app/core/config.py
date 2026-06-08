from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TWAAOS-SIC API"
    app_env: str = "development"
    database_url: str = "sqlite:///./data/sqlite/twaaos.db"
    frontend_url: str = "http://localhost:5173"
    frontend_origins: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:5174,"
        "http://127.0.0.1:5174"
    )
    session_secret_key: str = "change-me-in-production"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"
    google_hosted_domain: str = "student.usv.ro"
    seed_admin_email: str = "admin@twaaos-sic.ro"
    seed_admin_password: str = "Admin123!"
    seed_admin_full_name: str = "Platform Administrator"
    seed_organizer_email: str = "organizer@twaaos-sic.ro"
    seed_organizer_password: str = "Organizer123!"
    seed_organizer_full_name: str = "Default Organizer"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
