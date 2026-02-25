from enum import Enum
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=MenuText.FEEDBACK)],
        ],
        resize_keyboard=True
    )

class MenuText(str, Enum):
    MENU = "Открыть меню"
    FEEDBACK = "Ваше мнение о боте"
