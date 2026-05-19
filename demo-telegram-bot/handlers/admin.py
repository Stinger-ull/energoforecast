"""Admin panel handlers."""

from aiogram import Bot, Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from config import ADMIN_ID
from database import (
    add_category,
    add_product,
    get_all_bookings,
    get_all_user_ids,
    get_categories,
    get_stats,
)
from keyboards.keyboards import admin_keyboard, main_menu_keyboard

router = Router()


def is_admin(message: Message) -> bool:
    return message.from_user is not None and message.from_user.id == ADMIN_ID


class AdminStates(StatesGroup):
    adding_category = State()
    adding_product_name = State()
    adding_product_desc = State()
    adding_product_price = State()
    adding_product_category = State()
    broadcasting = State()


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not is_admin(message):
        await message.answer("⛔ Admin access only.")
        return
    await message.answer(
        "🔐 **Admin Panel**\n\nChoose an action:",
        reply_markup=admin_keyboard(),
        parse_mode="Markdown",
    )


@router.message(F.text == "🔙 Back to Menu")
async def back_to_menu(message: Message) -> None:
    await message.answer("Main menu:", reply_markup=main_menu_keyboard())


# --- Add Category ---
@router.message(F.text == "➕ Add Category")
async def start_add_category(message: Message, state: FSMContext) -> None:
    if not is_admin(message):
        return
    await state.set_state(AdminStates.adding_category)
    await message.answer("Enter the category name:")


@router.message(AdminStates.adding_category)
async def finish_add_category(message: Message, state: FSMContext) -> None:
    cat = await add_category(name=message.text or "Unnamed")
    await state.clear()
    await message.answer(
        f"✅ Category **{cat.name}** created! (ID: {cat.id})",
        parse_mode="Markdown",
    )


# --- Add Product ---
@router.message(F.text == "➕ Add Product")
async def start_add_product(message: Message, state: FSMContext) -> None:
    if not is_admin(message):
        return
    await state.set_state(AdminStates.adding_product_name)
    await message.answer("Enter the product name:")


@router.message(AdminStates.adding_product_name)
async def product_name_entered(message: Message, state: FSMContext) -> None:
    await state.update_data(product_name=message.text)
    await state.set_state(AdminStates.adding_product_desc)
    await message.answer("Enter description:")


@router.message(AdminStates.adding_product_desc)
async def product_desc_entered(message: Message, state: FSMContext) -> None:
    await state.update_data(product_desc=message.text)
    await state.set_state(AdminStates.adding_product_price)
    await message.answer("Enter price (number only, e.g., 29.99):")


@router.message(AdminStates.adding_product_price)
async def product_price_entered(message: Message, state: FSMContext) -> None:
    try:
        price = float(message.text or "0")
    except ValueError:
        await message.answer("❌ Invalid price. Enter a number (e.g., 29.99):")
        return

    await state.update_data(product_price=price)
    categories = await get_categories()
    if not categories:
        await message.answer("❌ No categories. Create one first with ➕ Add Category.")
        await state.clear()
        return

    text = "Select category (enter ID number):\n\n"
    for c in categories:
        text += f"**{c.id}** — {c.name}\n"
    await state.set_state(AdminStates.adding_product_category)
    await message.answer(text, parse_mode="Markdown")


@router.message(AdminStates.adding_product_category)
async def product_category_entered(message: Message, state: FSMContext) -> None:
    try:
        cat_id = int(message.text or "0")
    except ValueError:
        await message.answer("❌ Enter a valid category ID number:")
        return

    data = await state.get_data()
    product = await add_product(
        name=data["product_name"],
        description=data["product_desc"],
        price=data["product_price"],
        category_id=cat_id,
    )
    await state.clear()
    await message.answer(
        f"✅ Product **{product.name}** added! (${product.price:.2f})",
        parse_mode="Markdown",
    )


# --- Stats ---
@router.message(F.text == "📊 Stats")
@router.message(Command("stats"))
async def show_stats(message: Message) -> None:
    if not is_admin(message):
        return
    stats = await get_stats()
    await message.answer(
        "📊 **Bot Statistics:**\n\n"
        f"👥 Users: {stats['users']}\n"
        f"🛍️ Products: {stats['products']}\n"
        f"📅 Bookings: {stats['bookings']}",
        parse_mode="Markdown",
    )


# --- All Bookings ---
@router.message(F.text == "📋 All Bookings")
@router.message(Command("bookings"))
async def show_all_bookings(message: Message) -> None:
    if not is_admin(message):
        return
    bookings = await get_all_bookings()
    if not bookings:
        await message.answer("No bookings yet.")
        return
    text = "📋 **Recent Bookings:**\n\n"
    for b in bookings:
        status_icon = {"pending": "⏳", "confirmed": "✅", "cancelled": "❌"}.get(b.status, "❓")
        text += f"{status_icon} #{b.id} — **{b.service_name}**\n"
        text += f"   📅 {b.booking_date} at {b.booking_time}\n\n"
    await message.answer(text, parse_mode="Markdown")


# --- Broadcast ---
@router.message(F.text == "📢 Broadcast")
@router.message(Command("broadcast"))
async def start_broadcast(message: Message, state: FSMContext) -> None:
    if not is_admin(message):
        return
    await state.set_state(AdminStates.broadcasting)
    await message.answer("📢 Enter the message to send to all users:")


@router.message(AdminStates.broadcasting)
async def send_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
    user_ids = await get_all_user_ids()
    sent, failed = 0, 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, message.text or "")
            sent += 1
        except Exception:
            failed += 1
    await state.clear()
    await message.answer(f"📢 Broadcast done! Sent: {sent}, Failed: {failed}")
