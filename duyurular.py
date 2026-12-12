import requests
from datetime import datetime, timedelta

API_ADRESI = "https://api.kocaeli.edu.tr/api/Announcement/GetAll?TranslationCode=2"
UNIVERSITE_KODU = "1000"


def duyurulari_getir():
    cevap = requests.get(API_ADRESI, headers={"Code": UNIVERSITE_KODU}, timeout=60)
    cevap.raise_for_status()
    veri = cevap.json()
    return veri["data"]


def guncel_duyurulari_sec(duyurular, gun_sayisi):
    simdi = datetime.now()
    sinir = simdi - timedelta(days=gun_sayisi)
    guncel = []
    for eleman in duyurular:
        d = eleman["announcement"]
        baslangic = datetime.fromisoformat(d["startDate"])
        bitis = datetime.fromisoformat(d["endDate"])
        if sinir <= baslangic <= simdi <= bitis:
            guncel.append(d)
    return guncel


if __name__ == "__main__":
    tum_duyurular = duyurulari_getir()
    guncel = guncel_duyurulari_sec(tum_duyurular, 60)
    print("Güncel duyuru sayısı:", len(guncel))
    for d in guncel:
        print(d["startDate"][:10], "-", d["title"])