import json
import sqlite3
from contextlib import contextmanager

import pytest

import depo
from gecis import aktar


@pytest.fixture(autouse=True)
def hedef(monkeypatch):
    """DATABASE_URL ayarlı görünür; ama veriler PostgreSQL yerine geçici bir SQLite dosyasına yazılır."""
    monkeypatch.setenv("DATABASE_URL", "postgres://test")
    gercek_baglan = depo._baglan

    @contextmanager
    def sqlite_hedef():
        with monkeypatch.context() as m:
            m.delenv("DATABASE_URL", raising=False)
            with gercek_baglan() as b:
                yield b

    monkeypatch.setattr(depo, "_baglan", sqlite_hedef)


@pytest.fixture
def eski_json(tmp_path):
    dosya = tmp_path / "eski_veri.json"
    dosya.write_text(json.dumps({"aboneler": [1, 2], "gorulen_idler": ["a", "b"]}), encoding="utf-8")
    return dosya


@pytest.fixture
def eski_db(tmp_path):
    dosya = tmp_path / "kaynak.db"
    baglanti = sqlite3.connect(dosya)
    baglanti.execute("CREATE TABLE aboneler (chat_id BIGINT PRIMARY KEY)")
    baglanti.execute("CREATE TABLE gorulen_duyurular (duyuru_id TEXT PRIMARY KEY)")
    baglanti.executemany("INSERT INTO aboneler VALUES (?)", [(3,), (4,), (5,)])
    baglanti.executemany("INSERT INTO gorulen_duyurular VALUES (?)", [("x",), ("y",)])
    baglanti.commit()
    baglanti.close()
    return dosya


def test_eski_json_aktarilir_ve_dosya_degismez(tmp_path, eski_json):
    onceki_icerik = eski_json.read_bytes()

    assert aktar(tmp_path / "yok.db", eski_json) is True

    veri = depo.yukle()
    assert sorted(veri["aboneler"]) == [1, 2]
    assert sorted(veri["gorulen_idler"]) == ["a", "b"]
    assert eski_json.read_bytes() == onceki_icerik


def test_veri_db_varsa_json_yerine_o_kullanilir_ve_dosya_degismez(eski_db, eski_json):
    onceki_icerik = eski_db.read_bytes()

    assert aktar(eski_db, eski_json) is True

    veri = depo.yukle()
    assert sorted(veri["aboneler"]) == [3, 4, 5]
    assert sorted(veri["gorulen_idler"]) == ["x", "y"]
    assert eski_db.read_bytes() == onceki_icerik


def test_database_url_yoksa_hicbir_sey_yapilmaz(monkeypatch, eski_db, eski_json):
    monkeypatch.delenv("DATABASE_URL")

    assert aktar(eski_db, eski_json) is False
    assert depo.yukle() == {"aboneler": [], "gorulen_idler": []}


def test_ikinci_gecis_ayrilan_aboneyi_geri_eklemez(tmp_path, eski_json):
    aktar(tmp_path / "yok.db", eski_json)
    depo.kaydet({"aboneler": [2], "gorulen_idler": ["a", "b"]})  # 1 numaralı abone ayrıldı

    assert aktar(tmp_path / "yok.db", eski_json) is False
    assert depo.yukle()["aboneler"] == [2]


def test_botun_kaydettigi_duyurular_gecisten_sonra_da_durur(eski_db, eski_json):
    depo.kaydet({"aboneler": [], "gorulen_idler": ["y", "z"]})

    assert aktar(eski_db, eski_json) is True
    assert sorted(depo.yukle()["gorulen_idler"]) == ["x", "y", "z"]


def test_kaynak_dosya_yoksa(tmp_path):
    assert aktar(tmp_path / "yok.db", tmp_path / "yok.json") is False
