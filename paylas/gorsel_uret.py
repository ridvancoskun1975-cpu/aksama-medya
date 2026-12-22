"""Eksik yemek görsellerini üretir (aksama-bot'un verilen dalı; Gemini, ücretli). Instagram'a ve depoya bir şey yazmaz.

Neden burada: anahtar bir kez GitHub gizli değişkenine (GEMINI_API_KEY) konur, sohbete bir daha yapıştırılmaz
(Rıdvan 23 Ara 2026 00:0x: "her seferinde bunu yapmak istemiyorum"). Her çalıştırmadan önce Rıdvan'ın onayı gerekir (ücretli).

Kullanım: python3 paylas/gorsel_uret.py <bot klasörü> <çıktı klasörü>
  Ortam: GEMINI_API_KEY, EN_COK (bu çalıştırmada en çok kaç görsel; boşsa 30, hiçbir zaman 40'tan çok değil).
Görseli olmayan her tarif için tarifteki istem, model ve oranla bir görsel üretilir; var olana dokunulmaz.
Açık depo: günlüğe ve dosya adına yemek adı yazılmaz; dosya adı tarif adının özetidir (kod()).
"""
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

IST = ZoneInfo("Europe/Istanbul")
TAVAN = 40
DENEME = 3
uyu = time.sleep


def simdi():
    return dt.datetime.now(IST)


def kod(ad):
    return hashlib.sha256(ad.encode("utf-8")).hexdigest()[:12]


def eksikler(bot):
    """Görseli olmayan tarifler: [(ad, tarif)], ada göre sıralı."""
    liste = []
    for d in sorted((bot / "tarifler").glob("*.json")):
        t = json.loads(d.read_text(encoding="utf-8"))
        if t.get("gorsel") and t.get("gorsel_istemi") and not (bot / "gorseller" / t["gorsel"]).exists():
            liste.append((d.stem, t))
    return liste


def sinir(deger):
    try:
        n = int(deger or 30)
    except ValueError:
        sys.exit("EN_COK sayı olmalı")
    if n < 1:
        sys.exit("EN_COK en az 1 olmalı")
    return min(n, TAVAN)


def bir_gorsel(uret, t, ham):
    """(oldu mu, hata kodu ya da None). Üreticinin yazdıkları günlüğe geçmez (yemek adı içerebilir)."""
    kayit = io.StringIO()
    hata = None
    try:
        with contextlib.redirect_stdout(kayit):
            uret(t["gorsel_model"], t["gorsel_istemi"], ham, t.get("gorsel_oran", "4:3"))
    except Exception as e:  # ağ kesintisi, beklenmeyen cevap
        hata = type(e).__name__
    if ham.exists() and ham.stat().st_size:
        return True, None
    m = re.search(r"HATA (\d+)", kayit.getvalue())
    return False, m.group(1) if m else hata or "görsel gelmedi"


def calistir(bot, cikti, uret, jpeg_yap, en_cok):
    liste = eksikler(bot)
    is_listesi = liste[:en_cok]
    print(f"Görseli eksik tarif: {len(liste)}; bu çalıştırmada: {len(is_listesi)}")
    cikti.mkdir(parents=True, exist_ok=True)
    olan, olmayan = 0, []
    for sira, (ad, t) in enumerate(is_listesi, 1):
        with tempfile.TemporaryDirectory() as d:
            ham = pathlib.Path(d) / "ham"
            for deneme in range(1, DENEME + 1):
                oldu, hata = bir_gorsel(uret, t, ham)
                if oldu or hata in ("400", "401", "403", "404"):
                    break
                if deneme < DENEME:
                    uyu(15 * deneme)
            if oldu:
                jpeg_yap(ham, cikti / f"{kod(ad)}.jpg")
                olan += 1
                print(f"  {sira}: tamam")
                continue
        olmayan.append(sira)
        print(f"  {sira}: olmadı ({hata})")
        if hata in ("401", "403", "404"):
            print("::error::Gemini anahtarı ya da modeli kabul etmedi; kalanlar denenmedi.")
            break
        if len(olmayan) >= 3 and not olan:
            print("::error::İlk üç görsel de üretilemedi; boşa harcamamak için durduruldu.")
            break
    print(f"Üretilen: {olan} / {len(is_listesi)}")
    return olan, len(is_listesi)


def main():
    bot, cikti = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    if dt.time(8, 0) <= simdi().time() <= dt.time(9, 20):
        sys.exit("08:00–09:20 arasında çalışmaz (günün paylaşımı).")
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY yok: Settings → Secrets and variables → Actions → New repository secret.")
    en_cok = sinir(os.environ.get("EN_COK"))
    sys.path.insert(0, str(bot / "araclar"))
    import gorsel_toplu as g
    olan, istenen = calistir(bot, cikti, g.gorsel.uret, g.jpeg_yap, en_cok)
    sys.exit(0 if olan == istenen else 1)


if __name__ == "__main__":
    main()
