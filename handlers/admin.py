from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from database.db import (
    add_movie, get_movie, delete_movie, get_all_movies, get_movies_count,
    get_users_count, get_all_users, get_pending_subscriptions,
    approve_subscription, reject_subscription, get_subscription_by_id,
    get_active_subs_count, get_today_views, ban_user, unban_user,
    add_channel, get_channels, remove_channel, get_top_movies
)
from keyboards.inline import (
    admin_menu_kb, back_kb, approve_sub_kb, pagination_kb
)
from keyboards.reply import cancel_kb, remove_kb
from utils.helpers import is_admin, format_number
from config import ADMIN_IDS, WEB_PORT

router = Router()


# === FSM States ===
class AddMovieState(StatesGroup):
    waiting_code = State()
    waiting_title = State()
    waiting_file = State()
    waiting_caption = State()


class DelMovieState(StatesGroup):
    waiting_code = State()


class BroadcastState(StatesGroup):
    waiting_message = State()


class BanState(StatesGroup):
    waiting_user_id = State()


class UnbanState(StatesGroup):
    waiting_user_id = State()


class ChannelState(StatesGroup):
    waiting_channel_id = State()
    waiting_channel_url = State()
    waiting_channel_title = State()


class RemoveChannelState(StatesGroup):
    waiting_channel_id = State()


# === Admin tekshiruvi middleware ===
def admin_check(func):
    async def wrapper(event, *args, **kwargs):
        user_id = event.from_user.id if hasattr(event, 'from_user') else None
        if user_id and not is_admin(user_id):
            if isinstance(event, CallbackQuery):
                await event.answer("⛔ Sizda ruxsat yo'q!", show_alert=True)
            else:
                await event.answer("⛔ Sizda admin huquqi yo'q!")
            return
        return await func(event, *args, **kwargs)
    return wrapper


# === Admin menu ===
@router.callback_query(F.data == "admin_menu")
async def admin_menu(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
        return
    await callback.message.edit_text(
        "🛠 <b>Admin Panel</b>",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )


# ==================== KINO QO'SHISH ====================
@router.callback_query(F.data == "admin_add_movie")
async def admin_add_movie(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    await callback.message.edit_text(
        "🎬 <b>Yangi kino qo'shish</b>\n\n"
        "📌 Kino kodini kiriting (faqat raqam):\n"
        "Masalan: <code>001</code>",
        parse_mode="HTML"
    )
    await state.set_state(AddMovieState.waiting_code)


@router.message(AddMovieState.waiting_code)
async def add_movie_code(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=remove_kb())

    code = message.text.strip()
    existing = await get_movie(code)
    if existing:
        return await message.answer("⚠️ Bu kod allaqachon mavjud! Boshqa kod kiriting:")

    await state.update_data(code=code)
    await message.answer(
        "📝 Kino nomini kiriting:",
        reply_markup=cancel_kb()
    )
    await state.set_state(AddMovieState.waiting_title)


@router.message(AddMovieState.waiting_title)
async def add_movie_title(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=remove_kb())

    await state.update_data(title=message.text.strip())
    await message.answer(
        "📤 Kino faylini yuboring (video, dokument yoki rasm):",
        reply_markup=cancel_kb()
    )
    await state.set_state(AddMovieState.waiting_file)


@router.message(AddMovieState.waiting_file, F.video)
async def add_movie_video(message: Message, state: FSMContext):
    await state.update_data(file_id=message.video.file_id, file_type="video")
    await message.answer("📝 Kino haqida qisqacha yozing (yoki /skip bosing):")
    await state.set_state(AddMovieState.waiting_caption)


@router.message(AddMovieState.waiting_file, F.document)
async def add_movie_document(message: Message, state: FSMContext):
    await state.update_data(file_id=message.document.file_id, file_type="document")
    await message.answer("📝 Kino haqida qisqacha yozing (yoki /skip bosing):")
    await state.set_state(AddMovieState.waiting_caption)


@router.message(AddMovieState.waiting_file, F.photo)
async def add_movie_photo(message: Message, state: FSMContext):
    await state.update_data(file_id=message.photo[-1].file_id, file_type="photo")
    await message.answer("📝 Kino haqida qisqacha yozing (yoki /skip bosing):")
    await state.set_state(AddMovieState.waiting_caption)


@router.message(AddMovieState.waiting_file)
async def add_movie_file_invalid(message: Message):
    if message.text == "❌ Bekor qilish":
        return
    await message.answer("⚠️ Iltimos, video, dokument yoki rasm yuboring!")


@router.message(AddMovieState.waiting_caption)
async def add_movie_caption(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=remove_kb())

    caption = "" if message.text == "/skip" else message.text.strip()
    data = await state.get_data()

    await add_movie(
        code=data['code'],
        title=data['title'],
        file_id=data['file_id'],
        file_type=data['file_type'],
        caption=caption,
        added_by=message.from_user.id
    )
    await state.clear()

    await message.answer(
        f"✅ <b>Kino muvaffaqiyatli qo'shildi!</b>\n\n"
        f"📌 Kod: <code>{data['code']}</code>\n"
        f"🎬 Nomi: {data['title']}\n"
        f"📁 Tur: {data['file_type']}\n\n"
        f"🔗 Havola: <code>https://t.me/YOUR_BOT?start={data['code']}</code>",
        reply_markup=remove_kb(),
        parse_mode="HTML"
    )


# ==================== KINO O'CHIRISH ====================
@router.callback_query(F.data == "admin_del_movie")
async def admin_del_movie(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    await callback.message.edit_text(
        "🗑 <b>Kino o'chirish</b>\n\n"
        "O'chirmoqchi bo'lgan kino kodini yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(DelMovieState.waiting_code)


@router.message(DelMovieState.waiting_code)
async def del_movie_code(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=remove_kb())

    code = message.text.strip()
    movie = await get_movie(code)
    if not movie:
        return await message.answer("❌ Bunday kodli kino topilmadi!")

    await delete_movie(code)
    await state.clear()
    await message.answer(
        f"✅ <b>{movie['title']}</b> (Kod: {code}) o'chirildi!",
        reply_markup=remove_kb(),
        parse_mode="HTML"
    )


# ==================== STATISTIKA ====================
@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    users = await get_users_count()
    movies = await get_movies_count()
    active_subs = await get_active_subs_count()
    today_views = await get_today_views()
    pending = await get_pending_subscriptions()
    top = await get_top_movies(5)

    text = (
        "📊 <b>Bot Statistikasi</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{format_number(users)}</b>\n"
        f"🎬 Kinolar soni: <b>{movies}</b>\n"
        f"💎 Aktiv obunalar: <b>{active_subs}</b>\n"
        f"⏳ Kutilayotgan obunalar: <b>{len(pending)}</b>\n"
        f"👁 Bugungi ko'rishlar: <b>{today_views}</b>\n"
    )

    if top:
        text += "\n🔥 <b>Top 5 kino:</b>\n"
        for i, m in enumerate(top, 1):
            text += f"  {i}. {m['title']} — 👁 {m['views']}\n"

    text += f"\n🌐 Dashboard: http://localhost:{WEB_PORT}"
    await callback.message.edit_text(
        text,
        reply_markup=back_kb("admin_menu"),
        parse_mode="HTML"
    )


# ==================== FOYDALANUVCHILAR ====================
@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    users = await get_all_users()
    count = len(users)

    text = f"👥 <b>Foydalanuvchilar ({count} ta)</b>\n\n"
    for u in users[:20]:
        ban_emoji = "🚫" if u['is_banned'] else "✅"
        text += f"{ban_emoji} {u['full_name']} — <code>{u['user_id']}</code>\n"

    if count > 20:
        text += f"\n... va yana {count - 20} ta"

    await callback.message.edit_text(
        text,
        reply_markup=back_kb("admin_menu"),
        parse_mode="HTML"
    )


# ==================== OBUNALAR BOSHQARUVI ====================
@router.callback_query(F.data == "admin_subscriptions")
async def admin_subscriptions(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    subs = await get_pending_subscriptions()
    if not subs:
        return await callback.message.edit_text(
            "✅ Kutilayotgan obuna so'rovlari yo'q.",
            reply_markup=back_kb("admin_menu"),
            parse_mode="HTML"
        )

    text = f"⏳ <b>Kutilayotgan obunalar ({len(subs)} ta)</b>\n\n"
    for s in subs[:10]:
        text += (
            f"🆔 #{s['id']} — User: <code>{s['user_id']}</code>\n"
            f"   📦 {s['plan']} | 📅 {s['requested_at'][:10]}\n\n"
        )

    await callback.message.edit_text(text, reply_markup=back_kb("admin_menu"), parse_mode="HTML")

    # Har bir so'rov uchun alohida xabar
    for s in subs[:10]:
        kb = approve_sub_kb(s['id'])
        sub_text = (
            f"📋 <b>Obuna so'rovi #{s['id']}</b>\n\n"
            f"👤 User ID: <code>{s['user_id']}</code>\n"
            f"📦 Tarif: {s['plan']}\n"
            f"📅 Yuborilgan: {s['requested_at']}"
        )
        if s['receipt_file_id']:
            await callback.message.answer_photo(s['receipt_file_id'], caption=sub_text, reply_markup=kb, parse_mode="HTML")
        else:
            await callback.message.answer(sub_text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("approve_sub_"))
async def approve_sub(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    sub_id = int(callback.data.split("_")[-1])
    sub = await get_subscription_by_id(sub_id)
    if not sub:
        return await callback.answer("❌ So'rov topilmadi!", show_alert=True)

    if sub['status'] != 'pending':
        return await callback.answer("ℹ️ Bu so'rov allaqachon ko'rib chiqilgan.", show_alert=True)

    days_map = {"1 oylik": 30, "3 oylik": 90, "6 oylik": 180, "1 yillik": 365}
    days = days_map.get(sub['plan'], 30)

    await approve_subscription(sub_id, callback.from_user.id, days)

    await callback.message.edit_caption(
        caption=f"✅ <b>Tasdiqlandi!</b>\n\n"
        f"👤 User: <code>{sub['user_id']}</code>\n"
        f"📦 Tarif: {sub['plan']}\n"
        f"📅 Muddat: {days} kun",
        parse_mode="HTML"
    )

    # Foydalanuvchiga xabar
    try:
        await bot.send_message(
            sub['user_id'],
            f"🎉 <b>Obunangiz tasdiqlandi!</b>\n\n"
            f"📦 Tarif: {sub['plan']}\n"
            f"📅 Muddat: {days} kun\n\n"
            f"Yoqimli tomosha! 🎬",
            parse_mode="HTML"
        )
    except Exception:
        pass


@router.callback_query(F.data.startswith("reject_sub_"))
async def reject_sub(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    sub_id = int(callback.data.split("_")[-1])
    sub = await get_subscription_by_id(sub_id)
    if not sub:
        return await callback.answer("❌ So'rov topilmadi!", show_alert=True)

    await reject_subscription(sub_id)

    await callback.message.edit_caption(
        caption=f"❌ <b>Rad etildi!</b>\n\n"
        f"👤 User: <code>{sub['user_id']}</code>\n"
        f"📦 Tarif: {sub['plan']}",
        parse_mode="HTML"
    )

    try:
        await bot.send_message(
            sub['user_id'],
            "❌ <b>Obuna so'rovingiz rad etildi.</b>\n\n"
            "Sabab: to'lov tasdiqlanmadi.\n"
            "Qayta urinib ko'ring yoki admin bilan bog'laning.",
            parse_mode="HTML"
        )
    except Exception:
        pass


# ==================== XABAR YUBORISH (BROADCAST) ====================
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    await callback.message.edit_text(
        "📨 <b>Ommaviy xabar yuborish</b>\n\n"
        "Barcha foydalanuvchilarga yuboriladigan xabarni yozing:\n"
        "(matn, rasm, video yuborishingiz mumkin)",
        parse_mode="HTML"
    )
    await state.set_state(BroadcastState.waiting_message)


@router.message(BroadcastState.waiting_message)
async def broadcast_send(message: Message, state: FSMContext, bot: Bot):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=remove_kb())

    await state.clear()
    users = await get_all_users()
    sent = 0
    failed = 0

    status_msg = await message.answer(f"📨 Yuborilmoqda... 0/{len(users)}")

    for user in users:
        try:
            await message.copy_to(user['user_id'])
            sent += 1
        except Exception:
            failed += 1

        if (sent + failed) % 25 == 0:
            try:
                await status_msg.edit_text(f"📨 Yuborilmoqda... {sent + failed}/{len(users)}")
            except Exception:
                pass

    await status_msg.edit_text(
        f"✅ <b>Xabar yuborildi!</b>\n\n"
        f"📨 Yuborildi: {sent}\n"
        f"❌ Xatolik: {failed}\n"
        f"👥 Jami: {len(users)}",
        parse_mode="HTML"
    )


# ==================== BAN BOSHQARUVI ====================
@router.callback_query(F.data == "admin_ban")
async def admin_ban_menu(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🚫 Ban qilish", callback_data="do_ban"),
            InlineKeyboardButton(text="✅ Unban qilish", callback_data="do_unban")
        ],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_menu")]
    ])
    await callback.message.edit_text(
        "🚫 <b>Ban boshqaruvi</b>\n\nAmalni tanlang:",
        reply_markup=kb,
        parse_mode="HTML"
    )


@router.callback_query(F.data == "do_ban")
async def do_ban(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🚫 Ban qilish uchun User ID ni yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(BanState.waiting_user_id)


@router.message(BanState.waiting_user_id)
async def ban_user_handler(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
        await ban_user(user_id)
        await state.clear()
        await message.answer(
            f"🚫 Foydalanuvchi <code>{user_id}</code> banlandi!",
            reply_markup=remove_kb(),
            parse_mode="HTML"
        )
    except ValueError:
        await message.answer("⚠️ Iltimos, to'g'ri User ID kiriting!")


@router.callback_query(F.data == "do_unban")
async def do_unban(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "✅ Unban qilish uchun User ID ni yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(UnbanState.waiting_user_id)


@router.message(UnbanState.waiting_user_id)
async def unban_user_handler(message: Message, state: FSMContext):
    try:
        user_id = int(message.text.strip())
        await unban_user(user_id)
        await state.clear()
        await message.answer(
            f"✅ Foydalanuvchi <code>{user_id}</code> unbanlandi!",
            reply_markup=remove_kb(),
            parse_mode="HTML"
        )
    except ValueError:
        await message.answer("⚠️ Iltimos, to'g'ri User ID kiriting!")


# ==================== KANAL BOSHQARUVI ====================
@router.callback_query(F.data == "admin_channels")
async def admin_channels(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)

    channels = await get_channels()
    text = "📢 <b>Majburiy kanallar</b>\n\n"
    if channels:
        for ch in channels:
            text += f"• {ch['title'] or 'Kanal'} — <code>{ch['channel_id']}</code>\n"
    else:
        text += "Hozircha kanallar yo'q.\n"

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="add_channel"),
            InlineKeyboardButton(text="➖ Kanal o'chirish", callback_data="remove_channel_menu")
        ],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="admin_menu")]
    ])
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "add_channel")
async def add_channel_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📢 Kanal ID sini yuboring (masalan: <code>-1001234567890</code>):",
        parse_mode="HTML"
    )
    await state.set_state(ChannelState.waiting_channel_id)


@router.message(ChannelState.waiting_channel_id)
async def add_channel_id(message: Message, state: FSMContext):
    try:
        channel_id = int(message.text.strip())
        await state.update_data(channel_id=channel_id)
        await message.answer("🔗 Kanal havolasini yuboring (masalan: https://t.me/kanal):")
        await state.set_state(ChannelState.waiting_channel_url)
    except ValueError:
        await message.answer("⚠️ To'g'ri ID kiriting!")


@router.message(ChannelState.waiting_channel_url)
async def add_channel_url(message: Message, state: FSMContext):
    await state.update_data(channel_url=message.text.strip())
    await message.answer("📝 Kanal nomini yuboring:")
    await state.set_state(ChannelState.waiting_channel_title)


@router.message(ChannelState.waiting_channel_title)
async def add_channel_title(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_channel(data['channel_id'], data['channel_url'], message.text.strip())
    await state.clear()
    await message.answer(
        f"✅ Kanal qo'shildi!\n\n"
        f"📢 {message.text.strip()}\n"
        f"🆔 {data['channel_id']}",
        reply_markup=remove_kb()
    )


@router.callback_query(F.data == "remove_channel_menu")
async def remove_channel_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "O'chirmoqchi bo'lgan kanal ID sini yuboring:",
        parse_mode="HTML"
    )
    await state.set_state(RemoveChannelState.waiting_channel_id)


@router.message(RemoveChannelState.waiting_channel_id)
async def remove_channel_handler(message: Message, state: FSMContext):
    try:
        channel_id = int(message.text.strip())
        await remove_channel(channel_id)
        await state.clear()
        await message.answer(f"✅ Kanal o'chirildi!", reply_markup=remove_kb())
    except ValueError:
        await message.answer("⚠️ To'g'ri ID kiriting!")


# === Dashboard link ===
@router.callback_query(F.data == "admin_dashboard")
async def admin_dashboard(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return await callback.answer("⛔ Ruxsat yo'q!", show_alert=True)
    await callback.message.edit_text(
        f"🌐 <b>Web Dashboard</b>\n\n"
        f"🔗 http://localhost:{WEB_PORT}\n\n"
        f"Dashboard orqali barcha ma'lumotlarni ko'rishingiz mumkin.",
        reply_markup=back_kb("admin_menu"),
        parse_mode="HTML"
    )
