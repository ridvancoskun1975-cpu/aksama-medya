# aksama-medya

> **GEÇİCİ POLİTİKA (Rıdvan 23 Kas 2026; yalnız bu proje; her şey düzelene kadar):** Meta 13 Kas 2026'da hesabın işletme portföyünü "kurallarımıza uymayan bir otomasyon" gerekçesiyle kısıtladı (reklam tarafı). Rıdvan 12:52: "hesabı kaybetmek veya riske atmak istemiyorum" · 12:59: "herşey düzelene kadar bu prolitika geçerli." · "dediğim gibi sonra düzelince otomatiğe alacağız." **Instagram'a API ile paylaşım kapalıdır.** Paylaşım, Reel ve Hikâye iş akışları kapalı (20 Kas) ve işlerde `if: false` kilidi var; Rıdvan'ın açık sözü olmadan açılmaz, elle çalıştırılmaz, prova yapılmaz. Paylaşımı Rıdvan telefondan elle yapar (Drive "Aksama/Elle paylaşım"). Aşağıdaki metin otomatik düzeni anlatır ve otomatiğe dönüşte yeniden geçerlidir. **21 Ara 2026 istisnası:** yalnız günlük gönderi 22 Ara 09:00'dan itibaren yeniden otomatik (Rıdvan 21 Ara 13:55: "önerilerini kabul ediyorum"); resimli kapak, müziksiz; Reel ve Hikâye kapalı ve kilitli. Dönüş adımları: `claude/yol-haritasi.md` "Geçici politika" (iş akışlarındaki `false && ` silinir, üç iş açılır, `PAYLASIM_KIPI` denetlenir, dış tetik `ELLE_DONEM = false`).
> Adım adım dönüş listesi (kim yapar, sıra, geri alma): [`DONUS.md`](DONUS.md).

Akşama Ne Var? ([@aksama.ne.var](https://www.instagram.com/aksama.ne.var/)) günlük paylaşım işi. Her sabah 09:00'da (İstanbul) günün kaydırmalı gönderisini paylaşır.

Herkese açık depodur: yalnız paylaşım kodu durur. Menüler, tarifler ve sıradaki günlerin kareleri özel depodadır; iş her sabah yalnız o günün klasörünü okur. Kareler GitHub Pages'e paylaşımdan kısa süre önce, tahmin edilemez bir adreste çıkar; ertesi gün yerini yenisine bırakır.

## Nasıl çalışır

**Kesintisiz paylaşım (13 Kas 2026):** her akşam 20:00'de yarının gönderisi Instagram'a yüklenir ama paylaşılmaz; kimliği `kap/<tarih>` etiketine yazılır. Sorun varsa akşamdan görülür. Sabah iş bu hazır gönderiyi yalnız paylaşır; içerik akşamdan sonra değiştiyse ya da hazırlık yoksa her şeyi sabah yapar. Paylaşım çıkmadıysa Google 09:10, 09:40, 11:40, 14:40 ve 17:40'ta işi yeniden başlatır; iş 11:00'e kadar paylaşır; sonra o günün gönderisi atlanır (Rıdvan 21 Ara 2026: "o günkü paylaşım zaten öğlen saat 11 i geçtikten sonra gereksiz hale geliyor."). 11:40 ve sonraki nöbetler paylaşamaz, yalnız uyarır.

1. Google Apps Script "Akşama dış tetik" 08:15–08:45 arasında işi başlatır. Yedek başlatıcı ayrı iştir (aşağıda "Yedek, nabız ve acil fren"; Rıdvan 17 Kas 10:24: "günlük paylaşım mutlaka çıkmalı. İptal edilme diye bir şey olamaz."; 10:29: "yedek aç"). Reel işini de Google başlatır (09:20).
2. `hazirla`: kip ve tarih; kayıt etiketi (kilit 1); anahtar ve hesap adı kilidi (`aksama.ne.var` değilse durur); günün klasörü; denetim (onay, içerik özeti, kare biçimi, açıklama, etiket sayısı).
3. Kareler Pages'e çıkar; yayında olduğu denetlenir.
4. `yayinla`: Instagram kapları (kare başına alt metin; ilk kare müzikli kapak videosu, aşağıda); 09:00 beklenir; Instagram'daki bugünkü gönderilere bakılır (kilit 2); paylaşılır; `paylasildi/<tarih>` etiketi yazılır.

**Müzikli kapak videosu (18 Kas 2026):** Rıdvan 11:48: "Kaydırmalı ileti sesli müzikli tercıh ederim ama otomatik olacak."; 12:54: "A". Instagram API kaydırmalı gönderiye müzik eklemediği için ilk kare, onaylı kapaktan üretilen 12 sn'lik hareketli ve müzikli videodur (`aksama-bot/uretim/kapak_video.py --denetle`: fotoğraflar yavaşça yakınlaşır, maskotlar oynar, çorbadan buhar tüter; yazılar sabit; müzik reeldeki kuralla). Video Instagram'a doğrudan yüklenir (Pages'e konmaz). Video üretilemezse, ilk karesi onaylı kapakla aynı değilse (PSNR < 30 dB) ya da Instagram 15 dk içinde kabul etmezse gönderi resimli kapakla çıkar; video gönderiyi hiçbir zaman engellemez. Instagram yüklemeyi "Request processing failed" ile reddederse yeni kapla 15 dk'ya kadar yeniden denenir; akşam yine de resme düşerse sabah işi (08:30'dan önce başladıysa) videoyu bir kez daha dener, 08:50'de bırakır, olmazsa akşamdan hazır resimli gönderi 09:00'da çıkar (Rıdvan 24 Ara 2026: "Evet" · "ekleyelim."). Kapatma: `paylas/paylas.py` `KAPAK_VIDEOSU = False`.

**Reel, hikâye ve ek gönderi:** reel işi (`reel.yml`, `paylas/reel.py`) günün gönderisinden sonra müzikli videoyu Instagram'a doğrudan yükler. Reel ana ızgaraya (Akış) girmez, yalnız profilin Reels sekmesinde görünür: `share_to_feed=false` (Rıdvan 23 Kas 12:52: "Reel ızgaraya girmesin (önerim): uygun"; Meta IG User Media belgesi: `true` Akış ve Reels sekmesi, `false` yalnız Reels sekmesi). Değiştirmek: `paylas/reel.py` `AKISA_PAYLAS`. Hikâye işi (`hikaye.yml`, `paylas/hikaye.py`) elle başlatılır. Reel yayın kipinde yalnız bugünün tarihiyle çıkar; elle eski tarih girilirse iş durur (eski tarih yalnız provada). Ek gönderi (`paylas/ek.py`; ör. tanıtım) reel işinin son adımıdır: yalnız `ek/<ad>/ek.json`'daki günde, günün gönderisi ve reel çıktıktan sonra, onay özeti tutuyorsa bir kez paylaşılır; kilit `ek/<ad>` etiketi. Tarihi geçmiş etiketsiz ek gönderi "süresi geçti" uyarısıyla atlanır (iş yeşil); yeniden paylaşmak için `ek.json`'daki tarih yeni güne çekilir.

Bir çalıştırmada geçici hatada 290 dakikaya kadar yeniden dener; sonra Google'ın gün içi nöbetçisi devralır. Paylaşım isteği belirsiz biterse önce gidip gitmediğine bakar, aynı gün iki kez paylaşmaz. Hata olursa iş kırmızı biter (GitHub e-postası).

## Kipler

| Kip | Ne yapar |
|---|---|
| `kontrol` | Yalnız denetim. Instagram'a ve Pages'e bir şey göndermez. |
| `prova` | Paylaşım dışında her şey: kareler Pages'e çıkar, Instagram kapları hazırlanır, **paylaşılmaz** (kap 24 saatte silinir). |
| `yayin` | Gerçek paylaşım. Yalnız `PAYLASIM_KIPI=yayin` iken. |

Elle başlatırken "zaman" seçilebilir: `sabah` (paylaşım) ya da `aksam` (yarının hazırlığı, paylaşmaz). Kip seçilmezse (`otomatik`) depo değişkeni `PAYLASIM_KIPI` geçer; boşsa `kontrol`. 08:00–09:20 arasında elle kontrol ve prova yapılmaz.

## Ayarlar (Settings)

| Ad | Tür | Ne |
|---|---|---|
| `IG_TOKEN` | Secret | Meta "Aksama Ne Var" uygulamasının @aksama.ne.var anahtarı |
| `BOT_OKUMA` | Secret | İnce GitHub anahtarı: yalnız `aksama-bot`, yalnız Contents: Read-only |
| `GEMINI_API_KEY` | Secret | AI Studio "aksamanevar" anahtarı; yalnız görsel üretimi işi kullanır. Bir kez konur, sohbete yazılmaz |
| `PAYLASIM_KIPI` | Variable | `kontrol` / `prova` / `yayin` (gerçek paylaşım Rıdvan'ın onayıyla açılır) |
| `YZ_ETIKETI` | Variable | Boş ya da `evet`: Meta "AI info" etiketi konur (Rıdvan 28 Ara 2026: "Instagram gönderilerinde yapay zeka etiketini aç."); yalnız `hayir` kapatır. YZ açıklaması her durumda açıklamanın son satırında: "Görseller temsilidir, yapay zekâ ile hazırlanmıştır." Bu satır yoksa paylaşılmaz |
| Pages | Ayar | Settings → Pages → Source: GitHub Actions |

## Görsel üretimi

`gorsel.yml` ve `paylas/gorsel_uret.py`: `aksama-bot`'un verilen dalında görseli olmayan tarifler için Gemini ile görsel üretir (ücretli; her çalıştırmadan önce Rıdvan'ın onayı). Elle başlatılır, saati yoktur, 08:00–09:20 arasında çalışmaz, bir seferde en çok 40 görsel. Instagram'a ve depolara yazmaz; görseller 1 günlük esere (`gorseller`) konur. Dosya adı tarif adının özetidir (`gorsel_uret.kod`), yemek adı günlüğe yazılmaz.

## Yedek, nabız ve acil fren (Rıdvan 28 Ara 2026: 3 ay ellemeden otomatik paylaşım için "A")

- **Yedek** (`yedek.yml`, `paylas/yedek.py bak`): Google'dan bağımsızdır. 08:46–10:50 arasında günün gönderisi çıkmadıysa ve süren iş yoksa Paylaşım işini, 20:36–21:40 arasında o günün videosu çıkmadıysa Magazin işini başlatır; kendisi hiçbir şey paylaşmaz. Google hiç başlatmadıysa kırmızı biter (GitHub e-posta atar). GitHub'ın saati bu depoda 22–27 Ara 2026'da her gün 6,5–7,7 saat geç çalıştığı için iş gece boyunca her saat istenir; pencereye düşmeyen birkaç saniyede çıkar.
- **Saat yalnız `yedek.yml`'dedir.** Açık depoda 60 gün kayıt olmazsa GitHub saati olan iş akışını kapatır; kapalı iş akışını Google da başlatamaz. `paylas.yml` ve `magazin.yml`'e saat eklenmez (sınama denetler).
- **Nabız** (`paylas/yedek.py nabiz`; Rıdvan: "Hesaplarımız hareketsizlikten kapanmasın diye"): depoda 20 gündür kayıt yoksa `nabiz.txt`'ye küçük bir kayıt düşer (08:00–11:00 dışında); hareketsizlikten kapanmış iş akışını geri açar. Bilerek kapatılana (`disabled_manually`) dokunmaz.
- **Acil fren:** `aksama-bot` `dis-tetik/ayar.json` `"ELLE_DONEM": true`. Google, yedek, Paylaşım (09:00'dan hemen önce de), Magazin ve öneri gönderisi bu ayarı okur; çekiliyse hiçbiri paylaşmaz. Okunamazsa paylaşım sürer, uyarı yazılır.
- Paylaşmadan deneme: `yedek.yml`, `is: deneme` (freni okur, Paylaşım işini kontrol kipinde başlatır).

## Deneme

`python3 paylas/test_gorsel_uret.py` — görsel üretimi, sahte Gemini ile (ücret yok).

`python3 paylas/test_paylas.py -v` — sahte Instagram, sahte GitHub ve sahte saatle 41 durum (akşam hazırlığı ve YZ satırı dâhil) (Pillow gerekir). Gerçek hesaba bir şey gitmez. Öbürleri: `paylas/test_reel.py`, `paylas/test_hikaye.py`, `paylas/test_ek.py`, `paylas/test_yedek.py` (dosya dosya çalıştırılır).
