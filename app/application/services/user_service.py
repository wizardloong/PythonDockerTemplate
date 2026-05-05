from app.application.dto import UserDTO
from app.application.ports import UserRepositoryPort


class UserApplicationService:
    """Сценарии вокруг пользователя; зависит только от порта репозитория."""

    def __init__(self, users: UserRepositoryPort):
        self._users = users

    async def get_or_create_user(self, telegram_id: int) -> UserDTO:
        return await self._users.get_or_create_by_telegram_id(telegram_id)
