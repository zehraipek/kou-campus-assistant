import json

import pytest

import depo
from gecis import aktar


@pytest.fixture
def eski_dosya(tmp_path):
    dosya = tmp_path / "eski_veri.json"
    dosya.write_text(json.dumps({"aboneler": [1, 2], "gorulen_idler": ["a", "b"]}), encoding="utf-8")
    return dosya


def test_eski_veri_aktarilir_ve_dosya_degismez(eski_dosya):
    onceki_icerik = eski_dosya.read_bytes()

    assert aktar(eski_dosya) is True

    veri = depo.yukle()
    assert sorted(veri["aboneler"]) == [1, 2]
    assert sorted(veri["gorulen_idler"]) == ["a", "b"]
    assert eski_dosya.read_bytes() == onceki_icerik


def test_ikinci_gecis_ayrilan_aboneyi_geri_eklemez(eski_dosya):
    aktar(eski_dosya)
    depo.kaydet({"aboneler": [2], "gorulen_idler": ["a", "b"]})  # 1 numaralı abone ayrıldı

    assert aktar(eski_dosya) is False
    assert depo.yukle()["aboneler"] == [2]


def test_botun_kaydettigi_duyurular_gecisten_sonra_da_durur(eski_dosya):
    depo.kaydet({"aboneler": [], "gorulen_idler": ["b", "c"]})

    assert aktar(eski_dosya) is True
    assert sorted(depo.yukle()["gorulen_idler"]) == ["a", "b", "c"]


def test_eski_dosya_yoksa(tmp_path):
    assert aktar(tmp_path / "yok.json") is False
