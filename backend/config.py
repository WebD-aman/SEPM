"""Central application configuration."""
import os
from dotenv import load_dotenv

load_dotenv()


def _csv_env(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class Settings:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "").strip()
    PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "medai-rag").strip()
    PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws").strip()
    PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1").strip()
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip()
    EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "384"))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
    TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "5"))
    GROQ_MODEL = os.getenv("GROQ_MODEL", "groq/compound-mini").strip()
    MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "10")) * 1024 * 1024
    MAX_TEXT_CHARS = int(os.getenv("MAX_DOCUMENT_CHARS", "2000000"))
    CORS_ORIGINS = _csv_env("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

    def validate_core(self) -> None:
        if self.EMBEDDING_DIMENSION <= 0:
            raise ValueError("EMBEDDING_DIMENSION must be positive")
        if self.CHUNK_SIZE <= 0 or not 0 <= self.CHUNK_OVERLAP < self.CHUNK_SIZE:
            raise ValueError("Chunk settings are invalid: require 0 <= overlap < size")
        if self.TOP_K_RESULTS <= 0:
            raise ValueError("TOP_K_RESULTS must be positive")

    def require_groq(self) -> None:
        if not self.GROQ_API_KEY:
            raise RuntimeError("GROQ_API_KEY is not configured")

    def require_rag(self) -> None:
        missing = [name for name, value in (
            ("GROQ_API_KEY", self.GROQ_API_KEY),
            ("PINECONE_API_KEY", self.PINECONE_API_KEY),
        ) if not value]
        if missing:
            raise RuntimeError("Missing required configuration: " + ", ".join(missing))


settings = Settings()
settings.validate_core()
