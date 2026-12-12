import asyncio
import os
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from duyurular import duyurulari_getir, guncel_duyurulari_sec

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
GUN_SAYISI = 60


async def start_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Merhaba! Ben KOU Kampüs Asistanı 🎓\n\n"
        "Kocaeli Üniversitesi'nin güncel duyurularını görmek için /duyurular yaz."
    )


async def duyurular_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Duyurular getiriliyor, birkaç saniye sürebilir... ⏳")

    try:
        tum_duyurular = await asyncio.to_thread(duyurulari_getir)
    except Exception:
        await update.message.reply_text(
            "Üniversite sitesine şu an ulaşamadım 😕 Biraz sonra tekrar dener misin?"
        )
        return

    guncel = guncel_duyurulari_sec(tum_duyurular, GUN_SAYISI)

    if not guncel:
        await update.message.reply_text(f"Son {GUN_SAYISI} günde güncel duyuru yok.")
        return

    satirlar = []
    for d in guncel:
        tarih = datetime.fromisoformat(d["startDate"]).strftime("%d.%m.%Y")
        satirlar.append(f"📌 {tarih}\n{d['title']}")

    mesaj = f"Güncel duyurular ({len(guncel)} adet):\n\n" + "\n\n".join(satirlar)
    await update.message.reply_text(mesaj[:4000])


def main():
    if not TOKEN:
        print("HATA: .env dosyasında TELEGRAM_TOKEN bulunamadı.")
        return

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_komutu))
    app.add_handler(CommandHandler("duyurular", duyurular_komutu))

    print("Bot çalışıyor... Durdurmak için terminalde Ctrl+C'ye bas.")
    app.run_polling()


if __name__ == "__main__":
    main()