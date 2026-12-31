"""paylas/magazin.py ve akşam eki denemeleri (Graph API, git ve saat sahte).  python3 paylas/test_magazin.py"""
import contextlib
import datetime as dt
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paylas as P  # noqa: E402
import hikaye as H  # noqa: E402
import reel as R  # noqa: E402
import ek as E  # noqa: E402
import magazin as M  # noqa: E402
from test_reel import Sahte as ReelSahte  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
GUN = "2027-01-02"
METIN = f"Türkiye 2026'da bu tarifleri merak etti.\n\n{P.YZ_SATIRI}\n{P.TELIF_SATIRI}\n\n#yemektarifleri #akşamanevar\n"
JPEG = next((KOK / "ek" / "2026-11-tanitim" / "kareler").glob("*.jpg")).read_bytes()


class Sahte(ReelSahte):
    def reel_kaydi(self, mid="m1"):
        return {"id": mid, "caption": METIN, "media_type": "VIDEO", "media_product_type": "REELS", "timestamp": f"{GUN}T17:31:00+0000"}


class Temel(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        self.s = s = Sahte()
        self.etiketler = {f"paylasildi/{GUN}"}
        self.an = dt.datetime(2027, 1, 2, 20, 26, tzinfo=R.IST)
        self.eski = [(m, a, getattr(m, a)) for m, a in ((P, "graph"), (P, "uyu"), (P, "zaman"), (P, "simdi"), (P, "TOKEN"), (P, "uyari"), (P, "ayar_oku"), (R, "ham_yukle"),
                                                       (R, "etiket_yaz"), (R, "etiket_var"), (R, "cikti"), (H, "etiket_var"), (H, "etiket_yaz"), (E, "KOK"))]
        self.addCleanup(lambda: [setattr(*x) for x in self.eski])
        P.graph, P.simdi, P.zaman, P.TOKEN, P.uyari = s.graph, lambda: self.an, lambda: s.saat, "x", lambda m: None

        self.ayar = {"ELLE_DONEM": False}
        P.ayar_oku = lambda: self.ayar

        def uyu(sn):
            s.saat += sn
            self.an += dt.timedelta(seconds=sn)
        P.uyu = uyu
        R.ham_yukle = s.ham_yukle
        R.etiket_yaz = lambda tarih, mesaj, onek="reel": self.etiketler.add(f"{onek}/{tarih}") or True
        R.etiket_var = H.etiket_var = lambda ad: ad in self.etiketler
        H.etiket_yaz = lambda ad, m: self.etiketler.add(ad) or True
        self.cik = {}
        R.cikti = lambda ad, deger: self.cik.__setitem__(ad, deger)
        for k in ("TARIH_GIRDI", "YZ_ETIKETI"):
            os.environ.pop(k, None)
        os.environ["KIP"] = "yayin"
        self.klasor = self.d / "magazin" / GUN
        self.bolum()

    def bolum(self, onayli=True, saat="20:30", metin=METIN, ses=("ses/01.m4a",), **ek):
        shutil.rmtree(self.klasor, ignore_errors=True)
        (self.klasor / "kareler").mkdir(parents=True)
        (self.klasor / "kareler" / "01-acilis.jpg").write_bytes(JPEG)
        (self.klasor / "ses").mkdir()
        for y in ses:
            (self.klasor / y).write_bytes(b"ses")
        (self.klasor / "aciklama.txt").write_text(metin, encoding="utf-8")
        (self.klasor / "bolum.json").write_text(json.dumps({"tarih": GUN, "saat": saat, **ek}), encoding="utf-8")
        oz = P.icerik_ozeti(self.klasor, ["kareler/01-acilis.jpg", *ses], "aciklama.txt")
        (self.klasor / "paylasim.json").write_text(json.dumps({"kareler": ["kareler/01-acilis.jpg"], "ses": list(ses), "aciklama": "aciklama.txt", "ozet": oz,
                                                               "onay": {"soz": "uygun", "ozet": oz} if onayli else None}), encoding="utf-8")
        self.video = self.d / "reel.mp4"
        self.video.write_bytes(b"video")
        self.video.with_suffix(".json").write_text(json.dumps({"muzik": "Terrace In Paris"}), encoding="utf-8")

    def calis(self, adim="paylas"):
        sys.argv = ["magazin.py", adim, GUN, str(self.klasor), str(self.video)]
        kod, c = 0, io.StringIO()
        with contextlib.redirect_stdout(c):
            try:
                M.calistir(adim)
            except SystemExit as e:
                kod = e.code
        return kod, c.getvalue()


class Magazin(Temel):
    def test_paylasir_saatini_bekler_ve_etiket_yazar(self):
        kod, _ = self.calis()
        self.assertEqual(kod, 0)
        self.assertEqual(len(self.s.yayinlar()), 1)
        self.assertGreaterEqual(self.an.time(), dt.time(20, 30))
        self.assertIn(f"magazin/{GUN}", self.etiketler)
        self.assertNotIn(f"reel/{GUN}", self.etiketler)
        prm = self.s.kaplar()[0][2]
        self.assertEqual((prm["media_type"], prm["share_to_feed"], prm["thumb_offset"], prm["audio_name"]), ("REELS", "false", "0", "Terrace In Paris"))
        self.assertEqual(prm["caption"], METIN.strip())

    def test_prova_paylasmaz_beklemez(self):
        os.environ["KIP"] = "prova"
        bas = self.an
        kod, c = self.calis()
        self.assertEqual((kod, self.s.yayinlar()), (0, []))
        self.assertIn("paylaşılmadı", c)
        self.assertLess(self.an - bas, dt.timedelta(minutes=2))
        self.assertNotIn(f"magazin/{GUN}", self.etiketler)

    def test_onaysiz_bolum_gitmez(self):
        self.bolum(onayli=False)
        self.assertEqual((self.calis()[0], self.s.istekler), (1, []))

    def test_onaydan_sonra_degisen_aciklama_gitmez(self):
        (self.klasor / "aciklama.txt").write_text(METIN + "ek", encoding="utf-8")
        self.assertEqual((self.calis()[0], self.s.istekler), (1, []))

    def test_instagramda_varsa_ikinci_kez_gitmez(self):
        self.s.medya.append(self.s.reel_kaydi("m0"))
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual(self.s.yayinlar(), [])
        self.assertIn(f"magazin/{GUN}", self.etiketler)

    def test_belirsiz_hatada_iki_kez_gitmez(self):
        self.s.yayin_hatalari = ["gitti"]
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual(len(self.s.yayinlar()), 1)

    def test_baska_gun_ve_cok_erken_yayin_yok(self):
        self.an = dt.datetime(2027, 1, 3, 20, 26, tzinfo=R.IST)
        self.assertEqual(self.calis()[0], 1)
        self.an = dt.datetime(2027, 1, 2, 15, 0, tzinfo=R.IST)
        self.assertEqual(self.calis()[0], 1)
        self.assertEqual(self.s.yayinlar(), [])

    def test_bak(self):
        self.calis("bak")
        self.assertEqual(self.cik["var"], "evet")
        shutil.rmtree(self.klasor)
        self.assertEqual(self.calis("bak")[0], 0)
        self.assertEqual(self.cik["var"], "hayir")

    def test_gerek_saat_etiket_ve_tarih(self):
        self.calis("gerek")
        self.assertEqual((self.cik["gerek"], self.cik["tarih"]), ("evet", GUN))
        self.an = self.an.replace(hour=22, minute=5)
        self.calis("gerek")
        self.assertEqual(self.cik["gerek"], "hayir")
        self.an = self.an.replace(hour=20, minute=25)
        self.etiketler.add(f"magazin/{GUN}")
        self.calis("gerek")
        self.assertEqual(self.cik["gerek"], "hayir")
        os.environ["TARIH_GIRDI"] = "2027-01-09"
        self.assertEqual(self.calis("gerek")[0], 1)
        os.environ["KIP"] = "prova"
        self.calis("gerek")
        self.assertEqual((self.cik["gerek"], self.cik["tarih"]), ("evet", "2027-01-09"))
        self.an = self.an.replace(hour=8, minute=30)
        self.calis("gerek")
        self.assertEqual(self.cik["gerek"], "hayir")

    def test_acil_fren_her_adimda_durdurur(self):
        self.ayar["ELLE_DONEM"] = True
        self.assertEqual(self.calis("gerek")[0], 0)
        self.assertNotIn("gerek", self.cik)                       # çıktı yok: sonraki adımlar çalışmaz
        kod, c = self.calis()
        self.assertEqual((kod, self.s.yayinlar()), (0, []))
        self.assertIn("Acil fren", c)
        self.assertNotIn(f"magazin/{GUN}", self.etiketler)

    def test_acil_fren_beklerken_cekilirse_de_durdurur(self):
        eski = P.uyu

        def uyu(sn):
            eski(sn)
            self.ayar["ELLE_DONEM"] = True
        P.uyu = uyu
        self.assertEqual((self.calis()[0], self.s.yayinlar()), (0, []))

    def test_sessiz_reel_paylasilmaz(self):
        self.bolum(ses=())
        self.assertEqual((self.calis()[0], self.s.istekler), (1, []))

    def test_onaydan_sonra_degisen_ses_gitmez(self):
        (self.klasor / "ses" / "01.m4a").write_bytes(b"baska")
        self.assertEqual((self.calis()[0], self.s.istekler), (1, []))

    def test_ses_isi_saatsiz_ve_yazmaz(self):
        t = (KOK / ".github" / "workflows" / "ses.yml").read_text(encoding="utf-8")
        self.assertNotRegex(t, r"(?m)^\s*schedule:")
        self.assertNotIn("contents: write", t)
        self.assertNotIn("IG_TOKEN", t)

    def test_is_akisi_saatsiz_ve_varsayilan_prova(self):
        t = (KOK / ".github" / "workflows" / "magazin.yml").read_text(encoding="utf-8")
        self.assertNotRegex(t, r"(?m)^\s*schedule:")
        self.assertRegex(t, r"(?m)^\s*if: (false && )?github\.repository == ")
        self.assertIn("            tarifler\n", t)      # video malzeme ve adımları tariften okur
        self.assertNotIn("upload-artifact", t)
        self.assertTrue(re.search(r"default: prova", t))


class OzelTarif(Temel):
    """Rıdvan 27 Ara 2026: "Hikayelerde de paylaşılsa iyi olur." · "Aslında haftalık özel tarifler için bu kural hep geçerli olması lazım." """

    def setUp(self):
        super().setUp()
        self.bolum(tarif="kuymak")
        self.hikaye(1)

    def hikaye(self, n):
        for i in range(1, n + 1):
            self.d.joinpath(f"reel-hikaye-{i}.mp4").write_bytes(b"hikaye%d" % i)

    def turler(self):
        return [k[2]["media_type"] for k in self.s.kaplar()]

    def test_izgarada_ve_hikayede_cikar(self):
        kod, _ = self.calis()
        self.assertEqual((kod, self.turler(), len(self.s.yayinlar())), (0, ["REELS", "STORIES"], 2))
        reel, hik = (k[2] for k in self.s.kaplar())
        self.assertEqual(reel["share_to_feed"], "true")
        self.assertEqual(hik, {"media_type": "STORIES", "upload_type": "resumable"})
        self.assertTrue({f"magazin/{GUN}", f"hikaye/magazin-{GUN}/1"} <= self.etiketler)
        self.assertNotIn(f"hikaye-kaldi/{GUN}", self.etiketler)

    def test_iki_parca_sirayla(self):
        self.hikaye(2)
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual((self.turler(), len(self.s.yayinlar())), (["REELS", "STORIES", "STORIES"], 3))

    def test_tanitim_filmi_yalniz_reelste(self):
        self.bolum(tur="tanitim")
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual((self.turler(), self.s.kaplar()[0][2]["share_to_feed"]), (["REELS"], "false"))

    def test_prova_ikisini_de_paylasmaz(self):
        os.environ["KIP"] = "prova"
        kod, c = self.calis()
        self.assertEqual((kod, self.turler(), self.s.yayinlar()), (0, ["REELS", "STORIES"], []))
        self.assertIn("hikâye 1/1", c)
        self.assertEqual(self.etiketler, {f"paylasildi/{GUN}"})

    def test_hikaye_cikmazsa_reel_durur_yeniden_baslayinca_yalniz_hikaye_gider(self):
        (self.d / "reel-hikaye-1.mp4").unlink()
        self.assertEqual(self.calis()[0], 1)
        self.assertEqual(len(self.s.yayinlar()), 1)
        self.assertIn(f"hikaye-kaldi/{GUN}", self.etiketler)
        self.calis("gerek")
        self.assertEqual(self.cik["gerek"], "evet")
        self.s.medya = [self.s.reel_kaydi()]
        self.hikaye(1)
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual((self.turler(), len(self.s.yayinlar())), (["REELS", "STORIES"], 2))
        self.assertEqual(self.calis()[0], 0)          # üçüncü kez: hiçbiri yeniden gitmez
        self.assertEqual(len(self.s.yayinlar()), 2)


class HazirVideo(Temel):
    """Önceden çizilmiş takım (aksama-bot hazir/<tarih> dalı): onaylı içerikle aynıysa kullanılır, değilse iş düşmez, video eskisi gibi çizilir."""
    DOSYALAR = ("reel-720.mp4", "reel-648.mp4", "reel-540.mp4", "reel-hikaye-1.mp4", "reel-hikaye-1-720.mp4", "reel-hikaye-2-720.mp4")

    def setUp(self):
        super().setUp()
        self.bolum(tarif="kuymak")
        self.video.unlink()
        self.video.with_suffix(".json").unlink()
        self.kur()

    def kur(self, dosyalar=DOSYALAR, **ek):
        self.takim = self.d / "takim"
        shutil.rmtree(self.takim, ignore_errors=True)
        self.takim.mkdir()
        for a in dosyalar:
            (self.takim / a).write_bytes(a.encode())
        p = json.loads((self.klasor / "paylasim.json").read_text(encoding="utf-8"))
        h = {"tarih": GUN, "ozet": p["ozet"], "bolum": M.dosya_ozeti(self.klasor / "bolum.json"), "muzik": "Terrace In Paris",
             "dosyalar": {a: {"sha256": M.dosya_ozeti(self.takim / a)} for a in dosyalar}, **ek}
        (self.takim / "hazir.json").write_text(json.dumps(h), encoding="utf-8")

    def hazirla(self):
        sys.argv = ["magazin.py", "hazir", GUN, str(self.klasor), str(self.takim), str(self.video)]
        c = io.StringIO()
        with contextlib.redirect_stdout(c):
            M.calistir("hazir")
        return self.cik["hazir"]

    def test_takim_ffmpegsiz_paylasilir(self):
        eski = R.subprocess.run
        self.addCleanup(setattr, R.subprocess, "run", eski)

        def yasak(*a, **k):
            raise AssertionError("ffmpeg çağrılmamalı")
        self.assertEqual(self.hazirla(), "evet")
        R.subprocess.run = yasak
        yuklenen = []
        asil = R.ham_yukle
        R.ham_yukle = lambda adres, veri, b: yuklenen.append(veri) or asil(adres, veri, b)
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual(yuklenen, [b"reel-720.mp4", b"reel-hikaye-1.mp4", b"reel-hikaye-2-720.mp4"])          # her birinin en iyi boyu
        self.assertEqual(self.s.kaplar()[0][2]["audio_name"], "Terrace In Paris")
        self.assertEqual(len(self.s.yayinlar()), 3)

    def test_en_iyi_boy_iki_kez_denenir_sonra_kucugune_iner(self):
        self.hazirla()
        yuklenen = []

        def yukle(adres, veri, b):
            yuklenen.append(veri)
            if veri in (b"reel-720.mp4", b"reel-648.mp4") or (veri == b"reel-hikaye-1.mp4" and yuklenen.count(veri) == 1):
                h = P.GraphHatasi(400, {"error": {"message": "işlenemedi", "is_transient": True}})
                h.islenemedi = True
                raise h
            return {"success": True}
        R.ham_yukle = yukle
        kod, c = self.calis()
        self.assertEqual((kod, yuklenen), (0, [b"reel-720.mp4", b"reel-720.mp4", b"reel-648.mp4", b"reel-540.mp4", b"reel-hikaye-1.mp4", b"reel-hikaye-1.mp4",
                                              b"reel-hikaye-2-720.mp4"]))

    def test_onaydan_sonra_degisen_bolumde_kullanilmaz(self):
        self.kur(ozet="baska")
        self.assertEqual(self.hazirla(), "hayir")
        self.kur(bolum="baska")
        self.assertEqual(self.hazirla(), "hayir")
        self.assertFalse((self.video.parent / "hazir.json").exists())

    def test_bozuk_eksik_ya_da_yabanci_dosyada_kullanilmaz(self):
        (self.takim / "reel-540.mp4").write_bytes(b"yarim")
        self.assertEqual(self.hazirla(), "hayir")
        (self.takim / "reel-540.mp4").unlink()
        self.assertEqual(self.hazirla(), "hayir")
        self.kur(dosyalar=("reel-720.mp4",))          # tarif bölümü ama hikâyesi yok
        self.assertEqual(self.hazirla(), "hayir")
        self.kur(dosyalar=("reel-hikaye-1-720.mp4",))
        self.assertEqual(self.hazirla(), "hayir")
        self.kur(dosyalar=self.DOSYALAR + ("baska.mp4",))
        self.assertEqual(self.hazirla(), "hayir")
        (self.takim / "hazir.json").write_text("{", encoding="utf-8")
        self.assertEqual(self.hazirla(), "hayir")
        shutil.rmtree(self.takim)
        self.assertEqual(self.hazirla(), "hayir")

    def test_site_filmi_hikayesiz_takimla_cikar(self):
        self.bolum(tur="site")
        self.video.unlink()
        self.kur(dosyalar=("reel.mp4", "reel-720.mp4"))
        self.assertEqual((self.hazirla(), self.calis()[0], len(self.s.yayinlar())), ("evet", 0, 1))

    def test_is_akisi_takim_yoksa_cizer(self):
        t = (KOK / ".github" / "workflows" / "magazin.yml").read_text(encoding="utf-8")
        self.assertEqual(t.count("steps.bak.outputs.var == 'evet' && steps.hazir.outputs.hazir != 'evet'"), 2)          # araçlar ve çizim
        takim = t[t.index("id: takim"):t.index("- name: Araçlar")]
        self.assertEqual(takim.count("continue-on-error: true"), 2)
        self.assertIn("refs/heads/hazir/${{ steps.gerek.outputs.tarih }}", takim)


class AksamEki(Temel):
    AD = "2027-01-oneri-1"

    def setUp(self):
        super().setUp()
        E.KOK = self.d
        self.ek()

    def ek(self, ad=None, saat="20:30", kare=1, tarih=GUN):
        k = self.d / "ek" / (ad or self.AD)
        (k / "kareler").mkdir(parents=True)
        adlar = [f"kareler/{i + 1:02d}.jpg" for i in range(kare)]
        for x in adlar:
            (k / x).write_bytes(JPEG)
        (k / "aciklama.txt").write_text(METIN, encoding="utf-8")
        e = {"ad": k.name, "tarih": tarih, "alt_metinler": ["Öneri"] * kare}
        if saat:
            e["saat"] = saat
        (k / "ek.json").write_text(json.dumps(e), encoding="utf-8")
        oz = P.icerik_ozeti(k, adlar, "aciklama.txt")
        (k / "onay.json").write_text(json.dumps({"kareler": adlar, "aciklama": "aciklama.txt", "ozet": oz, "onay": {"soz": "uygun", "ozet": oz}}), encoding="utf-8")

    def aksam(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return E.calistir(self.an, aksam=True)

    def test_tek_kare_saatinde_cikar(self):
        self.assertEqual(self.aksam(), [(self.AD, "paylasildi")])
        self.assertGreaterEqual(self.an.time(), dt.time(20, 30))
        kaplar = self.s.kaplar()
        self.assertEqual(len(kaplar), 1)
        self.assertNotIn("is_carousel_item", kaplar[0][2])
        self.assertEqual(kaplar[0][2]["alt_text"], "Öneri")
        self.assertEqual(self.aksam(), [(self.AD, "onceden")])
        self.assertEqual(len(self.s.yayinlar()), 1)

    def test_reel_isinin_calistirmasi_dokunmaz(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(E.calistir(self.an.replace(hour=10)), [])
        self.assertEqual(self.s.istekler, [])

    def test_saatsiz_ek_aksam_cikmaz(self):
        self.ek("2027-01-tanitim", saat=None, kare=2)
        self.assertEqual(self.aksam(), [(self.AD, "paylasildi")])

    def test_iki_hafta_onceki_ayni_soz_engel_degil_ayni_gun_engel(self):
        eski = {"id": "m0", "media_type": "IMAGE", "caption": METIN, "timestamp": "2026-12-20T17:30:00+0000"}
        self.s.medya.append(eski)
        self.assertEqual(self.aksam(), [(self.AD, "paylasildi")])
        self.etiketler.discard(f"ek/{self.AD}")
        self.s.medya = [dict(eski, timestamp=f"{GUN}T17:30:00+0000")]
        self.assertEqual(self.aksam(), [(self.AD, "onceden")])
        self.assertEqual(len(self.s.yayinlar()), 1)

    def test_baska_gun_ve_gec_saat_yok(self):
        self.an = dt.datetime(2027, 1, 3, 20, 26, tzinfo=R.IST)
        self.assertEqual(self.aksam(), [(self.AD, "suresi-gecti")])
        self.an = dt.datetime(2027, 1, 2, 22, 1, tzinfo=R.IST)
        self.assertEqual(self.aksam(), [])
        self.assertEqual(self.s.yayinlar(), [])

    def test_saatsiz_tek_kare_reddedilir(self):
        self.ek("2027-01-tanitim", saat=None, kare=1)
        with self.assertRaises(P.Dur):
            E.oku(self.d / "ek" / "2027-01-tanitim")


if __name__ == "__main__":
    unittest.main()
