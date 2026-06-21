from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "PlanWriter 方案编制专家"
    SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/app.db"
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    SKILLS_DIR: Path = BASE_DIR / "skills"
    TEMPLATES_DIR: Path = BASE_DIR / "templates"
    MCP_CONFIGS_DIR: Path = BASE_DIR / "mcp-configs"
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOADS_DIR: Path = DATA_DIR / "uploads"
    OUTPUTS_DIR: Path = DATA_DIR / "outputs"
    MAX_TOOL_CALL_ROUNDS: int = 10
    MAX_CHAT_HISTORY_ROUNDS: int = 10
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    BAILIAN_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}

settings = Settings()
