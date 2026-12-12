import asyncio
import logging
import os
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from depo import kaydet, veritabani_adi, yukle
from duyurular import duyurulari_getir, guncel_duyurulari_sec
from takvim import cevap_olustur, soru_turunu_bul, takvimi_yukle, yaklasan_etkinlikler_mesaji

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
GUN_SAYISI = 60
GUNCELLEME_ARALIGI_SAAT = 4
TEKRAR_DENEME_DAKIKA = 5
TEKRAR_DENEME_ISI = "duyuru_tekrar_deneme"
TOPLU_BILDIRIM_SINIRI = 5
MESAJ_SINIRI = 4000  # Telegram en fazla 4096 karaktere izin veriyor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)

veri = {"aboneler": [], "gorulen_idler": []}  # main() içinde veritabanından doldurulur
TAKVIM = takvimi_yukle("kou")

YARDIM_MESAJI = (
    "Şunları yapabilirim:\n\n"
    "/duyurular → Güncel duyuruları gör\n"
    "/takvim → Yaklaşan akademik tarihleri gör\n"
    "/abone → Yeni duyuru çıkınca haber al\n"
    "/iptal → Bildirimleri kapat\n\n"
    "Bana soru da sorabilirsin, mesela:\n"
    "• Vizeler ne zaman?\n"
    "• Finaller ne zaman başlıyor?\n"
    "• Büt sonuçları ne zaman açıklanıyor?"
)


def duyuru_mesaji(d):
    tarih = datetime.fromisoformat(d["startDate"]).strftime("%d.%m.%Y")
    return f"📌 {tarih}\n{d['title']}"


def mesajlara_bol(parcalar, sinir=MESAJ_SINIRI):
    """Parçaları, hiçbirini ortadan bölmeden, sınırı aşmayan mesajlarda birleştirir."""
    mesajlar = []
    mevcut = ""
    for parca in parcalar:
        aday = f"{mevcut}\n\n{parca}" if mevcut else parca
        if mevcut and len(aday) > sinir:
            mesajlar.append(mevcut)
            mevcut = parca
        else:
            mevcut = aday
    if mevcut:
        mesajlar.append(mevcut)
    return mesajlar


async def yeni_duyurulari_bildir(context: ContextTypes.DEFAULT_TYPE, tum_duyurular):
    gorulen = set(veri["gorulen_idler"])
    ilk_calisma = len(gorulen) == 0

    yeniler = []
    for eleman in tum_duyurular:
        d = eleman["announcement"]
        if d["id"] not in gorulen:
            yeniler.append(d)

    veri["gorulen_idler"] = [eleman["announcement"]["id"] for eleman in tum_duyurular]
    try:
        kaydet(veri)
    except Exception:
        # Veritabanına ulaşılamasa da aboneler duyurudan haberdar olsun
        logging.exception("Görülen duyurular kaydedilemedi")

    if ilk_calisma:
        logging.info("İlk çalışma: mevcut duyurular kaydedildi, bildirim gönderilmedi")
        return
    if not yeniler:
        logging.info("Yeni duyuru yok")
        return

    logging.info(f"{len(yeniler)} yeni duyuru var, {len(veri['aboneler'])} aboneye gönderiliyor")

    if len(yeniler) > TOPLU_BILDIRIM_SINIRI:
        mesajlar = [f"🔔 {len(yeniler)} yeni duyuru yayınlandı! Görmek için /duyurular yaz."]
    else:
        mesajlar = ["🔔 Yeni duyuru!\n\n" + duyuru_mesaji(d) for d in yeniler]

    for chat_id in veri["aboneler"]:
        for mesaj in mesajlar:
            try:
                await context.bot.send_message(chat_id=chat_id, text=mesaj)
            except Exception:
                logging.exception(f"{chat_id} kişisine mesaj gönderilemedi")


def bekleyen_denemeyi_iptal_et(context: ContextTypes.DEFAULT_TYPE):
    for is_ in context.job_queue.get_jobs_by_name(TEKRAR_DENEME_ISI):
        is_.schedule_removal()


def tekrar_denemeyi_planla(context: ContextTypes.DEFAULT_TYPE):
    context.job_queue.run_once(
        duyurulari_guncelle,
        when=TEKRAR_DENEME_DAKIKA * 60,
        name=TEKRAR_DENEME_ISI,
    )
    logging.info(f"{TEKRAR_DENEME_DAKIKA} dakika sonra tekrar denenecek")


async def duyurulari_guncelle(context: ContextTypes.DEFAULT_TYPE):
    # 4 saatlik güncelleme ile tekrar denemesi üst üste binmesin
    bekleyen_denemeyi_iptal_et(context)

    logging.info("Duyurular indiriliyor...")
    try:
        tum_duyurular = await asyncio.to_thread(duyurulari_getir)
    except Exception:
        logging.exception("Duyurular güncellenemedi")
        tekrar_denemeyi_planla(context)
        return

    if len(tum_duyurular) < 100:
        logging.warning(f"Şüpheli cevap: sadece {len(tum_duyurular)} duyuru geldi, güncelleme atlandı")
        tekrar_denemeyi_planla(context)
        return

    context.bot_data["duyurular"] = tum_duyurular
    context.bot_data["son_guncelleme"] = datetime.now()
    logging.info(f"Duyurular güncellendi: {len(tum_duyurular)} adet")

    await yeni_duyurulari_bildir(context, tum_duyurular)


async def start_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Merhaba! Ben KOU Kampüs Asistanı 🎓\n\n" + YARDIM_MESAJI)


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

    son_guncelleme = context.bot_data["son_guncelleme"].strftime("%d.%m.%Y %H:%M")
    parcalar = [
        f"Güncel duyurular ({len(guncel)} adet):",
        *(duyuru_mesaji(d) for d in guncel),
        f"🕒 Son güncelleme: {son_guncelleme}",
    ]
    for mesaj in mesajlara_bol(parcalar):
        await update.message.reply_text(mesaj)


async def takvim_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(yaklasan_etkinlikler_mesaji(TAKVIM))


async def abone_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id in veri["aboneler"]:
        await update.message.reply_text("Zaten abonesin ✅")
        return

    veri["aboneler"].append(chat_id)
    kaydet(veri)
    await update.message.reply_text(
        "Abone oldun 🔔 Yeni bir duyuru çıkınca sana haber vereceğim.\n"
        "Vazgeçersen /iptal yazman yeterli."
    )


async def iptal_komutu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in veri["aboneler"]:
        await update.message.reply_text("Zaten abone değilsin.")
        return

    veri["aboneler"].remove(chat_id)
    kaydet(veri)
    await update.message.reply_text("Bildirimler kapatıldı. Tekrar açmak için /abone yaz.")


async def mesaj_isle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tur = soru_turunu_bul(update.message.text)
    if tur is None:
        await update.message.reply_text("Bunu anlayamadım 🤔\n\n" + YARDIM_MESAJI)
        return
    await update.message.reply_text(cevap_olustur(TAKVIM, tur))


async def hata_isle(update: object, context: ContextTypes.DEFAULT_TYPE):
    logging.error("Beklenmeyen bir hata oluştu", exc_info=context.error)


def main():
    if not TOKEN:
        print("HATA: .env dosyasında TELEGRAM_TOKEN bulunamadı.")
        return

    veri.update(yukle())
    logging.info(f"Veritabanı: {veritabani_adi()}, {len(veri['aboneler'])} abone yüklendi")

    app = (
    Application.builder()
    .token(TOKEN)
    .connect_timeout(20)
    .read_timeout(20)
    .write_timeout(20)
    .pool_timeout(20)
    .build()
)
    app.add_handler(CommandHandler("start", start_komutu))
    app.add_handler(CommandHandler("duyurular", duyurular_komutu))
    app.add_handler(CommandHandler("takvim", takvim_komutu))
    app.add_handler(CommandHandler("abone", abone_komutu))
    app.add_handler(CommandHandler("iptal", iptal_komutu))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mesaj_isle))
    app.add_error_handler(hata_isle)

    app.job_queue.run_repeating(
        duyurulari_guncelle,
        interval=GUNCELLEME_ARALIGI_SAAT * 60 * 60,
        first=5,
    )

    print("Bot çalışıyor... Durdurmak için terminalde Ctrl+C'ye bas.")
    app.run_polling()


if __name__ == "__main__":
    main()