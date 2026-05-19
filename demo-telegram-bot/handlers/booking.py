"""Appointment booking handlers."""

from datetime import datetime, timedelta

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from database import (
    create_booking,
    get_or_create_user,
    get_user_bookings,
)
from keyboards.keyboards import booking_times_keyboard, confirm_keyboard

router = Router()


class BookingStates(StatesGroup):
    choosing_service = State()
    choosing_date = State()
    choosing_time = State()
    confirming = State()


@router.message(F.text == "📅 Book")
async def start_booking(message: Message, state: FSMContext) -> None:
    await state.set_state(BookingStates.choosing_service)
    await message.answer(
        "📅 **Book an appointment**\n\n"
        "Please type the service you'd like to book:\n"
        "(e.g., Haircut, Consultation, Massage, etc.)",
        parse_mode="Markdown",
    )


@router.message(BookingStates.choosing_service)
async def service_chosen(message: Message, state: FSMContext) -> None:
    await state.update_data(service_name=message.text)

    dates: list[list[InlineKeyboardButton]] = []
    today = datetime.now()
    for i in range(1, 8):
        d = today + timedelta(days=i)
        date_str = d.strftime("%Y-%m-%d")
        label = d.strftime("%a %d %b")
        dates.append([InlineKeyboardButton(text=label, callback_data=f"date_{date_str}")])

    await state.set_state(BookingStates.choosing_date)
    await message.answer(
        f"Service: **{message.text}**\n\nChoose a date:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=dates),
        parse_mode="Markdown",
    )


@router.callback_query(BookingStates.choosing_date, F.data.startswith("date_"))
async def date_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    date_str = callback.data.split("_", 1)[1]
    await state.update_data(booking_date=date_str)
    await state.set_state(BookingStates.choosing_time)
    await callback.message.edit_text(
        f"📅 Date: **{date_str}**\n\nChoose a time:",
        reply_markup=booking_times_keyboard(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(BookingStates.choosing_time, F.data.startswith("time_"))
async def time_chosen(callback: CallbackQuery, state: FSMContext) -> None:
    time_str = callback.data.split("_", 1)[1]
    await state.update_data(booking_time=time_str)
    data = await state.get_data()

    await state.set_state(BookingStates.confirming)
    await callback.message.edit_text(
        "📋 **Please confirm your booking:**\n\n"
        f"🔹 Service: {data['service_name']}\n"
        f"🔹 Date: {data['booking_date']}\n"
        f"🔹 Time: {time_str}\n",
        reply_markup=confirm_keyboard(),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(BookingStates.confirming, F.data == "confirm_booking")
async def confirm_booking(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    tg_user = callback.from_user
    user = await get_or_create_user(
        telegram_id=tg_user.id,
        username=tg_user.username,
        full_name=tg_user.full_name,
    )
    await create_booking(
        user_id=user.id,
        service_name=data["service_name"],
        booking_date=data["booking_date"],
        booking_time=data["booking_time"],
    )
    await callback.message.edit_text(
        "✅ **Booking confirmed!**\n\n"
        f"🔹 Service: {data['service_name']}\n"
        f"🔹 Date: {data['booking_date']}\n"
        f"🔹 Time: {data['booking_time']}\n\n"
        "We'll send you a reminder before your appointment!",
        parse_mode="Markdown",
    )
    await state.clear()
    await callback.answer("Booking confirmed!")


@router.callback_query(BookingStates.confirming, F.data == "cancel_booking")
async def cancel_booking(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("❌ Booking cancelled.")
    await callback.answer()


@router.message(F.text == "📖 My Bookings")
async def show_my_bookings(message: Message) -> None:
    if not message.from_user:
        return
    bookings = await get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer("📭 You have no bookings yet. Tap **📅 Book** to make one!", parse_mode="Markdown")
        return

    text = "📖 **Your Bookings:**\n\n"
    for b in bookings[:10]:
        status_icon = {"pending": "⏳", "confirmed": "✅", "cancelled": "❌"}.get(b.status, "❓")
        text += f"{status_icon} **{b.service_name}**\n"
        text += f"   📅 {b.booking_date} at {b.booking_time}\n\n"
    await message.answer(text, parse_mode="Markdown")
