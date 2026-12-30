from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(32), primary_key=True, comment="用户 ID")
    username: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True, comment="登录名")
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False, comment="密码哈希")
    role: Mapped[str] = mapped_column(String(16), default="user", comment="admin / user")
