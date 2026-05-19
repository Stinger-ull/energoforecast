"""Start and help command handlers."""

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message

from config import ADMIN_ID
from database import get_or_create_user
from keyboards.keyboards import main_menu_keyboard

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    user = message.from_user
    if not user:
        return
    await get_or_create_user(
        telegram_id=user.id,
        username=user.username,
        full_name=user.full_name,
        is_admin=(user.id == ADMIN_ID),
    )
    await message.answer(
        f"👋 Welcome, {user.first_name}!\n\n"
        "I'm your business assistant bot. Here's what I can do:\n\n"
        "📋 **Catalog** — Browse our products & services\n"
        "📅 **Book** — Schedule an appointment\n"
        "📖 **My Bookings** — View your bookings\n\n"
        "Use the menu below to get started!",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown",
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Help")
async def cmd_help(message: Message) -> None:
    await message.answer(
        "**How to use this bot:**\n\n"
        "📋 **Catalog** — Browse available products by category\n"
        "📅 **Book** — Choose a service and pick a date & time\n"
        "📖 **My Bookings** — See your upcoming appointments\n\n"
        "Need help? Contact the business directly!\n"
        "Bot made by @NurDev",
        parse_mode="Markdown",
    )
