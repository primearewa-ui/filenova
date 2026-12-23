from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def main_menu(premium=False):
    rows = [
        [InlineKeyboardButton(text="📦 Compress file", callback_data="op:compress"),
         InlineKeyboardButton(text="🔐 Protect with password", callback_data="op:protect")],
        [InlineKeyboardButton(text="🖼 Image tools", callback_data="menu:images"),
         InlineKeyboardButton(text="📄 PDF tools", callback_data="menu:pdf")],
        [InlineKeyboardButton(text="📊 My account", callback_data="account"),
         InlineKeyboardButton(text="💎 Premium", callback_data="premium")],
        [InlineKeyboardButton(text="❓ Help", callback_data="help")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Main menu", callback_data="home")]
    ])

def image_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗜 Compress image", callback_data="op:image_compress")],
        [InlineKeyboardButton(text="📐 Resize image", callback_data="op:image_resize")],
        [InlineKeyboardButton(text="⬅️ Main menu", callback_data="home")]
    ])

def pdf_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗜 Compress PDF", callback_data="op:pdf_compress")],
        [InlineKeyboardButton(text="➕ Merge PDFs", callback_data="op:pdf_merge")],
        [InlineKeyboardButton(text="⬅️ Main menu", callback_data="home")]
    ])
