from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from database.db import add_user, get_movie, increment_views, add_stat
from keyboards.inline import main_menu_kb, admin_menu_kb, channel_sub_kb
from utils.helpers import is_admin, check_channel_subscription
from database.db import get_channels

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot):
    await add_user(message.from_user.id, message.from_user.full_name, message.from_user.username)

    # Deep link - kino kodi bilan kelgan
    args = message.text.split()
    if len(args) > 1:
        code = args[1]

        # Kanal obunasini tekshirish
        is_subscribed = await check_channel_subscription(bot, message.from_user.id)
        if not is_subscribed:
            channels = await get_channels()
            await message.answer(
                "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:</b>",
                reply_markup=channel_sub_kb(channels),
                parse_mode="HTML"
            )
            return

        movie = await get_movie(code)
        if movie:
            await increment_views(code)
            await add_stat(message.from_user.id, code)

            caption = f"🎬 <b>{movie['title']}</b>\n\n"
            if movie['caption']:
                caption += f"{movie['caption']}\n\n"
            caption += f"📌 Kod: <code>{movie['code']}</code>\n"
            caption += f"👁 Ko'rishlar: {movie['views'] + 1}"

            if movie['file_type'] == 'video':
                await message.answer_video(movie['file_id'], caption=caption, parse_mode="HTML")
            elif movie['file_type'] == 'document':
                await message.answer_document(movie['file_id'], caption=caption, parse_mode="HTML")
            elif movie['file_type'] == 'photo':
                await message.answer_photo(movie['file_id'], caption=caption, parse_mode="HTML")
        else:
            await message.answer("❌ Bunday kodli kino topilmadi!")
        return

    # Kanal obunasini tekshirish
    is_subscribed = await check_channel_subscription(bot, message.from_user.id)
    if not is_subscribed:
        channels = await get_channels()
        await message.answer(
            "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:</b>",
            reply_markup=channel_sub_kb(channels),
            parse_mode="HTML"
        )
        return

    welcome = (
        f"🎬 <b>Kodli Kino Botiga Xush Kelibsiz!</b>\n\n"
        f"Salom, <b>{message.from_user.full_name}</b>! 👋\n\n"
        f"🎥 Bu bot orqali eng so'nggi kinolarni\n"
        f"kodlar yordamida topishingiz mumkin.\n\n"
        f"📌 Kino kodini yuboring yoki quyidagi\n"
        f"tugmalardan foydalaning:"
    )
    await message.answer(welcome, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(Command("admin"))
async def cmd_admin(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Sizda admin huquqi yo'q!")
        return

    await message.answer(
        "🛠 <b>Admin Panel</b>\n\n"
        "Quyidagi tugmalardan foydalaning:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery):
    await callback.message.edit_text(
        f"🎬 <b>Kodli Kino Bot</b>\n\n"
        f"📌 Kino kodini yuboring yoki quyidagi\n"
        f"tugmalardan foydalaning:",
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "check_sub")
async def check_subscription(callback: CallbackQuery, bot: Bot):
    is_subscribed = await check_channel_subscription(bot, callback.from_user.id)
    if is_subscribed:
        await callback.message.edit_text(
            f"✅ <b>Obuna tasdiqlandi!</b>\n\n"
            f"🎬 Kodli Kino Botiga Xush Kelibsiz!\n"
            f"📌 Kino kodini yuboring yoki tugmalardan foydalaning:",
            reply_markup=main_menu_kb(),
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Siz hali barcha kanallarga obuna bo'lmagansiz!", show_alert=True)


@router.callback_query(F.data == "noop")
async def noop_handler(callback: CallbackQuery):
    await callback.answer()
