"""Aboneleri ve görülen duyuruları veritabanında saklar.

DATABASE_URL ortam değişkeni varsa PostgreSQL, yoksa yerel SQLite (veri.db) kullanılır.
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import psycopg

DOSYA = str(Path(__file__).parent / "veri.db")

# Veri sözlüğündeki her anahtar için: (tablo, sütun, sütun türü)
# chat_id normal INTEGER'a sığmayabildiği için BIGINT
TABLOLAR = {
    "aboneler": ("aboneler", "chat_id", "BIGINT"),
    "gorulen_idler": ("gorulen_duyurular", "duyuru_id", "TEXT"),
}


def veritabani_adi():
    return "PostgreSQL" if os.getenv("DATABASE_URL") else "SQLite (veri.db)"


@contextmanager
def _baglan():
    """(bağlantı, parametre işareti) verir. Hata olursa hiçbir değişiklik kaydedilmez."""
    url = os.getenv("DATABASE_URL")
    if url:
        baglanti, isaret = psycopg.connect(url, connect_timeout=10), "%s"
    else:
        baglanti, isaret = sqlite3.connect(DOSYA), "?"

    try:
        for tablo, sutun, tur in TABLOLAR.values():
            baglanti.execute(f"CREATE TABLE IF NOT EXISTS {tablo} ({sutun} {tur} PRIMARY KEY)")
        yield baglanti, isaret
        baglanti.commit()
    except BaseException:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


def _oku(baglanti, tablo, sutun):
    return [satir[0] for satir in baglanti.execute(f"SELECT {sutun} FROM {tablo}").fetchall()]


def yukle():
    with _baglan() as (baglanti, _):
        return {
            anahtar: _oku(baglanti, tablo, sutun)
            for anahtar, (tablo, sutun, _tur) in TABLOLAR.items()
        }


def kaydet(veri):
    """Veritabanını verilen sözlükle aynı hale getirir; sadece farkları yazar."""
    with _baglan() as (baglanti, isaret):
        imlec = baglanti.cursor()
        for anahtar, (tablo, sutun, _tur) in TABLOLAR.items():
            eski = set(_oku(baglanti, tablo, sutun))
            yeni = set(veri[anahtar])
            silinecek = [(deger,) for deger in eski - yeni]
            eklenecek = [(deger,) for deger in yeni - eski]
            if silinecek:
                imlec.executemany(f"DELETE FROM {tablo} WHERE {sutun} = {isaret}", silinecek)
            if eklenecek:
                imlec.executemany(f"INSERT INTO {tablo} ({sutun}) VALUES ({isaret})", eklenecek)
