"""paylas/gorsel_uret.py denemeleri (Gemini sahte; ücret yok).  python3 paylas/test_gorsel_uret.py"""
import contextlib
import datetime as dt
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gorsel_uret as G  # noqa: E402


class Deneme(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.bot, self.cikti = pathlib.Path(self.d.name) / "bot", pathlib.Path(self.d.name) / "cikti"
        (self.bot / "tarifler").mkdir(parents=True)
        (self.bot / "gorseller").mkdir()
        for ad in ("gizli-corba", "gizli-kofte", "gizli-pilav", "gizli-tatli"):
            (self.bot / "tarifler" / f"{ad}.json").write_text(json.dumps(
                {"gorsel": f"{ad}.jpg", "gorsel_istemi": ad + " istemi", "gorsel_model": "m", "gorsel_oran": "4:3"}))
        (self.bot / "gorseller" / "gizli-pilav.jpg").write_bytes(b"x")
        self.cagri, self.bekleme = [], []
        self.eski = G.uyu
        G.uyu = self.bekleme.append

    def tearDown(self):
        G.uyu = self.eski
        self.d.cleanup()

    def kos(self, cevaplar=None, en_cok=30):
        cevaplar = list(cevaplar or [])

        def uret(model, istem, ham, oran):
            self.cagri.append(istem)
            c = cevaplar.pop(0) if cevaplar else "tamam"
            if isinstance(c, Exception):
                raise c
            if c != "tamam":
                print("HATA", c, "gizli-corba ayrıntısı")
                return
            print(model, "->", istem)
            pathlib.Path(ham).write_bytes(b"resim")

        gunluk = io.StringIO()
        with contextlib.redirect_stdout(gunluk):
            sonuc = G.calistir(self.bot, self.cikti, uret, lambda k, h: h.write_bytes(k.read_bytes()), en_cok)
        return sonuc, gunluk.getvalue()

    def test_yalniz_eksikler_uretilir(self):
        sonuc, _ = self.kos()
        self.assertEqual(sonuc, (3, 3))
        self.assertNotIn("gizli-pilav istemi", self.cagri)
        self.assertEqual({p.stem for p in self.cikti.iterdir()},
                         {G.kod(a) for a in ("gizli-corba", "gizli-kofte", "gizli-tatli")})

    def test_gunluge_ve_dosya_adina_yemek_adi_yazilmaz(self):
        _, gunluk = self.kos(["400"])
        self.assertNotIn("gizli", gunluk)
        self.assertFalse([p for p in self.cikti.iterdir() if "gizli" in p.name])

    def test_sinir_asilmaz(self):
        self.assertEqual(self.kos(en_cok=2)[0], (2, 2))
        self.assertEqual(len(self.cagri), 2)
        self.assertEqual(G.sinir("999"), G.TAVAN)
        self.assertEqual(G.sinir(""), 30)
        for kotu in ("0", "-3", "abc"):
            with self.assertRaises(SystemExit):
                G.sinir(kotu)

    def test_gecici_hatada_yeniden_dener(self):
        sonuc, _ = self.kos(["503", TimeoutError(), "tamam"])
        self.assertEqual(sonuc, (3, 3))
        self.assertEqual(self.bekleme, [15, 30])

    def test_anahtar_kabul_edilmezse_hemen_durur(self):
        sonuc, gunluk = self.kos(["403"])
        self.assertEqual(sonuc, (0, 3))
        self.assertEqual(len(self.cagri), 1)
        self.assertIn("::error::", gunluk)

    def test_ust_uste_hatada_durur(self):
        sonuc, _ = self.kos(["429"] * 20)
        self.assertEqual(sonuc[0], 0)
        self.assertEqual(len(self.cagri), 9)

    def test_paylasim_saatinde_ve_anahtarsiz_calismaz(self):
        eski_simdi, eski_argv, eski_ortam = G.simdi, sys.argv, os.environ.pop("GEMINI_API_KEY", None)
        try:
            sys.argv = ["x", str(self.bot), str(self.cikti)]
            G.simdi = lambda: dt.datetime(2026, 12, 23, 8, 30, tzinfo=G.IST)
            with self.assertRaisesRegex(SystemExit, "08:00"):
                G.main()
            G.simdi = lambda: dt.datetime(2026, 12, 23, 12, 0, tzinfo=G.IST)
            with self.assertRaisesRegex(SystemExit, "GEMINI_API_KEY"):
                G.main()
        finally:
            G.simdi, sys.argv = eski_simdi, eski_argv
            if eski_ortam is not None:
                os.environ["GEMINI_API_KEY"] = eski_ortam


if __name__ == "__main__":
    unittest.main()
