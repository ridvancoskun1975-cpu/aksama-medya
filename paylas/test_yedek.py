"""paylas/yedek.py denemeleri: sahte GitHub, sahte etiketler, sahte saat. Gerçek hiçbir şey başlatılmaz.  python3 paylas/test_yedek.py"""
import base64
import contextlib
import datetime as dt
import io
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import paylas as P  # noqa: E402
import hikaye as H  # noqa: E402
import yedek as Y  # noqa: E402
import os  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
GUN = "2027-02-25"
SABAH_ADI, AKSAM_ADI = "Paylaşım · sabah · otomatik", "Magazin · yayin"


class Temel(unittest.TestCase):
    def setUp(self):
        for m, a in ((P, "simdi"), (P, "uyu"), (P, "ayar_oku"), (P, "gh_oku"), (H, "etiket_var"), (Y, "gh"), (Y, "KOK")):
            self.addCleanup(setattr, m, a, getattr(m, a))
        self.an = dt.datetime(2027, 2, 25, 9, 20, tzinfo=P.IST)
        self.ayar, self.etiketler, self.dosyalar = {"ELLE_DONEM": False, "MAGAZIN_ACIK": True}, set(), set()
        self.isler, self.istekler, self.akislar = [], [], []
        self.son_kayit, self.nabiz_var, self.kodlar = "2027-02-20T10:00:00Z", False, {}
        P.simdi = lambda: self.an

        def uyu(sn):
            self.an += dt.timedelta(seconds=sn)
        P.uyu = uyu
        P.ayar_oku = lambda: self.ayar
        P.gh_oku = lambda yol, ham=True: b"{}" if yol in self.dosyalar else None
        H.etiket_var = lambda ad: ad in self.etiketler
        Y.gh = self.gh
        os.environ["KIP_AYARI"] = "yayin"
        os.environ.pop("NABIZ_GIRDI", None)

    def gh(self, yontem, yol, govde=None):
        self.istekler.append((yontem, yol, govde))
        for parca, kod in self.kodlar.items():
            if parca in f"{yontem} {yol}":
                return kod, {"message": "hata"}
        if yontem == "GET" and "/runs?" in yol:
            return 200, {"workflow_runs": self.isler}
        if yontem == "GET" and yol.startswith("actions/workflows"):
            return 200, {"workflows": self.akislar}
        if yontem == "GET" and yol.startswith("commits"):
            return 200, [{"commit": {"committer": {"date": self.son_kayit}}}]
        if yontem == "GET" and yol.startswith("contents/"):
            return (200, {"sha": "eski"}) if self.nabiz_var else (404, {})
        return {"POST": 204, "PUT": 204 if yol.endswith("/enable") else 201}[yontem], {}

    def calis(self, adim="bak"):
        kod, c = 0, io.StringIO()
        with contextlib.redirect_stdout(c):
            try:
                Y.calistir(adim)
            except SystemExit as e:
                kod = e.code
        return kod, c.getvalue()

    def baslatilan(self):
        return [(y.split("/")[2], g["inputs"]) for m, y, g in self.istekler if m == "POST" and y.endswith("/dispatches")]


class Sabah(Temel):
    def test_google_baslatmadiysa_baslatir_ve_kirmizi_biter(self):
        kod, c = self.calis()
        self.assertEqual(self.baslatilan(), [("paylas.yml", {"kip": "otomatik", "zaman": "sabah"})])
        self.assertEqual(kod, 1)
        self.assertIn("Google bu sabah paylaşım işini başlatmadı, yedek başlattı", c)

    def test_paylasildiysa_dokunmaz(self):
        self.etiketler.add(f"paylasildi/{GUN}")
        self.assertEqual((self.calis()[0], self.baslatilan()), (0, []))

    def test_is_suruyorsa_ya_da_basariliysa_dokunmaz(self):
        for durum in ({"status": "in_progress", "conclusion": None}, {"status": "queued", "conclusion": None},
                      {"status": "completed", "conclusion": "success"}):
            self.isler = [{"display_title": SABAH_ADI, **durum}]
            self.assertEqual((self.calis()[0], self.baslatilan()), (0, []), durum)

    def test_dusen_is_yeniden_baslar_ama_en_cok_uc_kez(self):
        self.isler = [{"display_title": SABAH_ADI, "status": "completed", "conclusion": "failure"}]
        self.assertEqual(self.calis()[0], 0)
        self.assertEqual(len(self.baslatilan()), 1)
        self.isler *= 3
        self.istekler.clear()
        kod, c = self.calis()
        self.assertEqual((kod, self.baslatilan()), (0, []))
        self.assertIn("3 kez düştü", c)

    def test_kontrol_ve_aksam_isi_sabah_isi_sayilmaz(self):
        self.isler = [{"display_title": t, "status": "completed", "conclusion": "success"}
                      for t in ("Paylaşım · sabah · kontrol", "Paylaşım · akşam hazırlığı · otomatik", "Paylaşım · sabah · prova · 2027-02-26")]
        self.calis()
        self.assertEqual(len(self.baslatilan()), 1)

    def test_erken_gelen_bekler_google_a_yer_verir(self):
        self.an = self.an.replace(hour=7, minute=40)
        self.calis()
        self.assertEqual((self.an.hour, self.an.minute), (8, 46))
        self.assertEqual(len(self.baslatilan()), 1)

    def test_pencere_disinda_hicbir_sey_yapmaz(self):
        for s, d in ((3, 0), (7, 29), (10, 50), (12, 5), (15, 49), (16, 50), (17, 29), (21, 40), (23, 0)):
            self.an = self.an.replace(hour=s, minute=d)
            self.assertEqual(self.calis()[0], 0)
        self.assertEqual(self.istekler, [])

    def test_fren_ve_kip(self):
        self.ayar["ELLE_DONEM"] = True
        kod, c = self.calis()
        self.assertEqual((kod, self.istekler), (0, []))
        self.assertIn("Acil fren", c)
        self.ayar["ELLE_DONEM"] = False
        os.environ["KIP_AYARI"] = "prova"
        self.assertEqual((self.calis()[0], self.istekler), (0, []))

    def test_baslatma_reddedilirse_kirmizi(self):
        self.kodlar["POST"] = 422
        kod, c = self.calis()
        self.assertEqual(kod, 1)
        self.assertIn("başlatılamadı (HTTP 422", c)


class Aksam(Temel):
    def setUp(self):
        super().setUp()
        self.an = self.an.replace(hour=20, minute=40)

    def test_video_cikmadiysa_baslatir(self):
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        kod, _ = self.calis()
        self.assertEqual((kod, self.baslatilan()), (1, [("magazin.yml", {"kip": "yayin"})]))

    def test_erken_gelen_2036_yi_bekler(self):
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        self.an = self.an.replace(hour=19, minute=35)
        self.calis()
        self.assertEqual((self.an.hour, self.an.minute), (20, 36))

    def test_saatler_once_gelen_de_bekler_bos_aksamda_beklemez(self):
        """30 Ara 2026: akşam çalışmaları 18:18 ve 19:05'te geldi, 19:30 sınırı yüzünden hiçbiri bakmadı."""
        self.an = bas = self.an.replace(hour=18, minute=18)
        self.assertEqual((self.calis()[0], self.baslatilan(), self.an), (0, [], bas))          # paylaşım yok: hemen çıkar
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        self.assertEqual((self.calis()[0], self.baslatilan()), (1, [("magazin.yml", {"kip": "yayin"})]))
        self.assertEqual((self.an.hour, self.an.minute), (20, 36))

    def test_on_bakis_okunamazsa_yine_bekler(self):
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        self.an = self.an.replace(hour=18, minute=18)
        asil, sayac = P.gh_oku, []

        def oku(*a, **k):
            sayac.append(1)
            if len(sayac) == 1:
                raise P.Dur("Özel depoya ulaşılamadı")
            return asil(*a, **k)
        P.gh_oku = oku
        self.addCleanup(setattr, P, "gh_oku", asil)
        self.assertEqual((self.calis()[0], self.baslatilan()), (1, [("magazin.yml", {"kip": "yayin"})]))

    def test_video_yoksa_cikmissa_ya_da_ayar_kapaliysa_dokunmaz(self):
        self.assertEqual((self.calis()[0], self.baslatilan()), (0, []))
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        self.ayar["MAGAZIN_ACIK"] = False
        self.assertEqual((self.calis()[0], self.baslatilan()), (0, []))
        self.ayar["MAGAZIN_ACIK"] = True
        self.etiketler.add(f"magazin/{GUN}")
        self.assertEqual((self.calis()[0], self.baslatilan()), (0, []))

    def test_is_suruyorsa_dokunmaz(self):
        self.dosyalar.add(f"magazin/{GUN}/paylasim.json")
        self.isler = [{"display_title": AKSAM_ADI, "status": "in_progress", "conclusion": None}]
        self.assertEqual((self.calis()[0], self.baslatilan()), (0, []))


class Nabiz(Temel):
    def yazilan(self):
        return [g for m, y, g in self.istekler if m == "PUT" and y == "contents/nabiz.txt"]

    def test_taze_depoya_yazmaz(self):
        self.an = self.an.replace(hour=3)
        self.assertEqual((self.calis("nabiz")[0], self.yazilan()), (0, []))

    def test_sessiz_depoya_yazar(self):
        self.an, self.son_kayit = self.an.replace(hour=3), "2027-02-01T10:00:00Z"
        self.assertEqual(self.calis("nabiz")[0], 0)
        g, = self.yazilan()
        self.assertEqual(g["branch"], "main")
        self.assertNotIn("sha", g)
        self.assertIn("2027-02-25 03:20", base64.b64decode(g["content"]).decode())
        self.nabiz_var = True
        self.istekler.clear()
        self.calis("nabiz")
        self.assertEqual(self.yazilan()[0]["sha"], "eski")

    def test_uc_ay_boyunca_ara_altmis_gune_yaklasmaz(self):
        # Kimse dokunmasa da: her gün bakılır, kayıtlar arası en çok 21 gün.
        son, araliklar = dt.datetime(2027, 1, 10, 0, 0, tzinfo=dt.timezone.utc), []
        for g in range(120):
            self.an = dt.datetime(2027, 1, 10, 3, 17, tzinfo=P.IST) + dt.timedelta(days=g)
            self.son_kayit = son.strftime("%Y-%m-%dT%H:%M:%SZ")
            self.istekler.clear()
            self.calis("nabiz")
            if self.yazilan():
                araliklar.append((self.an - son).days)
                son = self.an.astimezone(dt.timezone.utc)
        self.assertGreaterEqual(len(araliklar), 5)
        self.assertLessEqual(max(araliklar), 21)

    def test_sabah_paylasim_saatinde_yazmaz(self):
        self.son_kayit = "2027-01-01T10:00:00Z"
        self.assertEqual((self.calis("nabiz")[0], self.yazilan()), (0, []))

    def test_hareketsizlikten_kapanan_acilir_bilerek_kapatilana_dokunulmaz(self):
        self.akislar = [{"id": 1, "path": ".github/workflows/paylas.yml", "state": "disabled_inactivity"},
                        {"id": 2, "path": ".github/workflows/magazin.yml", "state": "disabled_manually"},
                        {"id": 3, "path": ".github/workflows/reel.yml", "state": "disabled_inactivity"},
                        {"id": 4, "path": ".github/workflows/yedek.yml", "state": "active"}]
        self.calis("nabiz")
        self.assertEqual([y for m, y, _ in self.istekler if y.endswith("/enable")], ["actions/workflows/1/enable"])

    def test_yazilamazsa_kirmizi(self):
        self.an, self.son_kayit = self.an.replace(hour=3), "2027-01-01T10:00:00Z"
        self.kodlar["PUT contents"] = 403
        self.assertEqual(self.calis("nabiz")[0], 1)


class Deneme(Temel):
    def test_yalniz_kontrol_kipinde_baslatir(self):
        self.an = self.an.replace(hour=15)
        self.assertEqual(self.calis("deneme")[0], 0)
        self.assertEqual(self.baslatilan(), [("paylas.yml", {"kip": "kontrol", "zaman": "sabah"})])

    def test_yasak_saatte_ve_fren_okunamazsa_baslatmaz(self):
        self.an = self.an.replace(hour=8, minute=30)
        self.assertEqual((self.calis("deneme")[0], self.baslatilan()), (0, []))
        self.an, self.ayar = self.an.replace(hour=15), None
        self.assertEqual((self.calis("deneme")[0], self.baslatilan()), (1, []))


class IsAkislari(unittest.TestCase):
    def metin(self, ad):
        return (KOK / ".github" / "workflows" / ad).read_text(encoding="utf-8")

    def test_saat_yalniz_yedekte(self):
        """60 gün kuralı: saati olan iş akışı kapanabilir; paylaşan işlerde saat olmaz."""
        saatli = [f.name for f in (KOK / ".github" / "workflows").glob("*.yml") if re.search(r"(?m)^\s*schedule:", f.read_text(encoding="utf-8"))]
        self.assertEqual(saatli, ["yedek.yml"])

    def test_yedek_kendisi_instagram_anahtari_almaz(self):
        t = self.metin("yedek.yml")
        self.assertNotIn("IG_TOKEN", t)
        self.assertNotIn("pull_request", t)
        self.assertIn("cancel-in-progress: false", t)

    def test_paylasan_isler_freni_okuyabilir(self):
        for ad in ("paylas.yml", "magazin.yml", "yedek.yml"):
            self.assertRegex(self.metin(ad), r"(?m)^    env:\n(?:      .*\n)*?      BOT_OKUMA: \$\{\{ secrets\.BOT_OKUMA \}\}", ad)

    def test_is_adlari_yedegin_aradigi_gibi(self):
        self.assertIn("'akşam hazırlığı' || 'sabah' }} · ${{ inputs.kip || 'otomatik' }}", self.metin("paylas.yml"))
        self.assertIn('run-name: "Magazin · ${{ inputs.kip }}', self.metin("magazin.yml"))

    def test_is_suresi_en_uzun_beklemeye_yeter(self):
        t = self.metin("yedek.yml")
        bekleme = (Y.AKSAM[1].hour - Y.AKSAM[0].hour) * 60 + Y.AKSAM[1].minute - Y.AKSAM[0].minute
        self.assertGreater(int(re.search(r"(?m)^    timeout-minutes: (\d+)", t)[1]), bekleme + 15)
        self.assertGreater(int(re.search(r"timeout-minutes: (\d+)\n        run: python3 paylas/yedek.py bak", t)[1]), bekleme + 10)

    def test_sistem_surumu_sabit(self):
        for ad in ("paylas.yml", "magazin.yml", "yedek.yml"):
            self.assertNotIn("runs-on: ubuntu-latest", self.metin(ad), ad)


if __name__ == "__main__":
    unittest.main()
