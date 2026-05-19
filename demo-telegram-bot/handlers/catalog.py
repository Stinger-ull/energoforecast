"""Product catalog handlers."""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from database import get_categories, get_products_by_category
from keyboards.keyboards import categories_keyboard, products_keyboard

router = Router()


@router.message(F.text == "📋 Catalog")
async def show_catalog(message: Message) -> None:
    categories = await get_categories()
    if not categories:
        await message.answer("📭 No products available yet. Check back later!")
        return
    await message.answer(
        "📋 **Product Categories:**\n\nSelect a category to browse:",
        reply_markup=categories_keyboard(categories),
        parse_mode="Markdown",
    )


@router.callback_query(F.data.startswith("cat_"))
async def show_category_products(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split("_")[1])
    products = await get_products_by_category(category_id)
    if not products:
        await callback.answer("No products in this category yet.", show_alert=True)
        return
    text = "🛍️ **Products:**\n\n"
    for p in products:
        text += f"• **{p.name}** — ${p.price:.2f}\n"
        if p.description:
            text += f"  _{p.description}_\n"
    await callback.message.edit_text(
        text,
        reply_markup=products_keyboard(products),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_cats")
async def back_to_categories(callback: CallbackQuery) -> None:
    categories = await get_categories()
    await callback.message.edit_text(
        "📋 **Product Categories:**\n\nSelect a category to browse:",
        reply_markup=categories_keyboard(categories),
        parse_mode="Markdown",
    )
    await callback.answer()
