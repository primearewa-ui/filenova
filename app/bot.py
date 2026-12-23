import asyncio, logging, os, tempfile, uuid
from pathlib import Path
from datetime import datetime, timezone
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from app.config import config
from app import db
from app.keyboards import main_menu, image_menu, pdf_menu, back_menu
from app.states import Workflow
from app.processing import make_zip, compress_image, resize_image, merge_pdfs, compress_pdf, safe_name

logging.basicConfig(level=logging.INFO)
bot = Bot(config.bot_token)
dp = Dispatcher(storage=MemoryStorage())

OPS = {
    "compress": ("📦 Compress file", False),
    "protect": ("🔐 Password-protect file", False),
    "image_compress": ("🗜 Compress image", False),
    "image_resize": ("📐 Resize image", True),
    "pdf_compress": ("🗜 Compress PDF", True),
    "pdf_merge": ("➕ Merge PDFs", True),
}

def is_admin(user_id):
    return user_id in config.admin_ids

async def can_run(user_id):
    if db.is_premium(user_id) or is_admin(user_id):
        return True
    return db.daily_jobs(user_id) < config.free_daily_jobs

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    db.touch_user(message.from_user)
    premium = db.is_premium(message.from_user.id)
    tag = "💎 PREMIUM MEMBER" if premium else "FREE PLAN"
    await message.answer(
        "✨ <b>FILENOVA</b>\n"
        "<i>Your files. Refined, protected, ready.</i>\n\n"
        f"<code>{tag}</code>\n\n"
        "Choose a tool below to get started.",
        reply_markup=main_menu(premium), parse_mode="HTML"
    )

@dp.message(Command("admin"))
async def admin(message: Message):
    if not is_admin(message.from_user.id):
        return
    users, premium, jobs = db.stats()
    await message.answer(f"🛠 <b>FILENOVA CONTROL</b>\nUsers: {users}\nPremium records: {premium}\nJobs: {jobs}",
                         parse_mode="HTML")

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("✨ <b>FILENOVA</b>\nChoose a tool.", reply_markup=main_menu(db.is_premium(call.from_user.id)), parse_mode="HTML")
    await call.answer()

@dp.callback_query(F.data == "menu:images")
async def images(call: CallbackQuery):
    await call.message.edit_text("🖼 <b>IMAGE STUDIO</b>\nChoose an operation.", reply_markup=image_menu(), parse_mode="HTML")
    await call.answer()

@dp.callback_query(F.data == "menu:pdf")
async def pdf(call: CallbackQuery):
    await call.message.edit_text("📄 <b>PDF STUDIO</b>\nChoose an operation.", reply_markup=pdf_menu(), parse_mode="HTML")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help_menu(call: CallbackQuery):
    await call.message.edit_text(
        "Send a document or image after choosing a tool.\n\n"
        "🔐 Password protection creates an AES-256 encrypted ZIP archive.\n"
        "📦 Compression creates a ZIP archive; already-compressed formats may not shrink.\n"
        "📄 PDF and 🖼 image tools work on supported file types.\n"
        "Files are processed temporarily and deleted after delivery.",
        reply_markup=back_menu()
    )
    await call.answer()

@dp.callback_query(F.data == "account")
async def account(call: CallbackQuery):
    premium = db.is_premium(call.from_user.id)
    count = db.daily_jobs(call.from_user.id)
    await call.message.edit_text(
        f"👤 <b>YOUR ACCOUNT</b>\nPlan: {'💎 Premium' if premium else 'Free'}\n"
        f"Jobs used today: {count if not premium else 'Unlimited'}",
        reply_markup=main_menu(premium), parse_mode="HTML"
    )
    await call.answer()

@dp.callback_query(F.data == "premium")
async def premium(call: CallbackQuery):
    await call.message.edit_text(
        "💎 <b>FILENOVA PREMIUM</b>\n\n"
        "• Higher processing limits\n• Premium image and PDF tools\n"
        "• Priority access as capacity allows\n• Support for future premium features\n\n"
        f"<b>{config.premium_monthly_stars} Telegram Stars / 30 days</b>",
        reply_markup=__import__("aiogram").types.InlineKeyboardMarkup(inline_keyboard=[
            [__import__("aiogram").types.InlineKeyboardButton(text="💎 Subscribe with Stars", callback_data="buy:premium")],
            [__import__("aiogram").types.InlineKeyboardButton(text="⬅️ Main menu", callback_data="home")]
        ]), parse_mode="HTML"
    )
    await call.answer()

@dp.callback_query(F.data == "buy:premium")
async def buy_premium(call: CallbackQuery):
    await bot.send_invoice(
        chat_id=call.from_user.id,
        title="FileNova Premium — 30 days",
        description="Unlock premium processing and higher usage limits.",
        payload=f"filenova-premium-{call.from_user.id}",
        currency="XTR",
        prices=[LabeledPrice(label="30 days of FileNova Premium", amount=config.premium_monthly_stars)]
    )
    await call.answer()

@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)

@dp.message(F.successful_payment)
async def payment_success(message: Message):
    payment = message.successful_payment
    if payment.currency == "XTR" and payment.invoice_payload.startswith(f"filenova-premium-{message.from_user.id}"):
        db.grant_premium(message.from_user.id, config.premium_monthly_days)
        await message.answer("💎 <b>Premium activated!</b>\nWelcome to FileNova Premium.", parse_mode="HTML",
                             reply_markup=main_menu(True))

@dp.callback_query(F.data.startswith("op:"))
async def choose_operation(call: CallbackQuery, state: FSMContext):
    op = call.data.split(":", 1)[1]
    if op not in OPS:
        await call.answer("Unknown tool.", show_alert=True); return
    if OPS[op][1] and not (db.is_premium(call.from_user.id) or is_admin(call.from_user.id)):
        await call.answer("This is a Premium tool. Open Premium to upgrade.", show_alert=True); return
    if not await can_run(call.from_user.id):
        await call.answer("Daily free limit reached. Upgrade to Premium for higher limits.", show_alert=True); return
    await state.clear()
    await state.update_data(operation=op)
    await state.set_state(Workflow.waiting_file)
    await call.message.answer(f"{OPS[op][0]}\n\nNow send the file as a document.")
    await call.answer()

@dp.message(Workflow.waiting_file, F.document)
async def receive_file(message: Message, state: FSMContext):
    data = await state.get_data()
    op = data.get("operation")
    doc = message.document
    if doc.file_size and doc.file_size > config.max_upload_mb * 1024 * 1024:
        await message.answer(f"File is too large. Maximum: {config.max_upload_mb} MB.")
        return
    if op in ("image_compress", "image_resize") and not (doc.mime_type or "").startswith("image/"):
        await message.answer("Please send an image as a document.")
        return
    if op in ("pdf_compress", "pdf_merge") and not (doc.file_name or "").lower().endswith(".pdf"):
        await message.answer("Please send a PDF document.")
        return
    if op == "protect":
        await state.update_data(file_id=doc.file_id, filename=safe_name(doc.file_name or "file"))
        await state.set_state(Workflow.waiting_password)
        await message.answer("🔐 Send the password for your encrypted ZIP. Use at least 8 characters. Do not reuse an important account password.")
        return
    await process_single(message, state, doc.file_id, safe_name(doc.file_name or "file"), op)

async def process_single(message, state, file_id, filename, op, password=None):
    status = await message.answer("⚡ <b>Processing your file…</b>", parse_mode="HTML")
    tempdir = Path(tempfile.mkdtemp(prefix="filenova_"))
    try:
        tg_file = await bot.get_file(file_id)
        source = tempdir / filename
        await bot.download_file(tg_file.file_path, destination=source)
        suffix = source.suffix.lower()
        output = tempdir / (source.stem + "_filenova" + (".zip" if op in ("compress", "protect") else ".jpg" if op.startswith("image_") else ".pdf"))
        if op in ("compress", "protect"):
            make_zip(source, output, password=password)
        elif op == "image_compress":
            compress_image(source, output)
        elif op == "image_resize":
            resize_image(source, output)
        elif op == "pdf_compress":
            compress_pdf(source, output)
        else:
            raise ValueError("Unsupported operation.")
        await message.answer_document(output.open("rb"), caption=f"✨ FileNova complete · {output.stat().st_size/1024:.1f} KB")
        db.record_job(message.from_user.id, op)
        await status.delete()
        await state.clear()
    except Exception as exc:
        logging.exception("File processing failed")
        await status.edit_text(f"⚠️ Couldn't process this file: {str(exc)[:180]}")
    finally:
        import shutil
        shutil.rmtree(tempdir, ignore_errors=True)

@dp.message(Workflow.waiting_password)
async def receive_password(message: Message, state: FSMContext):
    password = (message.text or "").strip()
    if len(password) < 8:
        await message.answer("Use at least 8 characters. Please send another password.")
        return
    data = await state.get_data()
    await process_single(message, state, data["file_id"], data["filename"], "protect", password=password)
    try:
        await message.delete()
    except Exception:
        pass

@dp.message()
async def unknown(message: Message):
    await message.answer("Choose a tool first with /start, then send your file.")

async def main():
    db.init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
