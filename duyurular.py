import requests
from datetime import datetime, timedelta

API_ADRESI = "https://api.kocaeli.edu.tr/api/Announcement/GetAll?TranslationCode=2"
UNIVERSITE_KODU = "1000"
GUN_SAYISI = 60

def duyurulari_getir():
    cevap = requests.get(API_ADRESI, headers={"Code": UNIVERSITE_KODU}, timeout=60)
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

tum_duyurular = duyurulari_getir()
guncel = guncel_duyurulari_sec(tum_duyurular, 60)

print("Güncel duyuru sayısı:", len(guncel))
for d in guncel:
    print(d["startDate"][:10], "-", d["title"])