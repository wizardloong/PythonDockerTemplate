from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class UserDTO:
    id: int
    telegram_id: int
    created_at: datetime | None
