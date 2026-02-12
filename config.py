import os
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


class Settings(BaseModel):
    # LLM provider
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")

    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Anthropic
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

    # Agent settings
    script_variations: int = int(os.getenv("SCRIPT_VARIATIONS", "3"))
    max_edit_passes: int = int(os.getenv("MAX_EDIT_PASSES", "2"))
    topics: list[str] = [
        t.strip()
        for t in os.getenv("TOPICS", "").split(",")
        if t.strip()
    ]
    category: str = os.getenv("CATEGORY", "all")

    @property
    def model(self) -> str:
        if self.llm_provider == "anthropic":
            return self.anthropic_model
        return self.openai_model


settings = Settings()
