from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Agentic RAG 知识库平台"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    api_prefix: str = "/api/v1"

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = "root"
    mysql_db: str = "ai_rag"
    mysql_charset: str = "utf8mb4"

    pg_host: str = "127.0.0.1"
    pg_port: int = 5432
    pg_user: str = "rag"
    pg_password: str = "rag"
    pg_db: str = "rag_vector"

    upload_dir: str = "../../storage/uploads"
    max_upload_size_mb: int = 50
    allowed_extensions: str = "pdf,docx,doc,pptx,xlsx,md,html,txt,jpg,jpeg,png"

    embedding_provider: str = "dashscope"
    embedding_model: str = "text-embedding-v4"
    embedding_dim: int = 1024
    dashscope_api_key: str = ""
    judge_model: str = "qwen-plus"

    jwt_secret: str = "airag-dev-secret-change-in-prod"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720

    retrieval_service_url: str = "http://127.0.0.1:8001"
    chunk_parent_tokens: int = 800
    chunk_child_tokens: int = 300
    chunk_overlap_tokens: int = 60
    ocr_enabled: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def mysql_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset={self.mysql_charset}"
        )

    @property
    def pg_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.pg_user}:{self.pg_password}"
            f"@{self.pg_host}:{self.pg_port}/{self.pg_db}"
        )

    @property
    def allowed_ext_list(self) -> list[str]:
        return [x.strip() for x in self.allowed_extensions.split(",") if x.strip()]


settings = Settings()
