from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database.db import (
    get_movie, increment_views, add_stat, search_movies,
    get_top_movies, get_user, get_user_subscription, get_channels,
    create_subscription
)
from keyboards.inline import (
    main_menu_kb, back_kb, subscription_plans_kb, movie_kb, channel_sub_kb
)
from keyboards.reply import cancel_kb, remove_kb
from utils.helpers import check_channel_subscription
from config import ADMIN_IDS

router = Router()


class SearchState(StatesGroup):
    waiting_query = State()


class SubState(StatesGroup):
    waiting_receipt = State()


# === Kino kodi bilan qidirish ===
@router.message(F.text.regexp(r"^\d+$"))
async def movie_by_code(message: Message, bot: Bot):
    is_subscribed = await check_channel_subscription(bot, message.from_user.id)
    if not is_subscribed:
        channels = await get_channels()
        await message.answer(
            "⚠️ <b>Avval kanallarga obuna bo'ling:</b>",
            reply_markup=channel_sub_kb(channels),
            parse_mode="HTML"
        )
        return

    code = message.text.strip()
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
        await message.answer(
            "❌ <b>Bunday kodli kino topilmadi!</b>\n\n"
            "📌 Kodni tekshirib qayta yuboring.",
            parse_mode="HTML"
        )


# === Kino qidirish ===
@router.callback_query(F.data == "search_movie")
async def search_movie_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🔍 <b>Kino qidirish</b>\n\n"
        "Kino nomini yoki kodini yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(SearchState.waiting_query)


@router.message(SearchState.waiting_query)
async def search_movie_result(message: Message, state: FSMContext):
    await state.clear()
    query = message.text.strip()
    results = await search_movies(query)

    if not results:
        await message.answer(
            "❌ Hech narsa topilmadi!\n\n"
            "📌 Boshqa kalit so'z bilan urinib ko'ring.",
            reply_markup=main_menu_kb()
        )
        return

    text = f"🔍 <b>Qidiruv natijalari: \"{query}\"</b>\n\n"
    for i, movie in enumerate(results[:15], 1):
        text += f"{i}. 🎬 <b>{movie['title']}</b> — Kod: <code>{movie['code']}</code> (👁 {movie['views']})\n"

    if len(results) > 15:
        text += f"\n... va yana {len(results) - 15} ta natija"

    text += "\n\n📌 Kino ko'rish uchun kodini yuboring."
    await message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")


# === Top kinolar ===
@router.callback_query(F.data == "top_movies")
async def top_movies(callback: CallbackQuery):
    movies = await get_top_movies(10)
    if not movies:
        await callback.message.edit_text(
            "📭 Hozircha kinolar yo'q.",
            reply_markup=back_kb(),
            parse_mode="HTML"
        )
        return

    text = "🔥 <b>Top 10 eng ko'p ko'rilgan kinolar:</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]
    for i, movie in enumerate(movies, 1):
        medal = medals[i - 1] if i <= 3 else f"{i}."
        text += f"{medal} <b>{movie['title']}</b> — <code>{movie['code']}</code> (👁 {movie['views']})\n"

    text += "\n📌 Ko'rish uchun kodini yuboring."
    await callback.message.edit_text(text, reply_markup=back_kb(), parse_mode="HTML")


# === Profil ===
@router.callback_query(F.data == "profile")
async def user_profile(callback: CallbackQuery):
    user = await get_user(callback.from_user.id)
    sub = await get_user_subscription(callback.from_user.id)

    sub_status = "❌ Obuna yo'q"
    if sub:
        sub_status = f"✅ Aktiv ({sub['plan']})\n📅 Tugash: {sub['expires_at'][:10]}"

    text = (
        f"👤 <b>Sizning profilingiz</b>\n\n"
        f"🆔 ID: <code>{callback.from_user.id}</code>\n"
        f"👤 Ism: {callback.from_user.full_name}\n"
        f"📅 Ro'yxatdan o'tgan: {user['joined_at'][:10] if user else 'Noma`lum'}\n\n"
        f"💎 Obuna: {sub_status}"
    )
    await callback.message.edit_text(text, reply_markup=back_kb(), parse_mode="HTML")


# === Kanallar ro'yxati ===
@router.callback_query(F.data == "channels")
async def show_channels(callback: CallbackQuery):
    channels = await get_channels()
    if not channels:
        await callback.message.edit_text(
            "📢 Hozircha majburiy kanallar yo'q.",
            reply_markup=back_kb(),
            parse_mode="HTML"
        )
        return

    text = "📢 <b>Bizning kanallar:</b>\n\n"
    for ch in channels:
        text += f"• {ch['title'] or 'Kanal'}\n"

    await callback.message.edit_text(
        text,
        reply_markup=channel_sub_kb(channels),
        parse_mode="HTML"
    )


# === Obuna bo'limi ===
@router.callback_query(F.data == "subscription")
async def subscription_menu(callback: CallbackQuery):
    sub = await get_user_subscription(callback.from_user.id)
    if sub:
        text = (
            f"💎 <b>Sizning obunangiz</b>\n\n"
            f"📦 Tarif: {sub['plan']}\n"
            f"✅ Holat: Aktiv\n"
            f"📅 Tugash sanasi: {sub['expires_at'][:10]}\n\n"
            f"Yangi tarif sotib olishni xohlaysizmi?"
        )
    else:
        text = (
            "💎 <b>Premium Obuna</b>\n\n"
            "Obuna afzalliklari:\n"
            "• 🎬 Barcha kinolarga kirish\n"
            "• 🚀 Yuqori sifatli video\n"
            "• 📥 Cheksiz yuklab olish\n"
            "• 🎁 Maxsus kontentlar\n\n"
            "📌 O'zingizga mos tarifni tanlang:"
        )
    await callback.message.edit_text(text, reply_markup=subscription_plans_kb(), parse_mode="HTML")


@router.callback_query(F.data.startswith("sub_"))
async def subscription_selected(callback: CallbackQuery, state: FSMContext):
    plans = {
        "sub_1month": ("1 oylik", "10,000 so'm"),
        "sub_3month": ("3 oylik", "25,000 so'm"),
        "sub_6month": ("6 oylik", "45,000 so'm"),
        "sub_1year": ("1 yillik", "80,000 so'm"),
    }
    plan_key = callback.data
    plan_name, price = plans.get(plan_key, ("Noma'lum", "0"))

    await state.update_data(plan=plan_name)

    text = (
        f"💳 <b>To'lov</b>\n\n"
        f"📦 Tarif: {plan_name}\n"
        f"💰 Narx: {price}\n\n"
        f"💳 To'lov usullari:\n"
        f"• 💳 Karta: <code>8600 1234 5678 9012</code>\n"
        f"• 📱 Click/Payme orqali\n\n"
        f"✅ To'lovni amalga oshirgach, chekni (screenshot)\n"
        f"shu yerga yuboring:"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await state.set_state(SubState.waiting_receipt)


@router.message(SubState.waiting_receipt, F.photo)
async def receipt_received(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    plan = data.get("plan", "Noma'lum")
    photo_id = message.photo[-1].file_id

    await create_subscription(message.from_user.id, plan, photo_id)
    await state.clear()

    await message.answer(
        "✅ <b>So'rovingiz qabul qilindi!</b>\n\n"
        "⏳ Admin tekshirgach, obunangiz faollashadi.\n"
        "Bu odatda 1-24 soat ichida amalga oshadi.",
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )

    # Adminlarga xabar yuborish
    for admin_id in ADMIN_IDS:
        try:
            from keyboards.inline import approve_sub_kb
            from database.db import get_pending_subscriptions
            subs = await get_pending_subscriptions()
            if subs:
                last_sub = subs[0]
                await bot.send_photo(
                    admin_id,
                    photo_id,
                    caption=(
                        f"🆕 <b>Yangi obuna so'rovi!</b>\n\n"
                        f"👤 {message.from_user.full_name}\n"
                        f"🆔 <code>{message.from_user.id}</code>\n"
                        f"📦 Tarif: {plan}\n\n"
                        f"Tasdiqlaysizmi?"
                    ),
                    reply_markup=approve_sub_kb(last_sub['id']),
                    parse_mode="HTML"
                )
        except Exception:
            pass


@router.message(SubState.waiting_receipt)
async def receipt_invalid(message: Message):
    await message.answer(
        "⚠️ Iltimos, to'lov chekining <b>rasmini</b> yuboring!",
        parse_mode="HTML"
    )
