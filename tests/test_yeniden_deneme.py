import asyncio
from types import SimpleNamespace

import pytest

import bot

TAM_LISTE = [{"announcement": {"id": str(i)}} for i in range(150)]
EKSIK_LISTE = TAM_LISTE[:5]


class SahteIs:
    def __init__(self, fonksiyon, when, name):
        self.fonksiyon = fonksiyon
        self.when = when
        self.name = name
        self.silindi = False

    def schedule_removal(self):
        self.silindi = True


class SahteZamanlayici:
    """Gerçekten beklemez, sadece hangi işlerin planlandığını hatırlar."""

    def __init__(self):
        self.isler = []

    def run_once(self, fonksiyon, when, name=None):
        self.isler.append(SahteIs(fonksiyon, when, name))

    def get_jobs_by_name(self, name):
        return [i for i in self.bekleyenler() if i.name == name]

    def bekleyenler(self):
        return [i for i in self.isler if not i.silindi]


@pytest.fixture
def context():
    return SimpleNamespace(bot_data={}, job_queue=SahteZamanlayici())


@pytest.fixture
def guncelle(monkeypatch, context):
    """İndirmenin sonucunu biz belirleriz: bir liste ya da bir hata."""

    def calistir(sonuc):
        def sahte_indirme():
            if isinstance(sonuc, Exception):
                raise sonuc
            return sonuc

        monkeypatch.setattr(bot, "duyurulari_getir", sahte_indirme)
        asyncio.run(bot.duyurulari_guncelle(context))

    return calistir


@pytest.mark.parametrize("sonuc", [TimeoutError("zaman aşımı"), EKSIK_LISTE, []])
def test_basarisizsa_5_dakika_sonraya_deneme_kurulur(context, guncelle, sonuc):
    guncelle(sonuc)

    [deneme] = context.job_queue.bekleyenler()
    assert deneme.when == 5 * 60
    assert deneme.fonksiyon is bot.duyurulari_guncelle
    assert "duyurular" not in context.bot_data


def test_basariliysa_deneme_kurulmaz(context, guncelle):
    guncelle(TAM_LISTE)

    assert context.job_queue.bekleyenler() == []
    assert context.bot_data["duyurular"] == TAM_LISTE


def test_ust_uste_hatada_denemeler_birikmez(context, guncelle):
    for _ in range(3):
        guncelle(TimeoutError())

    assert len(context.job_queue.bekleyenler()) == 1


def test_basarili_olunca_bekleyen_deneme_silinir(context, guncelle):
    guncelle(TimeoutError())
    guncelle(TAM_LISTE)

    assert context.job_queue.bekleyenler() == []


def test_hata_eski_duyurulari_silmez(context, guncelle):
    guncelle(TAM_LISTE)
    guncelle(TimeoutError())

    assert context.bot_data["duyurular"] == TAM_LISTE
