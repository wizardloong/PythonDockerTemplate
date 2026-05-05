from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto import UserDTO
from app.models.user import User
from app.repos.base import BaseRepository


def _user_to_dto(entity: User) -> UserDTO:
    return UserDTO(
        id=entity.id,
        telegram_id=entity.telegram_id,
        created_at=entity.created_at,
    )


class SqlAlchemyUserRepository(BaseRepository[User]):
    """Адаптер UserRepositoryPort."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, User)

    async def get_by_telegram(self, tg_id: int) -> Optional[User]:
        stmt = select(User).where(User.telegram_id == tg_id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create(self, telegram_id: int) -> User:
        user = User(telegram_id=telegram_id)
        await self.add(user)
        return user

    async def get_or_create_by_telegram_id(self, telegram_id: int) -> UserDTO:
        user = await self.get_by_telegram(telegram_id)
        if user is None:
            user = await self.create(telegram_id)
        await self.session.refresh(user)
        return _user_to_dto(user)
