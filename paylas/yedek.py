"""Yedek başlatıcı ve nabız (Rıdvan 28 Ara 2026: "A" = 3 ay ellemeden otomatik paylaşım; "Biz günlük gümüşte ya da bazı sitelerde nabız
kontrolü ya da ping gibi bir şeyler yapıyorduk. Hesaplarımız hareketsizlikten kapanmasın diye."). İş akışı: .github/workflows/yedek.yml.

Asıl başlatıcı Google'dır. Bu iş yalnız bakar:
  bak     sabah 08:46–10:50: günün gönderisi çıkmadıysa ve süren iş yoksa Paylaşım işini başlatır.
          akşam 20:36–21:40: o günün videosu ya da öneri gönderisi çıkmadıysa Magazin işini başlatır.
          Google hiç başlatmadıysa bu iş kırmızı biter: GitHub e-posta atar (Google durmuş olabilir, haberi o atamaz).
  nabiz   depoda NABIZ_GUN gündür kayıt yoksa nabiz.txt'ye küçük bir kayıt yazar; hareketsizlikten kapatılmış iş akışını geri açar.
          Rıdvan'ın ya da Claude'un bilerek kapattığı (disabled_manually) iş akışına dokunmaz, yalnız söyler.
  deneme  hiçbir şey paylaşmaz: freni okur, Paylaşım işini "kontrol" kipinde başlatır (başlatma yetkisi çalışıyor mu).

GitHub'ın saati bu depoda 22–27 Ara 2026'da her gün 6,5–7,7 saat geç çalıştı (09:05 yedeği 15:49–16:50 arasında başladı, 11:00 sınırından
sonra). Bu yüzden yedek.yml gece boyunca her saat başlatılmak ister; hangisi pencereye düşerse o bakar, öbürleri birkaç saniyede çıkar.
Acil fren (ayar.json ELLE_DONEM) çekiliyse hiçbir şey başlatılmaz. Açık depo: günlüğe anahtar, menü ve açıklama yazılmaz.
"""
import base64
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paylas as P  # noqa: E402
import hikaye as H  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
DEPO = "ridvancoskun1975-cpu/aksama-medya"
GH_TOKEN = os.environ.get("GH_TOKEN", "")
# (en erken gelen beklesin, bakma saati, son): Google 08:15–08:45 ve 20:20–20:36 arasında başlatır; ondan önce bakılmaz.
# Ölçüm (29–31 Ara 2026): sabah üç günün üçünde de pencereye bir çalışma düştü (10:22, 09:48, 09:47). Akşam ikide bir: 30 Aralık'ın çalışmaları
# 18:18 ve 19:05'te geldi, 19:30 sınırından erken olduğu için çıktı. Bu yüzden akşam 17:30'dan sonra gelen, o akşam paylaşım varsa bekler.
SABAH = (dt.time(7, 30), dt.time(8, 46), dt.time(10, 50))
AKSAM = (dt.time(17, 30), dt.time(20, 36), dt.time(21, 40))
EN_COK_DUSEN = 3            # iş bugün bu kadar kez düştüyse yeniden başlatılmaz (Instagram'a boşuna yüklenilmez)
NABIZ_GUN = 20              # GitHub sınırı 60 gün
NABIZ_YASAK = (dt.time(8, 0), dt.time(11, 0))      # sabah paylaşımı sürerken main'e kayıt yazılmaz
NABIZ_DOSYA = "nabiz.txt"
BIZIM = {"paylas.yml", "magazin.yml", "yedek.yml"}


def gh(yontem, yol, govde=None):
    """GitHub API (bu depo). Döner: (durum kodu, cevap). Ağ hatasında ve 5xx'te 3 kez dener."""
    son = (0, {"message": "ulaşılamadı"})
    for i in range(3):
        istek = urllib.request.Request(f"{P.GITHUB_API}/repos/{DEPO}/{yol}", method=yontem,
                                       data=json.dumps(govde).encode() if govde is not None else None,
                                       headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json",
                                                "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "aksama-medya-yedek"})
        try:
            with urllib.request.urlopen(istek, timeout=30) as r:
                metin = r.read()
                return r.status, json.loads(metin) if metin else {}
        except urllib.error.HTTPError as e:
            son = (e.code, {"message": str(e.reason)})
            if e.code < 500 and e.code != 429:
                return son
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            son = (0, {"message": str(e)[:120]})
        P.uyu(5)
    return son


def isler(akis, bas, adlar):
    """akis'in `bas`tan sonra açılan, başlığında `adlar`dan biri geçen işleri (deneme ve kontrol işleri sayılmaz)."""
    t = bas.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    kod, c = gh("GET", f"actions/workflows/{akis}/runs?per_page=50&created={urllib.parse.quote('>=' + t)}")
    if kod != 200:
        raise P.Dur(f"İşler okunamadı (HTTP {kod}).")
    return [r for r in c.get("workflow_runs", []) if any(a in (r.get("display_title") or "") for a in adlar)]


def baslat(akis, girdiler):
    kod, c = gh("POST", f"actions/workflows/{akis}/dispatches", {"ref": "main", "inputs": girdiler})
    if kod not in (200, 204):
        raise P.Dur(f"{akis} başlatılamadı (HTTP {kod}: {c.get('message', '')}).")


def karar(ad, akis, girdiler, liste, ne):
    """Süren ya da başarılı iş varsa dokunmaz; yoksa başlatır."""
    if any(r.get("status") != "completed" for r in liste):
        return P.ozet(f"{ad}: iş sürüyor; dokunulmadı.")
    if any(r.get("conclusion") == "success" for r in liste):
        return P.ozet(f"{ad}: iş başarılı bitmiş; dokunulmadı.")
    if len(liste) >= EN_COK_DUSEN:
        return P.uyari(f"{ad}: iş bugün {len(liste)} kez düştü; yeniden başlatılmadı.")
    baslat(akis, girdiler)
    if liste:
        return P.uyari(f"{ad}: iş düşmüştü, yeniden başlatıldı.")
    # Kırmızı biter ki GitHub e-posta atsın: Google durduysa haberi Google atamaz.
    raise P.Dur(f"{ad}: Google {ne} başlatmadı, yedek başlattı. Google'daki \"Akşama dış tetik\" durmuş olabilir; Claude'a "
                "\"dış tetik çalışmadı\" yaz.")


def gun_bas(an, saat):
    return dt.datetime.combine(an.date(), saat, P.IST)


def sabah(an):
    gun = an.date().isoformat()
    if H.etiket_var(f"paylasildi/{gun}"):
        return P.ozet(f"{gun}: günün gönderisi çıkmış.")
    liste = isler("paylas.yml", gun_bas(an, dt.time(7, 30)), ("· sabah · otomatik", "· sabah · yayin"))
    karar("Sabah gönderisi", "paylas.yml", {"kip": "otomatik", "zaman": "sabah"}, liste, "bu sabah paylaşım işini")


def aksam_bos(an):
    """Bu akşam başlatılacak bir şey yoksa nedenini yazar, True döner (boşuna beklenmesin)."""
    gun = an.date().isoformat()
    ayar = P.ayar_oku() or {}
    if ayar.get("MAGAZIN_ACIK") is False:
        P.ozet("Akşam paylaşımları ayarda kapalı (MAGAZIN_ACIK).")
        return True
    video = P.gh_oku(f"magazin/{gun}/paylasim.json") is not None and not H.etiket_var(f"magazin/{gun}")
    oneri = (KOK / "ek" / f"{gun}-oneri" / "ek.json").is_file() and not H.etiket_var(f"ek/{gun}-oneri")
    if not video and not oneri:
        P.ozet(f"{gun}: bu akşam bekleyen paylaşım yok.")
        return True
    return False


def aksam(an):
    if aksam_bos(an):
        return None
    liste = isler("magazin.yml", gun_bas(an, dt.time(20, 0)), ("Magazin · yayin",))
    karar("Akşam paylaşımı", "magazin.yml", {"kip": "yayin"}, liste, "bu akşam video işini")


def bak():
    an = P.simdi()
    for (gel, bakis, son), is_ in ((SABAH, sabah), (AKSAM, aksam)):
        if not gel <= an.time() < son:
            continue
        if (os.environ.get("KIP_AYARI") or "").strip() != "yayin":
            return P.ozet("PAYLASIM_KIPI yayin değil; yedek bir şey başlatmaz.")
        if an.time() < bakis:
            try:
                if is_ is aksam and aksam_bos(an):
                    return None
            except P.Dur as e:          # okunamadıysa vazgeçilmez, bakma saatinde yeniden denenir
                P.uyari(f"Ön bakış olmadı, bakma saati beklenecek: {e}")
            P.uyu((gun_bas(an, bakis) - an).total_seconds())
            an = P.simdi()
        P.fren_denetle()
        return is_(an)
    P.ozet(f"Saat {an:%H:%M}: bakma saati değil.")


def nabiz(esik=NABIZ_GUN):
    kod, c = gh("GET", "actions/workflows?per_page=100")
    if kod == 200:
        for w in c.get("workflows", []):
            ad = (w.get("path") or "").rsplit("/", 1)[-1]
            if ad not in BIZIM or w.get("state") == "active":
                continue
            if w.get("state") == "disabled_inactivity":
                k, _ = gh("PUT", f"actions/workflows/{w['id']}/enable")
                P.uyari(f"Nabız: {ad} hareketsizlikten kapanmıştı; " + ("yeniden açıldı." if k == 204 else f"açılamadı (HTTP {k})."))
            else:
                P.uyari(f"Nabız: {ad} kapalı ({w.get('state')}); bilerek kapatılmış olabilir, dokunulmadı.")
    else:
        P.uyari(f"Nabız: iş akışları okunamadı (HTTP {kod}).")
    kod, c = gh("GET", "commits?sha=main&per_page=1")
    if kod != 200 or not c:
        raise P.Dur(f"Nabız: son kayıt okunamadı (HTTP {kod}).")
    son = dt.datetime.strptime(c[0]["commit"]["committer"]["date"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    an = P.simdi()
    yas = (an - son).days
    if yas < esik:
        return P.bilgi(f"Nabız iyi: son kayıt {yas} gün önce (sınır 60).")
    if NABIZ_YASAK[0] <= an.time() < NABIZ_YASAK[1]:
        return P.bilgi("Nabız: sabah paylaşımı saatinde kayıt yazılmaz; sonraki çalışmada.")
    kod, c = gh("GET", f"contents/{NABIZ_DOSYA}?ref=main")
    if kod not in (200, 404):
        raise P.Dur(f"Nabız: {NABIZ_DOSYA} okunamadı (HTTP {kod}).")
    metin = (f"Son nabız: {an:%Y-%m-%d %H:%M} (İstanbul)\n\nBu dosyayı paylas/yedek.py yazar. Açık depoda 60 gün kayıt olmazsa GitHub "
             "saati olan iş akışlarını kapatır; depo sessiz kalınca buraya küçük bir kayıt düşer.\n")
    govde = {"message": "Nabız: depo hareketsiz kalmasın [skip ci]", "branch": "main",
             "content": base64.b64encode(metin.encode("utf-8")).decode(),
             "committer": {"name": "aksama-paylasim", "email": "aksama-paylasim@users.noreply.github.com"}}
    if kod == 200:
        govde["sha"] = c["sha"]
    k, c = gh("PUT", f"contents/{NABIZ_DOSYA}", govde)
    if k not in (200, 201):
        raise P.Dur(f"Nabız yazılamadı (HTTP {k}: {c.get('message', '')}).")
    P.ozet(f"Nabız yazıldı (önceki kayıt {yas} gün önceydi).")


def deneme():
    an = P.simdi()
    if P.YASAK[0] <= an.time() < P.YASAK[1]:
        raise P.Bitti("08:00–09:20 arasında deneme yapılmaz.")
    a = P.ayar_oku()
    if a is None:
        raise P.Dur("Acil fren okunamadı (BOT_OKUMA ya da ayar.json).")
    P.ozet("Acil fren: " + ("ÇEKİLİ" if a.get("ELLE_DONEM") is True else "çekili değil") + " (ayar.json okundu).")
    P.ozet(f"PAYLASIM_KIPI yayin mi: {'evet' if (os.environ.get('KIP_AYARI') or '').strip() == 'yayin' else 'hayır'}.")
    baslat("paylas.yml", {"kip": "kontrol", "zaman": "sabah"})
    P.ozet("Başlatma yetkisi çalışıyor: Paylaşım işi kontrol kipinde başlatıldı (hiçbir şey paylaşılmaz).")


def calistir(adim):
    try:
        if adim == "nabiz":
            nabiz(int(os.environ.get("NABIZ_GIRDI") or NABIZ_GUN))
        else:
            {"bak": bak, "deneme": deneme}[adim]()
    except P.Bitti as e:
        P.ozet(f"Yapılacak iş yok: {e}")
    except P.Dur as e:
        print(f"::error::{e}", flush=True)
        P.ozet(f"**Durdu:** {e}")
        sys.exit(1)


if __name__ == "__main__":
    calistir(sys.argv[1])
