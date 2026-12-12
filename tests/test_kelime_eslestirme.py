import pytest

from takvim import soru_turunu_bul


@pytest.mark.parametrize("soru, beklenen", [
    ("Vizeler ne zaman?", "vize"),
    ("Ara sınavlar ne zaman?", "vize"),
    ("Finaller ne zaman başlıyor?", "final"),
    ("Büt ne zaman?", "but"),
    ("Bütünleme sınavları ne zaman?", "but"),
])
def test_sinav_sorulari(soru, beklenen):
    assert soru_turunu_bul(soru) == beklenen


@pytest.mark.parametrize("soru, beklenen", [
    ("Vize sonuçları ne zaman?", "vize_sonuc"),
    ("Final sonuçları ne zaman açıklanıyor?", "final_sonuc"),
    ("Final notları ne zaman?", "final_sonuc"),
    ("Büt sonuçları ne zaman?", "but_sonuc"),
    ("Bütünleme sonuçları ne zaman?", "but_sonuc"),
])
def test_sonuc_sorulari(soru, beklenen):
    assert soru_turunu_bul(soru) == beklenen


@pytest.mark.parametrize("soru, beklenen", [
    ("Bütün dersler ne zaman başlıyor?", "baslangic"),
    ("Bütün vizeler ne zaman?", "vize"),
    ("Bütün bütünleme sınavları ne zaman?", "but"),
])
def test_butun_kelimesi_butunleme_sanilmaz(soru, beklenen):
    assert soru_turunu_bul(soru) == beklenen


@pytest.mark.parametrize("soru, beklenen", [
    ("VİZELER NE ZAMAN?", "vize"),
    ("FİNAL SONUÇLARI", "final_sonuc"),
    ("ARA SINAV NE ZAMAN?", "vize"),
])
def test_buyuk_turkce_harfler(soru, beklenen):
    assert soru_turunu_bul(soru) == beklenen


@pytest.mark.parametrize("soru", ["Hava nasıl?", "Merhaba", "Bütün gün uyudum", ""])
def test_anlasilmayan_soru(soru):
    assert soru_turunu_bul(soru) is None
