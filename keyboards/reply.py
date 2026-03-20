from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove


def admin_reply_kb():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Kino qo'shish"), KeyboardButton(text="📊 Statistika")],
            [KeyboardButton(text="✅ Obunalar"), KeyboardButton(text="👥 Foydalanuvchilar")],
            [KeyboardButton(text="📨 Xabar yuborish"), KeyboardButton(text="⚙️ Sozlamalar")]
        ],
        resize_keyboard=True
    )


def cancel_kb():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True
    )


def remove_kb():
    return ReplyKeyboardRemove()
