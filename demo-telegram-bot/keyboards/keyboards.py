"""Keyboard builders for the bot."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
)


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Catalog"), KeyboardButton(text="📅 Book")],
            [KeyboardButton(text="📖 My Bookings"), KeyboardButton(text="ℹ️ Help")],
        ],
        resize_keyboard=True,
    )


def admin_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Add Product"), KeyboardButton(text="➕ Add Category")],
            [KeyboardButton(text="📊 Stats"), KeyboardButton(text="📋 All Bookings")],
            [KeyboardButton(text="📢 Broadcast"), KeyboardButton(text="🔙 Back to Menu")],
        ],
        resize_keyboard=True,
    )


def categories_keyboard(categories: list) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=cat.name, callback_data=f"cat_{cat.id}")]
        for cat in categories
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def products_keyboard(products: list) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(
            text=f"{p.name} — ${p.price:.2f}",
            callback_data=f"prod_{p.id}",
        )]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Back", callback_data="back_to_cats")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def booking_times_keyboard() -> InlineKeyboardMarkup:
    times = ["09:00", "10:00", "11:00", "12:00", "14:00", "15:00", "16:00", "17:00"]
    buttons = []
    row: list[InlineKeyboardButton] = []
    for t in times:
        row.append(InlineKeyboardButton(text=t, callback_data=f"time_{t}"))
        if len(row) == 4:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Confirm", callback_data="confirm_booking"),
                InlineKeyboardButton(text="❌ Cancel", callback_data="cancel_booking"),
            ]
        ]
    )
