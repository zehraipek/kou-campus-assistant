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
- `gecis.py` — One-time migration of local data (`veri.db`, or the old `veri.json`) to the database at `DATABASE_URL`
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

## Deploying to Heroku

The project already contains what Heroku needs: `Procfile` (runs the bot as a **worker**, not a web server), `.python-version` (Python 3.13) and `requirements.txt`. You need the [Heroku CLI](https://devcenter.heroku.com/articles/heroku-cli) and a Heroku account.

1. **Create the app:**
   ```
   heroku create your-app-name
   ```
2. **Add PostgreSQL.** This sets `DATABASE_URL` automatically (it may start with `postgres://`, which works as is):
   ```
   heroku addons:create heroku-postgresql:essential-0 -a your-app-name
   ```
   `essential-0` is the smallest plan at the time of writing. Plan names and prices can change, so check [Heroku's pricing page](https://www.heroku.com/pricing) on the day you deploy.
3. **Set the Telegram token:**
   ```
   heroku config:set TELEGRAM_TOKEN=your_token_here -a your-app-name
   ```
4. **Push the code:**
   ```
   git push heroku main
   ```
5. **Copy your existing data once (optional).** Stop the bot on your computer first. Then run `gecis.py` **on your computer**, not on Heroku: your local `veri.db` and `veri.json` are not uploaded to Heroku. The script copies `veri.db` (or `veri.json` if there is no `veri.db`) into the database at `DATABASE_URL`, and leaves the local files untouched. In PowerShell:
   ```
   $env:DATABASE_URL = heroku config:get DATABASE_URL -a your-app-name
   python gecis.py
   Remove-Item Env:DATABASE_URL
   ```
   The last line matters: while `DATABASE_URL` is set in that terminal, a local `python bot.py` would use the Heroku database.
6. **Start the worker.** Heroku does not start worker processes on its own:
   ```
   heroku ps:scale worker=1 -a your-app-name
   heroku logs --tail -a your-app-name
   ```

Only one copy of the bot can run at a time: keep the local bot stopped while the Heroku worker is running, or Telegram will reject one of them.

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