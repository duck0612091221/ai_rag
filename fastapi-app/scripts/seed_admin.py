import asyncio

from app.core.security import hash_password
from app.db.session import async_session_factory
from app.models.user import User
from sqlalchemy import select


async def main():
    async with async_session_factory() as db:
        for username, password, role in [("admin", "admin123", "admin"), ("demo", "demo123", "user")]:
            exists = (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()
            if exists is None:
                db.add(User(user_id=f"usr_{username}", username=username,
                             password_hash=hash_password(password), role=role))
                print(f"created {username} ({role})")
            else:
                print(f"{username} already exists")
        await db.commit()


asyncio.run(main())
