"""
config.py
---------
Configuración central de la aplicación usando Pydantic Settings.
Lee todas las variables críticas desde el archivo .env y construye
las cadenas de conexión a la base de datos de forma dinámica.
"""

from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Clase de configuración principal.
    Todas las variables se cargan automáticamente desde el archivo .env.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── JWT ──────────────────────────────────────────────────────────────────
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ── Admin dinámico ───────────────────────────────────────────────────────
    admin_username: str = "admin"
    admin_password_prefix: str = "logiports"

    # ── Tipo de servidor ─────────────────────────────────────────────────────
    tipo_servidor: str = "SQLITE"  # SQLITE | MSSQLSERVER

    # ── SQLite ───────────────────────────────────────────────────────────────
    sqlite_url: str = "sqlite+aiosqlite:///./logistica.db"

    # ── MSSQL Server (credenciales separadas) ────────────────────────────────
    mssql_host: str = "localhost"
    mssql_port: int = 1433
    mssql_database: str = "logistica_db"
    mssql_user: str = "sa"
    mssql_password: str = ""
    mssql_driver: str = "ODBC+Driver+17+for+SQL+Server"

    @property
    def database_url(self) -> str:
        """
        Retorna la URL de conexión activa según TIPO_SERVIDOR.
        - SQLITE      → usa SQLITE_URL directamente.
        - MSSQLSERVER → construye la URL desde las credenciales individuales.

        Notas MSSQL:
          - quote_plus() encodea caracteres especiales en la contraseña (ej: @).
          - TrustServerCertificate=yes evita errores SSL en servidores sin certificado.
          - Encrypt=no deshabilita el cifrado obligatorio (ODBC Driver 17/18).
        """
        if self.tipo_servidor.upper() == "MSSQLSERVER":
            driver = self.mssql_driver.replace("+", " ")
            password = quote_plus(self.mssql_password)  # maneja @ y otros caracteres especiales
            return (
                f"mssql+aioodbc://{self.mssql_user}:{password}"
                f"@{self.mssql_host}:{self.mssql_port}/{self.mssql_database}"
                f"?driver={driver}"
                f"&TrustServerCertificate=yes"
                f"&Encrypt=no"
            )
        return self.sqlite_url


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna una instancia cacheada de Settings.
    Usar esta función en lugar de instanciar Settings directamente
    garantiza que el archivo .env se lea una sola vez.
    """
    return Settings()
