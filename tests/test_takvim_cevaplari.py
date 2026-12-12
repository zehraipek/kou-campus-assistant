from datetime import date

import pytest

from takvim import cevap_olustur


@pytest.fixture
def takvim():
    """Küçük, sahte takvim: kou.json her yıl değişse de testler bozulmaz."""

    def etkinlik(tur, donem, baslangic, bitis):
        return {"tur": tur, "ad": tur, "donem": donem, "baslangic": baslangic, "bitis": bitis}

    return {
        "takvim_adi": "Deneme Takvimi",
        "not": "Deneme notu",
        "etkinlikler": [
            etkinlik("vize", "Güz", "2030-11-10", "2030-11-20"),
            etkinlik("vize_sonuc", "Güz", "2030-11-25", "2030-11-25"),
            etkinlik("vize", "Bahar", "2031-04-01", "2031-04-10"),
        ],
    }


@pytest.mark.parametrize("bugun, donem", [
    (date(2030, 10, 1), "Güz"),     # güz vizesinden önce
    (date(2030, 11, 20), "Güz"),    # güz vizesinin son günü
    (date(2030, 11, 21), "Bahar"),  # güz vizesi dün bitti
])
def test_dogru_donem_gelir(takvim, bugun, donem):
    assert f"{donem} dönemi" in cevap_olustur(takvim, "vize", bugun)


def test_tarih_araligi_turkce_yazilir(takvim):
    cevap = cevap_olustur(takvim, "vize", date(2030, 11, 1))
    assert "10 Kasım 2030 – 20 Kasım 2030" in cevap


def test_gun_kaldi_tek_gunluk(takvim):
    cevap = cevap_olustur(takvim, "vize_sonuc", date(2030, 11, 20))
    assert "\n5 gün kaldı." in cevap


def test_gun_kaldi_cok_gunluk(takvim):
    cevap = cevap_olustur(takvim, "vize", date(2030, 11, 9))
    assert "Başlamasına 1 gün var." in cevap


@pytest.mark.parametrize("gun", [10, 15, 20])  # ilk gün, ortası, son gün
def test_devam_ediyor(takvim, gun):
    assert "Şu an devam ediyor." in cevap_olustur(takvim, "vize", date(2030, 11, gun))


def test_tek_gunluk_etkinlik_bugunse(takvim):
    assert "Bugün!" in cevap_olustur(takvim, "vize_sonuc", date(2030, 11, 25))


def test_yaklasan_tarih_yoksa(takvim):
    cevap = cevap_olustur(takvim, "vize", date(2031, 4, 11))
    assert cevap == "Bu takvimde bununla ilgili yaklaşan bir tarih bulamadım."
