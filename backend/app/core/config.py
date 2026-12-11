from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Passagem de Serviço"
    database_url: str = "sqlite:///./dev_passagem.db"

    jwt_secret: str = "dev-insecure-secret-change-in-production-at-least-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    cookie_access_name: str = "ps_access_token"
    cookie_refresh_name: str = "ps_refresh_token"

    cors_origins: str = "http://localhost:3000"
    tz_exibicao: str = "America/Manaus"
    enable_docs: bool = True

    # Rate limiting & brute-force protection
    login_rate_limit_max: int = 15
    login_rate_limit_window_seconds: int = 60
    max_login_attempts: int = 5
    lockout_minutes: int = 15

    # Seed inicial (idempotente) — senha vazia gera senha aleatória segura no primeiro boot
    seed_supervisor_login: str = "admin"
    seed_supervisor_nome: str = "Administrador"
    seed_supervisor_senha: str = ""
    seed_posto_nome: str = "Automação - Geral"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
