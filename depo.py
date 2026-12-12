import json
import os

DOSYA = "veri.json"


def yukle():
    if not os.path.exists(DOSYA):
        return {"aboneler": [], "gorulen_idler": []}
    with open(DOSYA, "r", encoding="utf-8") as f:
        return json.load(f)


def kaydet(veri):
    with open(DOSYA, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)