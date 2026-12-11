# JARVIS VI — Phantom Edition

Kadın sesli, konuşan yüzlü Türkçe kişisel asistan. Beyni bilgisayarındaki **Ollama + Qwen3 8B**.

Adres: https://duygusalbilal-cyber.github.io/J.A.R.V.I.S./

## İlk kurulum (bir kez)
1. Ollama kurulu olsun ve modeli indir: `ollama pull qwen3:8b`
2. `JARVIS-BASLAT.bat` dosyasına çift tıkla. Bu dosya Ollama'ya bu siteden gelen isteklere izin verir (`OLLAMA_ORIGINS`), Ollama'yı yeniden başlatır ve JARVIS'i açar.
3. Tarayıcı "yerel ağa erişim" ya da "mikrofon" izni sorarsa **İzin ver** de.
4. Ayarlar > Beyin > **Bağlantıyı test et** ile kontrol et.

Bundan sonra JARVIS'i açmak için yine `JARVIS-BASLAT.bat` yeterli.

## Ses
- En iyi kadın sesi için **Microsoft Edge** kullan: "Microsoft Emel Online (Natural)" sesi kendiliğinden seçilir. Ayarlar > Ses'ten değiştirilebilir.
- Mikrofon Edge ve Chrome'da çalışır. "Eller serbest" açıkken JARVIS konuşmasını bitirince seni yeniden dinler.

## Faz 1 özellikleri
- **Infinity Protocols:** GHOST, SENTINEL, ATHENA, ORACLE, HEART, SULTAN, VISION, AUTOPILOT modları (yüzün altındaki şerit).
- **Canlı yüz:** imleci gözleriyle takip, gülümseme/şaşırma ifadeleri, nefes ve baş hareketi, düşünürken gözlerde enerji.
- **Duygu analizi ve proaktif zekâ:** ruh hâline göre konuşur; sabah/gece brifingi ve öneriler paneli.
- **Görsel zekâ:** 📎 ile fotoğraf yükle ya da ekran görüntüsünü Ctrl+V ile yapıştır. Görsel model gerekir: `ollama pull qwen2.5vl:7b`
- **Çoklu model:** sohbet, görsel ve (isteğe bağlı) kod modeli Ayarlar > Beyin'den seçilir.
- **Hafıza arşivi:** kategorili, aranabilir hafıza; uzun sohbetler otomatik özetlenir.
- **İslami yaşam merkezi:** Diyanet namaz vakitleri (30 şehir), vakit uyarısı, hicri takvim, dini günler, zekât hesaplayıcı.
- **Piyasa radarı:** USD/EUR (ECB günlük), gram altın, Bitcoin.
- **Rapor merkezi:** notları PDF, Word, Excel olarak indir; "rapor hazırla" de, JARVIS yazsın.
- **Ana ekran uygulaması:** iPhone Safari'de Paylaş > Ana Ekrana Ekle. İnternet kesilse de bilgisayarda Ollama ile çalışır.

## El şaklatarak uyandırma ve Gemini sesi
- **Ayarlar > Ses > Uyandırma:** "İki kez el şaklatınca uyan" ve "Açılışta bekleme ekranı" seçeneklerini aç. Mikrofon izni ver. Sayfa açılınca bekleme ekranı gelir; iki kez el şaklatınca sinematik açılış başlar ve JARVIS seni selamlar.
- **Gemini sesi:** Ayarlar > Ses > Ses motoru = Gemini. Google AI Studio'dan aldığın API anahtarını yapıştır, bir ses seç ve "Gemini sesini dene"ye bas. Anahtar sadece tarayıcında saklanır, bu depoya asla yazma.
- Edge'de sitenin sesi kendiliğinden çalabilmesi için: ⋯ > Uygulamalar > "Bu siteyi uygulama olarak yükle".

## Faz 2: JARVIS Agent Core (bilgisayar kontrolü)
Bilgisayarında arka planda çalışan küçük bir program. JARVIS onun sayesinde:
- uygulama ve oyun açar/kapatır (GameLoop, PUBG Mobile, Spotify, Discord, Steam… masaüstü/Başlat kısayolu olan her şey),
- **internette güncel araştırma** yapar ve sayfaları okur (kaynak göstererek),
- **ekranını görüp** analiz eder, gerçek CPU/GPU/RAM/sıcaklık durumunu okur,
- sesi ve müziği kontrol eder, Belgeler\JARVIS klasörüne dosya yazar, klasör yedekler,
- bilgisayarı kilitler/kapatır, performans ayarı yapar,
- bilgisayar açılınca kendiliğinden başlar, Ollama'yı başlatır ve JARVIS'i açar,
- sayfa kapalıyken bile **"Hey JARVIS"** ya da **iki kez el şaklatma** ile JARVIS'i açar.

**Kurulum:** `JARVIS-AGENT-KUR.bat` dosyasını indir, çift tıkla. Sonunda gösterilen **eşleşme kodunu** JARVIS > Ayarlar > Agent Core kutusuna yapıştır.

**Güvenlik:** Agent sadece bu bilgisayardan erişilebilir (127.0.0.1), eşleşme kodu ve izinli site ister. Kapatma, uygulama kapatma, yazı yazma, yedekleme ve performans işlemleri ekranda **onayın olmadan çalışmaz**. Her işlem kayda geçer (Sistem sekmesi > İşlem geçmişi). **Acil durdurma:** Ctrl+Alt+End ya da Sistem sekmesindeki kırmızı buton. Durdurmak/kaldırmak için `JARVIS-AGENT-DURDUR.bat`.

## Notlar
- Görevler, hatırlatıcılar, takvim, finans, notlar ve hafıza bu tarayıcıda saklanır.
- Hatırlatıcılar sayfa açıkken çalar.
- Qwen3 8B internete erişemez; güncel haber ya da hava durumu bilmez.
