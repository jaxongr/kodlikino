from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎬 Kino izlash", callback_data="search_movie")],
        [InlineKeyboardButton(text="🔥 Top kinolar", callback_data="top_movies")],
        [
            InlineKeyboardButton(text="💎 Obuna", callback_data="subscription"),
            InlineKeyboardButton(text="👤 Profil", callback_data="profile")
        ],
        [InlineKeyboardButton(text="📢 Kanallar", callback_data="channels")]
    ])


def admin_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎬 Kino qo'shish", callback_data="admin_add_movie"),
            InlineKeyboardButton(text="🗑 Kino o'chirish", callback_data="admin_del_movie")
        ],
        [
            InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats"),
            InlineKeyboardButton(text="👥 Foydalanuvchilar", callback_data="admin_users")
        ],
        [
            InlineKeyboardButton(text="✅ Obunalar", callback_data="admin_subscriptions"),
            InlineKeyboardButton(text="📢 Kanallar", callback_data="admin_channels")
        ],
        [
            InlineKeyboardButton(text="📨 Xabar yuborish", callback_data="admin_broadcast"),
            InlineKeyboardButton(text="🚫 Ban boshqaruvi", callback_data="admin_ban")
        ],
        [InlineKeyboardButton(text="🌐 Web Dashboard", callback_data="admin_dashboard")],
        [InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="back_main")]
    ])


def back_kb(callback_data: str = "back_main"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data=callback_data)]
    ])


def subscription_plans_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 1 oylik - 10,000 so'm", callback_data="sub_1month")],
        [InlineKeyboardButton(text="📅 3 oylik - 25,000 so'm", callback_data="sub_3month")],
        [InlineKeyboardButton(text="📅 6 oylik - 45,000 so'm", callback_data="sub_6month")],
        [InlineKeyboardButton(text="📅 1 yillik - 80,000 so'm", callback_data="sub_1year")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")]
    ])


def approve_sub_kb(sub_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_sub_{sub_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_sub_{sub_id}")
        ]
    ])


def confirm_kb(action: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha", callback_data=f"confirm_{action}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data="cancel_action")
        ]
    ])


def channel_sub_kb(channels):
    buttons = []
    for ch in channels:
        buttons.append([InlineKeyboardButton(text=f"📢 {ch['title'] or 'Kanal'}", url=ch['channel_url'])])
    buttons.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data="check_sub")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def movie_kb(code: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Asosiy menyu", callback_data="back_main")]
    ])


def pagination_kb(current_page: int, total_pages: int, prefix: str):
    buttons = []
    if current_page > 1:
        buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"{prefix}_page_{current_page - 1}"))
    buttons.append(InlineKeyboardButton(text=f"{current_page}/{total_pages}", callback_data="noop"))
    if current_page < total_pages:
        buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"{prefix}_page_{current_page + 1}"))
    return buttons
