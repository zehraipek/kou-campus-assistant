import asyncio
import logging
import os
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from duyurular import duyurulari_getir, guncel_duyurulari_sec

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
GUN_SAYISI = 60
GUNCELLEME_ARALIGI_SAAT = 4

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)


async def duyurulari_guncelle(context: ContextTypes.DEFAULT_TYPE):
    logging.info("Duyurular indiriliyor...")
    try:
        tum_duyurular = await asyncio.to_thread(duyurulari_getir)
    except Exception as hata:
        logging.exception("Duyurular güncellenemedi")
        return

    context.bot_data["duyurular"] = tum_duyurular
    context.bot_data["son_guncelleme"] = datetime.now()
    logging.info(f"Duyurular güncellendi: {len(tum_duyurular)} adet")


async def start_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Merhaba! Ben KOU Kampüs Asistanı 🎓\n\n"
        "Kocaeli Üniversitesi'nin güncel duyurularını görmek için /duyurular yaz."
    )


async def duyurular_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tum_duyurular = context.bot_data.get("duyurular")

    if tum_duyurular is None:
        await update.message.reply_text(
            "Duyurular henüz yükleniyor ⏳ Yarım dakika sonra tekrar dener misin?"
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

    son_guncelleme = context.bot_data["son_guncelleme"].strftime("%d.%m.%Y %H:%M")
    mesaj = (
        f"Güncel duyurular ({len(guncel)} adet):\n\n"
        + "\n\n".join(satirlar)
        + f"\n\n🕒 Son güncelleme: {son_guncelleme}"
    )
    await update.message.reply_text(mesaj[:4000])


def main():
    if not TOKEN:
        print("HATA: .env dosyasında TELEGRAM_TOKEN bulunamadı.")
        return

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_komutu))
    app.add_handler(CommandHandler("duyurular", duyurular_komutu))

    app.job_queue.run_repeating(
        duyurulari_guncelle,
        interval=GUNCELLEME_ARALIGI_SAAT * 60 * 60,
        first=5,
    )

    print("Bot çalışıyor... Durdurmak için terminalde Ctrl+C'ye bas.")
    app.run_polling()


if __name__ == "__main__":
    main()