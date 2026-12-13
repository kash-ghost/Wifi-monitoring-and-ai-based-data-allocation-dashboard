from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    APP_NAME: str = "WiFi Monitor API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    DATABASE_URL: str = "sqlite:///./data/wifi_monitor.db"
    USE_SIMULATOR: bool = True
    CAPTURE_INTERFACE: str = "Wi-Fi"
    WINDOW_SECONDS: int = 5
    SIM_MIN_USERS: int = 3
    SIM_MAX_USERS: int = 10
    SIM_MIN_BYTES: int = 1_000
    SIM_MAX_BYTES: int = 500_000
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
settings = Settings()
