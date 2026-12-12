import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import bot


def test_veritabani_hatasi_bildirimi_engellemez(monkeypatch):
    def bozuk_kaydet(veri):
        raise ConnectionError("veritabanı kapalı")

    monkeypatch.setattr(bot, "kaydet", bozuk_kaydet)
    bot.veri.update(aboneler=[42], gorulen_idler=["eski"])
    duyurular = [
        {"announcement": {"id": id_, "title": f"{id_} duyuru", "startDate": "2030-01-01T00:00:00"}}
        for id_ in ("eski", "yeni")
    ]
    gonder = AsyncMock()
    context = SimpleNamespace(bot=SimpleNamespace(send_message=gonder))

    asyncio.run(bot.yeni_duyurulari_bildir(context, duyurular))

    gonder.assert_awaited_once()
    assert gonder.await_args.kwargs["chat_id"] == 42
    assert "yeni duyuru" in gonder.await_args.kwargs["text"]
