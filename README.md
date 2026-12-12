# KOU Campus Assistant

A bot that tracks Kocaeli University announcements, so students don't have to check the website. **(Work in progress)**

## Why

Many students miss important announcements because they don't check the website regularly. Instead of checking the university website for announcements every time, I wanted to build an assistant that tells me about exam dates, announcements and events directly.

## Current status

- ✅ v1: Fetches announcements from the university's API and lists current ones
- ⬜ v2: Telegram bot interface
- ⬜ v3: Academic calendar and reminders for upcoming dates
- ⬜ v4: Answering free-form questions with AI (RAG)
- ⬜ v5: Support for more universities

## How it works

The announcements page loads its content with JavaScript, so the page's HTML does not contain the announcements. Using the browser's Network tab, I found the API the page uses:

`GET https://api.kocaeli.edu.tr/api/Announcement/GetAll?TranslationCode=2`

What I learned by testing:
- The request needs a `Code: 1000` header (the main university site's code). Without it, the API returns only one default item.
- `TranslationCode=1` returns English (falls back to Turkish), `TranslationCode=2` returns Turkish.
- Some announcements have end dates far in the future (e.g. 2055), so "current" is defined as: published in the last 60 days and not expired yet.

## How to run

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python duyurular.py
```

*This is an unofficial student project and is not affiliated with Kocaeli University.*