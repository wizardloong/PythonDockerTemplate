# app/interfaces/telegram/handlers.py

from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command

from app.config import settings
from app.storage.db import SessionFactory
from app.services.user_service import UserService
from app.services.job_service import JobQueueService
from app.repos.job_repository import JobRepository
from app.models.generation_job import GenerationStatus
from app.interfaces.telegram.keyboards.menu import MenuText, main_menu_keyboard

router = Router()
router.message.filter(F.chat.type == "private")


# =========================
# FSM States
# =========================
class DefaultStates(StatesGroup):
    writing_feedback = State()


def setup_handlers(dispatcher):
    dispatcher.include_router(router)


# =========================
# /start
# =========================
@router.message(Command("start"))
async def start_handler(message: Message):
    async with SessionFactory() as session:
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


# =========================
# Главное меню
# =========================
@router.message(F.text == MenuText.MENU)
async def show_menu(message: Message):
    await message.answer("Вот меню:", reply_markup=main_menu_keyboard())


# =========================
# Запуск job. Пример создания асинхронной задачи и постановки её в очередь
# =========================
@router.message(Command("runjob"))
async def run_job_handler(message: Message):
    async with SessionFactory() as session:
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


# =========================
# Feedback FSM
# =========================
@router.message(F.text == MenuText.FEEDBACK)
async def ask_feedback(message: Message, state: FSMContext):
    await state.set_state(DefaultStates.writing_feedback)
    await message.answer("Пожалуйста, напишите ваш отзыв.")


@router.message(DefaultStates.writing_feedback)
async def receive_feedback(message: Message, state: FSMContext):
    # Здесь позже можно внедрить FeedbackService
    await state.clear()
    await message.answer("Спасибо за ваше мнение ❤️")