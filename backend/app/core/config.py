from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://admin:admin@localhost:5432/korni"
    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_expire_seconds: int = 3600
    app_env: str = "development"
    bootstrap_admin_email: str = "admin@example.com"
    bootstrap_admin_password: str = "admin12345"
    bootstrap_admin_full_name: str = "Администратор"
    bootstrap_admin_org_name: str = "АНО Корни"


settings = Settings()