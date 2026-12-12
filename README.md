# KOU Campus Assistant

A Telegram bot that tracks Kocaeli University announcements, so students don't have to check the website. **(Work in progress)**

## Why

Many students miss important announcements because they don't check the website regularly. Instead of checking the university website for announcements every time, I wanted to build an assistant that tells me about exam dates, announcements and events directly.

## Features

- `/duyurular` — Lists current announcements (published in the last 60 days and not expired)
- `/takvim` — Shows upcoming academic calendar dates
- Ask in plain Turkish, e.g. *"Vizeler ne zaman?"* or *"Büt sonuçları ne zaman açıklanıyor?"*
- `/abone` — Subscribe to notifications: the bot sends a message when a new announcement is published
- `/iptal` — Unsubscribe

## Current status

- ✅ v1: Fetches announcements from the university's API
- ✅ v2: Telegram bot interface
- ✅ v3: New announcement notifications and academic calendar answers (keyword-based)
- ⬜ v4: Answering free-form questions with AI (RAG)
- ⬜ v5: Support for more universities

## How it works

The announcements page loads its content with JavaScript, so the page's HTML does not contain the announcements. Using the browser's Network tab, I found the API the page uses:

`GET https://api.kocaeli.edu.tr/api/Announcement/GetAll?TranslationCode=2`

What I learned by testing:
- The request needs a `Code: 1000` header (the main university site's code). Without it, the API returns only one default item.
- `TranslationCode=1` returns English (falls back to Turkish), `TranslationCode=2` returns Turkish.
- Some announcements have end dates far in the future (e.g. 2055), so "current" is defined as: published in the last 60 days and not expired yet.

Design decisions:
- **Background fetching:** The API returns all ~930 announcements (~3 MB) and responds slowly. Instead of fetching on every command, the bot fetches every 4 hours in the background and answers instantly from memory.
- **Retry on failure:** If a fetch fails or returns a suspiciously small list, the bot tries again every 5 minutes until it succeeds, instead of waiting for the next 4-hour update.
- **New announcement detection:** The bot stores the IDs of announcements it has seen. Unseen IDs are treated as new. On the first run, it only records IDs, so subscribers are not spammed.
- **Safety checks:** If the API returns a suspiciously small list (e.g. because of an error), the update is skipped. If more than 5 new announcements appear at once, subscribers get a single summary message.
- **Storage:** Subscribers and seen IDs are stored in a database: PostgreSQL if the `DATABASE_URL` environment variable is set, otherwise a local SQLite file (`veri.db`). Hosts like Heroku do not keep local files, so a file alone is not enough there.
- **Academic calendar:** The university publishes its calendar as a PDF. Parsing it automatically is error-prone, and a wrong exam date is worse than no answer, so the dates are entered once a year into a JSON file and checked by hand. The calendar does not list exact midterm dates (they are set by each department), so the bot gives the official midterm weeks instead.

## Project structure

- `duyurular.py` — Fetches and filters announcements
- `bot.py` — Telegram bot (commands and scheduled updates)
- `depo.py` — Saves subscribers and seen announcement IDs to the database (PostgreSQL or SQLite)
- `gecis.py` — One-time migration from the old `veri.json` file to the database
- `takvim.py` — Answers academic calendar questions using keyword matching
- `takvimler/` — Academic calendar data (one JSON file per university)
- `tests/` — Automated tests (pytest)

## How to run

1. Create a bot with [@BotFather](https://t.me/BotFather) and get a token.
2. Create a `.env` file in the project folder:
   ```
   TELEGRAM_TOKEN=your_token_here
   ```
3. Install and run:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python bot.py
   ```

If you have a `veri.json` file from an older version, stop the bot and run `python gecis.py` once before starting the new version.

## Running tests

With the virtual environment active and the requirements installed, run this in the project folder:

```
pytest
```

The tests never connect to the internet or Telegram, do not touch your real database, and work without a `.env` file.

## Known limitations

- **Undocumented API:** The university's API is not documented, so it may change or shut down at any time (on 12 December 2026 it was unreachable for hours). When this happens, the bot retries every 5 minutes.
- **Manual calendar:** The academic calendar is entered by hand once a year and only covers the associate and bachelor's degree (Ön Lisans-Lisans) calendar.
- **No exact midterm dates:** Each department sets its own midterm dates, so the bot can only give the midterm weeks.
- **Keyword matching:** Some phrasings are not understood. For example, "Büt'ün tarihi" (the make-up exam's date) fails when written without the apostrophe, because "bütün" also means "all".
- **One university:** Only Kocaeli University is supported for now.
- **Not hosted yet:** The bot does not run on a server yet, so it is offline when my computer is off.

*This is an unofficial student project and is not affiliated with Kocaeli University.*