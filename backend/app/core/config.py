from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DB_SERVER: str
    DB_DATABASE: str
    DB_DRIVER: str
    DB_TRUSTED_CONNECTION: str = "yes"
    DB_TRUST_SERVER_CERTIFICATE: str = "yes"
    
    MYSQL_SERVER: str = "localhost"
    MYSQL_DATABASE: str = "EtexHistory"
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "root"

    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_VERIFY_TOKEN: str = ""
    META_APP_ID: str = ""
    META_APP_SECRET: str = ""

    # --- WhatsApp inbound sales-automation settings (Phase 9 etc.) ---
    # Single source of truth for the "last 3 months" offer window (rolling days).
    OFFER_LOOKBACK_DAYS: int = 90
    # Default country code used when normalising 10-digit local numbers.
    DEFAULT_COUNTRY_CODE: str = "91"
    # Cap on offers/categories sent in one WhatsApp interactive list (Meta limit is 10).
    MAX_OFFERS_PER_MESSAGE: int = 10
    MAX_CATEGORIES_PER_MESSAGE: int = 10
    # Company display name used in the automated welcome message.
    COMPANY_DISPLAY_NAME: str = "Sharanya Texmach"
    # Master switch so the automated flow can be disabled without code changes.
    WA_AUTOMATION_ENABLED: bool = True
    # Consecutive invalid replies at a step before escalating to a human.
    WA_MAX_RETRIES: int = 3

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
