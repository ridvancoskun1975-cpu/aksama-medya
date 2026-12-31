"""Magazin reeli: haftada bir, cumartesi 20:30 (Rıdvan 21 Ara 2026 14:4x: "normal düzene geçiş önerini kabul ediyorum." — magazin reeli ve
öneri gönderileri otomatik, önce prova). İş akışı: .github/workflows/magazin.yml.

Haftalık özel tarif (bolum.json'da "tarif") üç yerde görünür: Reels sekmesi, profildeki ana ızgara, hikâye. Rıdvan 27 Ara 2026: "Sadece Reels
bana biraz kötü bir fikir gibi geldi. Hikayelerde de paylaşılsa iyi olur." · "Aslında haftalık özel tarifler için bu kural hep geçerli olması
lazım." (21 Ara 13:50 çerçeve kararı 2 A'nın "ana ızgaraya girmez" kısmının yerine). Tanıtım ve site filmleri ("tur" tanitim, site) yalnız
Reels sekmesinde kalır (23 Kas kararı). Hikâye kopyasını aksama-bot/uretim/magazin.py yazar (<video>-hikaye-1.mp4 …; 60 sn'yi aşan video iki
parça); önce reel, sonra hikâye. Hikâye çıkmazsa hikaye-kaldi/<tarih> etiketi yazılır: iş yeniden başlatılınca yalnız hikâye gider.

  python3 paylas/magazin.py gerek                       tarih, kip ve saat uygun mu, magazin/<tarih> etiketi var mı
  python3 paylas/magazin.py bak <tarih> <bölüm>         o gün için onaylı bölüm var mı (aksama-bot/magazin/<tarih>)
  python3 paylas/magazin.py hazir <tarih> <bölüm> <takım> <video>   önceden çizilmiş takım onaylı içerikle aynıysa yerine koyar
  python3 paylas/magazin.py paylas <tarih> <bölüm> <video>   Instagram'a reel (kip prova: yüklenir, paylaşılmaz)

Video önceden çizilir, aksama-bot'un hazir/<tarih> dalında durur (uretim/hazir_video.py; Rıdvan 28 Ara 2026: "A", 3 ay ellemeden otomatik
paylaşım). Takım yoksa, bozuksa ya da onaylı içerikten sonra değişmişse eski yol: iş sırasında aksama-bot/uretim/magazin.py ile üretilir ve
onaylı karelerle karşılaştırılır (--denetle). Müzik lisansı yalnız Meta
ürünlerini kapsar: video açık adrese konmaz, eser olarak saklanmaz, doğrudan yüklenir (paylas/reel.py gonder).
Onay: aksama-bot/magazin/<tarih>/paylasim.json; karelerin, ses kayıtlarının ve açıklamanın özeti onaydakiyle aynı olmalı.
Sesi olmayan bölüm paylaşılmaz (Rıdvan 25 Ara 2026 20:22: "Ama bunların sesli olması gerekiyor.").
Kilitler: magazin/<tarih> etiketi + Instagram'da aynı gün aynı ilk satırlı reel. Bölümü olmayan gün iş yeşil biter.
"""
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paylas as P  # noqa: E402
import hikaye as H  # noqa: E402
import reel as R  # noqa: E402

HIKAYE_DENEME = 25 * 60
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
        if R.etiket_var(f"magazin/{tarih}") and not R.etiket_var(f"hikaye-kaldi/{tarih}"):
            R.ozet(f"{tarih} magazin reeli zaten paylaşılmış.")
            return R.cikti("gerek", "hayir")
        P.fren_denetle()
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
    return {"aciklama": metin, "saat": dt.time.fromisoformat(b.get("saat") or "20:30"), "ozel_tarif": bool(b.get("tarif"))}


def hikaye_parcalari(video):
    """Hikâye parçalarının tam boy adları, sırayla (hazır takımda uzun parçanın tam boyu olmayabilir, yalnız küçükleri vardır)."""
    desen = re.compile(re.escape(video.stem) + r"-hikaye-([0-9])(-\d+)?\.mp4")
    sira = {m[1] for y in video.parent.iterdir() if (m := desen.fullmatch(y.name))}
    return [video.with_name(f"{video.stem}-hikaye-{n}.mp4") for n in sorted(sira)]


def hikaye_koy(tarih_yazi, video, kip):
    """Reelin hikâye kopyaları sırayla. Müzik lisansı yüzünden açık adrese konmaz, reel gibi doğrudan yüklenir. Meta'nın sayfasında hikâye için
    açıklama ve YZ etiketi alanı yok: YZ notu kopyanın üstünde yazar (aksama-bot/uretim/magazin.py)."""
    parcalar = hikaye_parcalari(video)
    if not parcalar:
        raise P.Dur("Hikâye kopyası yok.")
    son = P.zaman() + HIKAYE_DENEME
    for i, yol in enumerate(parcalar, 1):
        etiket, sira = f"hikaye/magazin-{tarih_yazi}/{i}", f"{i}/{len(parcalar)}"
        if kip == "yayin" and H.etiket_var(etiket):
            continue
        kap, boy = R.video_kabi({"media_type": "STORIES", "upload_type": "resumable"}, yol, son, "hikâye")
        if kip != "yayin":
            R.ozet(f"Prova tamam: hikâye {sira} Instagram'a yüklendi ({boy}) ve hazır, **paylaşılmadı**.")
            continue
        try:
            r = P.graph("POST", f"{P.IG_ID}/media_publish", {"creation_id": kap}, zaman_asimi=120)
        except P.GraphHatasi as h:
            # Gitmiş olabilir: iki kez çıkmasın diye kendiliğinden yeniden denenmez.
            raise P.Dur(f"Hikâye {sira} paylaşılamadı ya da belirsiz ({h.kisa()}); yeniden başlatmadan önce Instagram'a bakılmalı.")
        if not H.etiket_yaz(etiket, f"Hikâye paylaşıldı: {r.get('id')}"):
            raise P.Dur(f"Hikâye {sira} paylaşıldı ama etiketi yazılamadı; yeniden başlatmadan önce etiket elle yazılmalı.")
        R.ozet(f"**Hikâye {sira} paylaşıldı** {P.simdi():%H:%M}.")


def bak():
    d = oku(sys.argv[3])
    if d is None:
        R.ozet(f"{sys.argv[2]}: magazin bölümü yok.")
    R.cikti("var", "evet" if d else "hayir")


TAKIM_ADI = re.compile(r"reel(-hikaye-[0-9])?(-(720|648|540))?\.mp4")


def dosya_ozeti(yol):
    return hashlib.sha256(yol.read_bytes()).hexdigest()


def takim_sorunu(klasor, takim):
    """Önceden çizilmiş takım bu onaylı bölümden mi ve dosyaları sağlam mı? Döner: sorun yazısı ya da None (sorunsuz)."""
    try:
        h = json.loads((takim / "hazir.json").read_text(encoding="utf-8"))
        p = json.loads((klasor / "paylasim.json").read_text(encoding="utf-8"))
        b = json.loads((klasor / "bolum.json").read_text(encoding="utf-8"))
        if h["ozet"] != p["onay"]["ozet"] or h["bolum"] != dosya_ozeti(klasor / "bolum.json"):
            return "takım çizildikten sonra bölüm değişmiş"
        adlar = list(h["dosyalar"])
        if not all(TAKIM_ADI.fullmatch(a) for a in adlar):
            return "beklenmeyen dosya adı"
        if not any(not a.startswith("reel-hikaye") for a in adlar) or (b.get("tarif") and not any(a.startswith("reel-hikaye-1") for a in adlar)):
            return "reel ya da hikâye kopyası eksik"
        for a in adlar:
            if dosya_ozeti(takim / a) != h["dosyalar"][a]["sha256"]:
                return f"{a} bozuk"
    except (OSError, ValueError, KeyError, TypeError) as e:
        return f"okunamadı ({type(e).__name__})"
    return None


def hazir():
    """Hazır takımı videonun yerine koyar (çıktı hazir=evet). Sorun olursa iş düşmez: hazir=hayir, video eskisi gibi iş sırasında çizilir."""
    klasor, takim, video = pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4]), pathlib.Path(sys.argv[5])
    sorun = takim_sorunu(klasor, takim)
    if sorun:
        P.uyari(f"Hazır video kullanılamadı: {sorun}. Video şimdi çizilecek.")
        return R.cikti("hazir", "hayir")
    h = json.loads((takim / "hazir.json").read_text(encoding="utf-8"))
    video.parent.mkdir(parents=True, exist_ok=True)
    for a in h["dosyalar"]:
        shutil.copy(takim / a, video.parent / a.replace("reel", video.stem, 1))
    video.with_suffix(".json").write_text(json.dumps({"muzik": h.get("muzik")}, ensure_ascii=False), encoding="utf-8")
    shutil.copy(takim / "hazir.json", video.parent / "hazir.json")          # reel.boylar: yalnız var olan boylar denenir
    R.ozet(f"Hazır video kullanılıyor ({len(h['dosyalar'])} dosya).")
    R.cikti("hazir", "evet")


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
        P.fren_denetle()
    if not d["ozel_tarif"]:
        return R.gonder(tarih_yazi, tarih, d["aciklama"], video, kip, onek="magazin", kapak_ms=0)
    try:
        R.gonder(tarih_yazi, tarih, d["aciklama"], video, kip, onek="magazin", kapak_ms=0, izgara=True)
    except P.Bitti as e:          # reel önceden çıkmış: hikâyesi eksikse tamamlanır
        R.ozet(str(e))
    try:
        hikaye_koy(tarih_yazi, video, kip)
    except P.Dur:
        if kip == "yayin":
            H.etiket_yaz(f"hikaye-kaldi/{tarih_yazi}", "Reel çıktı, hikâye tamamlanmadı")
        raise


def calistir(adim):
    try:
        {"gerek": gerek, "bak": bak, "hazir": hazir, "paylas": paylas}[adim]()
    except P.Bitti as e:
        R.ozet(f"Yapılacak iş yok: {e}")
    except P.Dur as e:
        print(f"::error::{e}", flush=True)
        R.ozet(f"**Durdu:** {e}")
        sys.exit(1)


if __name__ == "__main__":
    calistir(sys.argv[1])
