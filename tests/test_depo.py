import sqlite3
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

import depo


def test_bos_veritabani():
    assert depo.yukle() == {"aboneler": [], "gorulen_idler": []}


def test_kaydedilen_veri_geri_gelir():
    buyuk_id = 7_000_000_000  # gerçek Telegram numaraları bu kadar büyük olabiliyor
    depo.kaydet({"aboneler": [buyuk_id], "gorulen_idler": ["a-1", "b-2"]})

    veri = depo.yukle()
    assert veri["aboneler"] == [buyuk_id]
    assert sorted(veri["gorulen_idler"]) == ["a-1", "b-2"]


def test_listeden_cikan_veritabanindan_silinir():
    depo.kaydet({"aboneler": [1, 2], "gorulen_idler": ["a", "b"]})
    depo.kaydet({"aboneler": [2], "gorulen_idler": ["b", "c"]})

    veri = depo.yukle()
    assert veri["aboneler"] == [2]
    assert sorted(veri["gorulen_idler"]) == ["b", "c"]


def test_tekrar_eden_deger_bir_kere_kaydedilir():
    depo.kaydet({"aboneler": [1, 1], "gorulen_idler": ["a", "a"]})
    assert depo.yukle() == {"aboneler": [1], "gorulen_idler": ["a"]}


def test_yarim_kalan_kayit_geri_alinir():
    depo.kaydet({"aboneler": [1], "gorulen_idler": ["a"]})

    # Aboneler yazıldıktan sonra duyurularda hata çıkar (object() kaydedilemez)
    with pytest.raises(sqlite3.Error):
        depo.kaydet({"aboneler": [1, 2], "gorulen_idler": ["a", object()]})

    assert depo.yukle() == {"aboneler": [1], "gorulen_idler": ["a"]}


def test_database_url_yoksa_sqlite():
    depo.yukle()
    assert depo.veritabani_adi().startswith("SQLite")
    assert Path(depo.DOSYA).exists()


def test_database_url_varsa_postgresql(monkeypatch):
    class Baglandi(Exception):
        pass

    def sahte_baglan(url, **kwargs):
        raise Baglandi(url)

    monkeypatch.setenv("DATABASE_URL", "postgres://deneme")
    monkeypatch.setattr(psycopg, "connect", sahte_baglan)

    with pytest.raises(Baglandi, match="postgres://deneme"):
        depo.yukle()
    assert depo.veritabani_adi() == "PostgreSQL"
    assert not Path(depo.DOSYA).exists()


@pytest.mark.parametrize("sema", ["postgres", "postgresql"])
def test_heroku_adres_bicimi_kabul_edilir(sema):
    # Heroku DATABASE_URL'i postgres:// ile verebilir; psycopg ikisini de aynı okur (bağlanmadan kontrol)
    ayrintilar = conninfo_to_dict(f"{sema}://kullanici:sifre@sunucu:5432/veritabani")

    assert ayrintilar == {
        "user": "kullanici", "password": "sifre", "host": "sunucu", "port": "5432", "dbname": "veritabani",
    }
