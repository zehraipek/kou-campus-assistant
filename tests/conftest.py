"""Bütün testlerde ortak olan hazırlıklar. pytest bu dosyayı kendiliğinden okur."""
import socket

import pytest

import bot
import depo


@pytest.fixture(autouse=True)
def guvenli_ortam(monkeypatch, tmp_path):
    """Her testte otomatik çalışır: interneti kapatır, gerçek veri.json'u korur."""

    def baglanti_yasak(*args, **kwargs):
        pytest.fail("Test internete bağlanmaya çalıştı!")

    # Her bağlantı (Telegram dahil) önce sunucunun adresini sorar, o adımı engelliyoruz
    monkeypatch.setattr(socket, "getaddrinfo", baglanti_yasak)
    monkeypatch.setattr(socket, "create_connection", baglanti_yasak)

    monkeypatch.setattr(depo, "DOSYA", str(tmp_path / "veri.json"))
    monkeypatch.setattr(bot, "veri", {"aboneler": [], "gorulen_idler": []})
