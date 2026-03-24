import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    HEADLESS_BROWSER: bool = os.getenv("HEADLESS_BROWSER", "True").lower() != "false"
    REQUEST_DELAY: float   = float(os.getenv("REQUEST_DELAY", "1.0"))
    BROWSER_TIMEOUT: int   = int(os.getenv("BROWSER_TIMEOUT", "30"))
    DATA_DIR: str          = os.getenv("DATA_DIR", "data")
    LOG_DIR: str           = os.getenv("LOG_DIR", "logs")
