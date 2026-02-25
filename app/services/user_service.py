from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repos.user_repository import UserRepository


class UserService:
    """Business logic related to users."""

    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)

    async def get_or_create_user(self, tg_user) -> User:
        return await self.repo.get_or_create(tg_user.id)