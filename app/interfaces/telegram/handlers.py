# app/interfaces/telegram/handlers.py

from aiogram import Dispatcher, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.generation_job import GenerationStatus
from app.repos.job_repository import JobRepository
from app.services.job_service import JobQueueService
from app.services.user_service import UserService
from app.interfaces.telegram.keyboards.menu import MenuText, main_menu_keyboard
from app.storage.db import SessionFactory


class DefaultStates(StatesGroup):
    writing_feedback = State()


class TelegramHandlers:
    """
    Stateless wiring: только фабрика сессий в __init__.
    Репозитории и сервисы создаются внутри хендеров для текущего unit of work.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ):
        self._session_factory = session_factory

    def register(self, router: Router) -> None:
        router.message.register(self.start_handler, Command("start"))
        router.message.register(self.show_menu, F.text == MenuText.MENU)
        router.message.register(self.run_job_handler, Command("runjob"))
        router.message.register(self.ask_feedback, F.text == MenuText.FEEDBACK)
        router.message.register(
            self.receive_feedback,
            DefaultStates.writing_feedback,
        )

    async def start_handler(self, message: Message) -> None:
        async with self._session_factory() as session:
            user_service = UserService(session)
            await user_service.get_or_create_user(message.from_user)
            await session.commit()

        keyboard = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text=MenuText.MENU)]],
            resize_keyboard=True,
        )

        await message.answer(
            "Здравствуйте! Это SaaS-шаблон Telegram-бота 🚀",
            reply_markup=keyboard,
        )

    async def show_menu(self, message: Message) -> None:
        await message.answer("Вот меню:", reply_markup=main_menu_keyboard())

    async def run_job_handler(self, message: Message) -> None:
        async with self._session_factory() as session:
            user_service = UserService(session)
            user = await user_service.get_or_create_user(message.from_user)

            job_repo = JobRepository(session)

            job = await job_repo.create(
                user_id=user.id,
                input_text=message.text,
                duration_sec=10,
                tokens_spent=2,
                status=GenerationStatus.QUEUED,
            )

            await session.commit()

        queue = await JobQueueService.create()
        await queue.enqueue_generation(job.id)

        await message.answer("Задача поставлена в очередь 🚀")

    async def ask_feedback(self, message: Message, state: FSMContext) -> None:
        await state.set_state(DefaultStates.writing_feedback)
        await message.answer("Пожалуйста, напишите ваш отзыв.")

    async def receive_feedback(self, message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer("Спасибо за ваше мнение ❤️")


def setup_handlers(dispatcher: Dispatcher) -> None:
    router = Router()
    router.message.filter(F.chat.type == "private")
    TelegramHandlers(SessionFactory).register(router)
    dispatcher.include_router(router)
