import asyncio
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import bot


def test_kisa_liste_tek_mesaj():
    assert bot.mesajlara_bol(["a", "b"], sinir=10) == ["a\n\nb"]


def test_tam_sinirdaki_mesaj_bolunmez():
    # "aaaa" + iki satır sonu + "bbbb" = 10 karakter
    assert bot.mesajlara_bol(["aaaa", "bbbb"], sinir=10) == ["aaaa\n\nbbbb"]


def test_siniri_asinca_iki_parcanin_arasindan_bolunur():
    assert bot.mesajlara_bol(["aaaa", "bbbb"], sinir=9) == ["aaaa", "bbbb"]


def test_bos_liste():
    assert bot.mesajlara_bol([]) == []


def test_duyurular_komutu_hicbir_duyuruyu_kaybetmez():
    simdi = datetime.now()
    basliklar = [f"Duyuru {i}: " + "x" * 100 for i in range(100)]
    duyurular = [
        {"announcement": {
            "id": i,
            "title": baslik,
            "startDate": (simdi - timedelta(days=1)).isoformat(),
            "endDate": (simdi + timedelta(days=10)).isoformat(),
        }}
        for i, baslik in enumerate(basliklar)
    ]
    # Telegram yerine, kendisine gönderilen mesajları hatırlayan sahte nesne
    cevapla = AsyncMock()
    update = SimpleNamespace(message=SimpleNamespace(reply_text=cevapla))
    context = SimpleNamespace(bot_data={"duyurular": duyurular, "son_guncelleme": simdi})

    asyncio.run(bot.duyurular_komutu(update, context))

    mesajlar = [cagri.args[0] for cagri in cevapla.await_args_list]
    assert len(mesajlar) > 1
    assert all(len(mesaj) <= 4096 for mesaj in mesajlar)
    for baslik in basliklar:
        assert sum(mesaj.count(baslik) for mesaj in mesajlar) == 1
    assert "Son güncelleme" in mesajlar[-1]
