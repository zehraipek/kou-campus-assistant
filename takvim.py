import json
import re
from datetime import date
from pathlib import Path

TAKVIM_KLASORU = Path(__file__).parent / "takvimler"

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

ANAHTAR_KELIMELER = {
    "vize": ["vize", "ara sınav", "arasınav", "ara sinav", "midterm"],
    "final": ["final", "yarıyıl sonu", "dönem sonu sınav"],
    "but": ["büt", "bütünleme"],
    "mazeret": ["mazeret"],
    "tek_ders": ["tek ders"],
    "kayit": ["kayıt", "kayit", "ders seçimi", "derse yazılma"],
    "baslangic": ["başlıyor", "başlangıç", "açılıyor"],
    "bitis": ["bitiyor", "bitiş", "kapanıyor"],
}


def takvimi_yukle(universite_kodu="kou"):
    with open(TAKVIM_KLASORU / f"{universite_kodu}.json", encoding="utf-8") as f:
        return json.load(f)


def turkce_kucuk(metin):
    return metin.replace("İ", "i").replace("I", "ı").lower()


def soru_turunu_bul(mesaj):
    m = turkce_kucuk(mesaj)
    # "bütün" kelimesi "büt" ile karışmasın ("bütünleme" korunur)
    m = re.sub(r"bütün(?!leme)", "", m)
    for tur, kelimeler in ANAHTAR_KELIMELER.items():
        if any(kelime in m for kelime in kelimeler):
            if tur in ("vize", "final", "but") and ("sonuç" in m or "sonuc" in m or "not" in m):
                return tur + "_sonuc"
            return tur
    return None


def tarih_yaz(iso_tarih):
    d = date.fromisoformat(iso_tarih)
    return f"{d.day} {AYLAR[d.month - 1]} {d.year}"


def aralik_yaz(e):
    if e["baslangic"] == e["bitis"]:
        return tarih_yaz(e["baslangic"])
    return f"{tarih_yaz(e['baslangic'])} – {tarih_yaz(e['bitis'])}"


def yaklasanlar(takvim, bugun):
    liste = [e for e in takvim["etkinlikler"] if date.fromisoformat(e["bitis"]) >= bugun]
    liste.sort(key=lambda e: e["baslangic"])
    return liste


def cevap_olustur(takvim, tur, bugun=None):
    bugun = bugun or date.today()
    adaylar = [e for e in yaklasanlar(takvim, bugun) if e["tur"] == tur]
    if not adaylar:
        return "Bu takvimde bununla ilgili yaklaşan bir tarih bulamadım."
    e = adaylar[0]

    baslangic = date.fromisoformat(e["baslangic"])
    bitis = date.fromisoformat(e["bitis"])
    kalan = (baslangic - bugun).days
    tek_gun = baslangic == bitis

    if baslangic <= bugun <= bitis:
        durum = "Bugün! ⏰" if tek_gun else "Şu an devam ediyor."
    elif tek_gun:
        durum = f"{kalan} gün kaldı."
    else:
        durum = f"Başlamasına {kalan} gün var."

    mesaj = f"📅 {e['donem']} dönemi – {e['ad']}\n{aralik_yaz(e)}\n{durum}"
    if "aciklama" in e:
        mesaj += f"\nℹ️ {e['aciklama']}"
    mesaj += f"\n\nKaynak: {takvim['takvim_adi']}\n{takvim['not']}"
    return mesaj


def yaklasan_etkinlikler_mesaji(takvim, adet=5, bugun=None):
    bugun = bugun or date.today()
    satirlar = [f"📌 {e['ad']} ({e['donem']})\n{aralik_yaz(e)}" for e in yaklasanlar(takvim, bugun)[:adet]]
    if not satirlar:
        return "Bu takvimde yaklaşan bir tarih kalmadı."
    return "📅 Yaklaşan tarihler:\n\n" + "\n\n".join(satirlar) + f"\n\nKaynak: {takvim['takvim_adi']}"


if __name__ == "__main__":
    takvim = takvimi_yukle()
    for soru in ["Vizeler ne zaman?", "büt sonuçları ne zaman açıklanır", "hava nasıl"]:
        tur = soru_turunu_bul(soru)
        print("Soru:", soru, "→ tür:", tur)
        if tur:
            print(cevap_olustur(takvim, tur))
        print("-" * 40)
    print(yaklasan_etkinlikler_mesaji(takvim))