"""Tek seferlik geçiş: eski veri.json'daki bilgileri veritabanına aktarır.

Bot kapalıyken çalıştır: python gecis.py
"""
import json
from pathlib import Path

from dotenv import load_dotenv

from depo import kaydet, veritabani_adi, yukle

ESKI_DOSYA = Path(__file__).parent / "veri.json"


def aktar(eski_dosya=ESKI_DOSYA):
    """Aktarım yapıldıysa True, yapılmadıysa False döner. Eski dosyaya dokunmaz."""
    print("Hedef veritabanı:", veritabani_adi())

    if not Path(eski_dosya).exists():
        print("veri.json bulunamadı, aktarılacak bir şey yok.")
        return False

    mevcut = yukle()
    if mevcut["aboneler"]:
        print("Veritabanında zaten abone var, geçiş daha önce yapılmış olabilir. Hiçbir şey değiştirilmedi.")
        return False

    with open(eski_dosya, encoding="utf-8") as f:
        eski = json.load(f)

    kaydet({
        "aboneler": eski["aboneler"],
        "gorulen_idler": set(mevcut["gorulen_idler"]) | set(eski["gorulen_idler"]),
    })
    print(f"Aktarıldı: {len(eski['aboneler'])} abone, {len(eski['gorulen_idler'])} görülen duyuru.")
    print("veri.json silinmedi, yedek olarak duruyor.")
    return True


if __name__ == "__main__":
    load_dotenv()
    aktar()
