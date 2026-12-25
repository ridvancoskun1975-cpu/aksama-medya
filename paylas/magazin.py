"""Magazin reeli: haftada bir, cumartesi 20:30; ana ızgaraya girmez (Rıdvan 21 Ara 2026 13:50 çerçeve kararı 2 A; 14:4x: "normal düzene
geçiş önerini kabul ediyorum." — magazin reeli ve öneri gönderileri otomatik, önce prova). İş akışı: .github/workflows/magazin.yml.

  python3 paylas/magazin.py gerek                       tarih, kip ve saat uygun mu, magazin/<tarih> etiketi var mı
  python3 paylas/magazin.py bak <tarih> <bölüm>         o gün için onaylı bölüm var mı (aksama-bot/magazin/<tarih>)
  python3 paylas/magazin.py paylas <tarih> <bölüm> <video>   Instagram'a reel (kip prova: yüklenir, paylaşılmaz)

Video iş sırasında aksama-bot/uretim/magazin.py ile üretilir ve onaylı karelerle karşılaştırılır (--denetle). Müzik lisansı yalnız Meta
ürünlerini kapsar: video açık adrese konmaz, eser olarak saklanmaz, doğrudan yüklenir (paylas/reel.py gonder).
Onay: aksama-bot/magazin/<tarih>/paylasim.json; karelerin, ses kayıtlarının ve açıklamanın özeti onaydakiyle aynı olmalı.
Sesi olmayan bölüm paylaşılmaz (Rıdvan 25 Ara 2026 20:22: "Ama bunların sesli olması gerekiyor.").
Kilitler: magazin/<tarih> etiketi + Instagram'da aynı gün aynı ilk satırlı reel. Bölümü olmayan gün iş yeşil biter.
"""
import datetime as dt
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paylas as P  # noqa: E402
import reel as R  # noqa: E402

ARALIK = (dt.time(20, 0), dt.time(22, 0))   # yayın yalnız bu saatlerde (üretim ~5 dk; paylaşım bölümün saatini bekler)


def gerek():
    kip = (os.environ.get("KIP") or "prova").strip()
    if kip not in ("prova", "yayin"):
        raise P.Dur(f"Bilinmeyen kip: {kip}")
    an = P.simdi()
    tarih = (os.environ.get("TARIH_GIRDI") or "").strip() or an.date().isoformat()
    try:
        dt.date.fromisoformat(tarih)
    except ValueError:
        raise P.Dur("Tarih YYYY-AA-GG olmalı.")
    R.cikti("tarih", tarih)
    R.cikti("kip", kip)
    if R.YASAK[0] <= an.time() < R.YASAK[1]:
        R.ozet("08:00–09:20 arasında çalışmaz (09:00 paylaşımı korunur).")
        return R.cikti("gerek", "hayir")
    if kip == "yayin":
        if tarih != an.date().isoformat():
            raise P.Dur("Yalnız bugünün bölümü paylaşılır; başka tarih yalnız prova içindir.")
        if not ARALIK[0] <= an.time() < ARALIK[1]:
            R.ozet(f"Saat {an:%H:%M}: magazin reeli yalnız {ARALIK[0]:%H:%M}–{ARALIK[1]:%H:%M} arasında paylaşılır.")
            return R.cikti("gerek", "hayir")
        if R.etiket_var(f"magazin/{tarih}"):
            R.ozet(f"{tarih} magazin reeli zaten paylaşılmış.")
            return R.cikti("gerek", "hayir")
    R.cikti("gerek", "evet")


def oku(klasor):
    """Onaylı bölüm; sorun varsa P.Dur, klasör yoksa None."""
    klasor = pathlib.Path(klasor)
    if not (klasor / "bolum.json").is_file():
        return None
    b = json.loads((klasor / "bolum.json").read_text(encoding="utf-8"))
    p = json.loads((klasor / "paylasim.json").read_text(encoding="utf-8")) if (klasor / "paylasim.json").is_file() else {}
    kareler, acik, onay = p.get("kareler") or [], p.get("aciklama") or "", p.get("onay") or {}
    sesler = p.get("ses") or []
    sorun = []
    if b.get("tarih") != klasor.name:
        sorun.append("bölümün tarihi klasör adıyla aynı değil")
    if not kareler or not acik or any(not (klasor / x).is_file() for x in [*kareler, *sesler, acik]):
        raise P.Dur(f"magazin/{klasor.name}: kare, ses ya da açıklama dosyası yok")
    if not sesler or len(sesler) != len(kareler):
        sorun.append("her sahnenin ses kaydı olmalı; sessiz reel paylaşılmaz")
    ozet_simdi = P.icerik_ozeti(klasor, kareler + sesler, acik)
    if not onay.get("soz") or onay.get("ozet") != ozet_simdi or p.get("ozet") != ozet_simdi:
        sorun.append("onay yok ya da kareler/açıklama onaydan sonra değişmiş")
    metin = (klasor / acik).read_text(encoding="utf-8").strip()
    if len(metin) > P.ACIKLAMA_EN_COK:
        sorun.append(f"açıklama {len(metin)} harf (en çok {P.ACIKLAMA_EN_COK})")
    if P.etiket_sayisi(metin) > P.ETIKET_EN_COK:
        sorun.append(f"açıklamada {P.etiket_sayisi(metin)} etiket (en çok {P.ETIKET_EN_COK})")
    if P.YZ_SATIRI not in metin:
        sorun.append("YZ satırı yok")
    if sorun:
        raise P.Dur(f"magazin/{klasor.name}: " + "; ".join(sorun))
    return {"aciklama": metin, "saat": dt.time.fromisoformat(b.get("saat") or "20:30")}


def bak():
    d = oku(sys.argv[3])
    if d is None:
        R.ozet(f"{sys.argv[2]}: magazin bölümü yok.")
    R.cikti("var", "evet" if d else "hayir")


def paylas():
    tarih_yazi, klasor, video = sys.argv[2], pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
    kip = (os.environ.get("KIP") or "prova").strip()
    if not P.TOKEN:
        raise P.Dur("IG_TOKEN yok.")
    d = oku(klasor)
    if d is None:
        raise P.Dur("Bölüm yok.")
    tarih, an = dt.date.fromisoformat(tarih_yazi), P.simdi()
    if kip == "yayin":
        if tarih != an.date():
            raise P.Dur("Yalnız bugünün bölümü paylaşılır.")
        bekle = (dt.datetime.combine(tarih, d["saat"], R.IST) - an).total_seconds()
        if bekle > 45 * 60:
            raise P.Dur(f"Paylaşım saati {d['saat']:%H:%M}; iş çok erken başlamış.")
        if bekle > 0:
            P.uyu(bekle)
        if P.simdi().time() >= ARALIK[1]:
            raise P.Dur(f"{ARALIK[1]:%H:%M} geçti; magazin reeli bugün paylaşılmadı.")
    R.gonder(tarih_yazi, tarih, d["aciklama"], video, kip, onek="magazin", kapak_ms=0)


def calistir(adim):
    try:
        {"gerek": gerek, "bak": bak, "paylas": paylas}[adim]()
    except P.Bitti as e:
        R.ozet(f"Yapılacak iş yok: {e}")
    except P.Dur as e:
        print(f"::error::{e}", flush=True)
        R.ozet(f"**Durdu:** {e}")
        sys.exit(1)


if __name__ == "__main__":
    calistir(sys.argv[1])
