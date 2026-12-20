from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "dev-secret-change-me"

# Secrets that are only ever placeholders: the built-in default above and the
# value shipped in .env.example. Either one outside development means tokens
# are signed with a publicly known key, so anyone could forge an admin JWT.
PLACEHOLDER_JWT_SECRETS = frozenset({DEFAULT_JWT_SECRET, "change-me-to-a-random-secret"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_path: str = "./data/salary.db"
    jwt_secret: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    openrouter_api_key: str | None = None
    cors_origins: str = "http://localhost:5173"

    @model_validator(mode="after")
    def _require_real_jwt_secret_outside_development(self) -> "Settings":
        # Local dev and docker compose keep working with zero config; any
        # other environment must set a real secret or the app refuses to start.
        if self.environment.strip().lower() == "development":
            return self
        secret = self.jwt_secret.strip()
        if not secret or secret in PLACEHOLDER_JWT_SECRETS:
            raise ValueError(
                f"JWT_SECRET must be set to a real secret when ENVIRONMENT="
                f"{self.environment!r} (it is empty or a placeholder value). "
                "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
            )
        return self


settings = Settings()
