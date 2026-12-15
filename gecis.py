"""Tek seferlik geçiş: yerel verileri DATABASE_URL'deki veritabanına (ör. Heroku PostgreSQL) aktarır.

Kaynak: veri.db varsa o, yoksa eski veri.json. Kaynak dosyalara dokunulmaz.
Bot kapalıyken, DATABASE_URL ayarlıyken çalıştır: python gecis.py
"""
import json
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from depo import TABLOLAR, kaydet, yukle

KLASOR = Path(__file__).parent
KAYNAK_DB = KLASOR / "veri.db"
KAYNAK_JSON = KLASOR / "veri.json"


def _db_oku(dosya):
    # Salt okunur açıyoruz: kaynak veritabanı hiçbir şekilde değişmesin
    baglanti = sqlite3.connect(Path(dosya).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return {
            anahtar: [satir[0] for satir in baglanti.execute(f"SELECT {sutun} FROM {tablo}")]
            for anahtar, (tablo, sutun, _tur) in TABLOLAR.items()
        }
    finally:
        baglanti.close()


def _json_oku(dosya):
    with open(dosya, encoding="utf-8") as f:
        eski = json.load(f)
    return {"aboneler": eski["aboneler"], "gorulen_idler": eski["gorulen_idler"]}


def aktar(kaynak_db=KAYNAK_DB, kaynak_json=KAYNAK_JSON):
    """Aktarım yapıldıysa True, yapılmadıysa False döner. Kaynak dosyalara dokunmaz."""
    if not os.getenv("DATABASE_URL"):
        print("HATA: DATABASE_URL ayarlı değil. Hedef veritabanının adresini DATABASE_URL olarak ayarla.")
        return False

    if Path(kaynak_db).exists():
        kaynak, eski = kaynak_db, _db_oku(kaynak_db)
    elif Path(kaynak_json).exists():
        kaynak, eski = kaynak_json, _json_oku(kaynak_json)
    else:
        print("veri.db ve veri.json bulunamadı, aktarılacak bir şey yok.")
        return False
    print("Kaynak:", Path(kaynak).name)

    mevcut = yukle()
    if mevcut["aboneler"]:
        print("Hedef veritabanında zaten abone var, geçiş daha önce yapılmış olabilir. Hiçbir şey değiştirilmedi.")
        return False

    kaydet({
        "aboneler": eski["aboneler"],
        "gorulen_idler": set(mevcut["gorulen_idler"]) | set(eski["gorulen_idler"]),
    })
    print(f"Aktarıldı: {len(eski['aboneler'])} abone, {len(eski['gorulen_idler'])} görülen duyuru.")
    print(f"{Path(kaynak).name} silinmedi, yedek olarak duruyor.")
    return True


if __name__ == "__main__":
    load_dotenv()
    aktar()
