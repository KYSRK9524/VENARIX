from pathlib import Path
from  pydantic_settings import BaseSettings,SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    app_name:str ="Enterprise AI Resume Generator"
    app_version:str ="1.0.0" 
    environment:str ="development"
    debug:bool=True
    database_url:str =""

       # Gemini AI configuration
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"

    # JWT authentication configuration
    jwt_secret_key:str
    jwt_algorithm:str = 'HS256'
    access_token_expire_minutes:int = 45

    # Comma-separated list of allowed frontend origins (e.g. Netlify URL)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cors_origin_regex: str = ""

    def get_cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins, stripping whitespace and trailing slashes."""
        return [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", 
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
        )

# Create a settings object

settings = Settings()

