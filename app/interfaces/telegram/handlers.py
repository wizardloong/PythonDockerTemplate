# app/interfaces/telegram/handlers.py

from aiogram import Dispatcher, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.ports import JobQueuePort
from app.application.services import GenerationJobApplicationService, UserApplicationService
from app.interfaces.telegram.keyboards.menu import MenuText, main_menu_keyboard
from app.repos.job_repository import SqlAlchemyJobRepository
from app.repos.user_repository import SqlAlchemyUserRepository
from app.storage.db import SessionFactory


class DefaultStates(StatesGroup):
    writing_feedback = State()


class TelegramHandlers:
    """
    Composition root на границе Telegram: фабрика сессий и порт очереди.
    Application-сервисы собираются внутри блока async with session.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        job_queue: JobQueuePort,
    ):
        self._session_factory = session_factory
        self._job_queue = job_queue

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
            users = SqlAlchemyUserRepository(session)
            svc = UserApplicationService(users)
            await svc.get_or_create_user(message.from_user.id)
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
            users = SqlAlchemyUserRepository(session)
            jobs = SqlAlchemyJobRepository(session)
            gen = GenerationJobApplicationService(users=users, jobs=jobs)
            dto = await gen.create_queued_job(
                telegram_user_id=message.from_user.id,
                input_text=(message.text or "").strip(),
                duration_sec=10,
                tokens_spent=2,
            )
            await session.commit()

        await self._job_queue.enqueue_generation(dto.id)

        await message.answer("Задача поставлена в очередь 🚀")

    async def ask_feedback(self, message: Message, state: FSMContext) -> None:
        await state.set_state(DefaultStates.writing_feedback)
        await message.answer("Пожалуйста, напишите ваш отзыв.")

    async def receive_feedback(self, message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer("Спасибо за ваше мнение ❤️")


def setup_handlers(dispatcher: Dispatcher, *, job_queue: JobQueuePort) -> None:
    router = Router()
    router.message.filter(F.chat.type == "private")
    TelegramHandlers(SessionFactory, job_queue=job_queue).register(router)
    dispatcher.include_router(router)
