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

## Notlar
- Görevler, hatırlatıcılar, takvim, finans, notlar ve hafıza bu tarayıcıda saklanır.
- Hatırlatıcılar sayfa açıkken çalar.
- Qwen3 8B internete erişemez; güncel haber ya da hava durumu bilmez.
