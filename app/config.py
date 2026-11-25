from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    OLLAMA_URL: str
    OLLAMA_MODEL: str = "llama3.2:latest"
    MONGO_HOST: str
    MONGO_PORT: int = 27017
    MONGO_USER: str
    MONGO_PASS: str
    MONGO_DB: str = "sg_game"
    JWT_SECRET: str
    JWT_MINUTES: int = 120
    START_DELAY: int = 6
    DEBATE_SECONDS: int = 300
    VOTE_SECONDS: int = 20
    TRUSTED_PROXIES: str = ""
settings = Settings()
