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

## Notlar
- Görevler, hatırlatıcılar, takvim, finans, notlar ve hafıza bu tarayıcıda saklanır.
- Hatırlatıcılar sayfa açıkken çalar.
- Qwen3 8B internete erişemez; güncel haber ya da hava durumu bilmez.
