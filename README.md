# FileNova — Telegram file utility bot

A Python/Aiogram starter with:
- ZIP compression for arbitrary files
- AES-256 password-protected ZIP archives
- Image compression and resizing
- PDF compression and PDF merge menu (merge workflow is a planned extension)
- SQLite user records and daily usage counts
- Telegram Stars premium purchase flow
- Admin statistics command

## Important deployment note
This bot uses Telegram long polling and local temporary files. **Do not deploy the worker as a Vercel serverless function.** Run it as a persistent worker on Railway, Render background worker, Fly.io, or a VPS. Vercel can host a separate web dashboard later.

SQLite is suitable for a single small worker instance. For multiple instances or production-scale use, move user/subscription/job data to PostgreSQL. The bot's temporary working directory must be writable and have enough disk space.

## Setup
1. Create a new Telegram bot with @BotFather.
2. Copy `.env.example` to `.env`.
3. Set `BOT_TOKEN` and your numeric Telegram ID in `ADMIN_IDS`.
4. Install Python 3.12 and dependencies:
   `pip install -r requirements.txt`
5. Start:
   `python -m app.bot`

## Features and limitations in this starter
- Password protection wraps the uploaded file in an AES-256 encrypted ZIP. The original upload is not encrypted in transit by this feature, and Telegram itself receives the file.
- Compression cannot guarantee a smaller result, especially for JPEG, MP4, PDF and other already-compressed formats.
- The current PDF merge menu is a placeholder; multi-file collection and merge execution need to be completed before advertising it as available.
- Image output is JPEG, so transparent backgrounds are not preserved.
- The initial Stars flow grants a fixed 30-day period after successful payment. Add refund handling, renewal handling, idempotency and persistent payment records before commercial launch.
- File uploads are capped by `MAX_UPLOAD_MB`; adjust this to the limits of your hosting and Telegram Bot API configuration.
- Add antivirus scanning, stricter per-user quotas, secure logging, cleanup jobs, monitoring and privacy/retention controls before accepting sensitive customer files.

## Environment variables
See `.env.example`. Never commit `.env` or publish your bot token.
