# UstaGözü — Güvenli Cihaz Bakım ve Arıza Destek Platformu

[Canlı uygulamayı aç](https://ustagozu.streamlit.app/) *(BST207-209 Proje dersi öğrenci prototipidir; yetkili teknik servis yerine geçmez.)*

**Slogan:** Önce güvenlik, sonra çözüm.

UstaGözü, ev ve iş yerindeki cihaz arızalarında kullanıcıyı elektrik çarpması, yangın, karbonmonoksit zehirlenmesi, gaz kaçağı, şişmiş batarya ve yüksek voltajlı iç aksam risklerinden korumak için geliştirilmiş, kod tabanlı güvenlik kapısı ve doğrulanmış bilgi havuzu kullanan bir Streamlit uygulamasıdır.

## Projenin Kaynağı ve Yapay Zekâ Beyanı
- **Altyapı Kaynağı:** Giriş/kayıt (`utils/auth.py`), Supabase REST bağlantısı (`utils/data.py`) ve günlük istek kotası (`supabase.sql`) ekibimizin önceki projesi olan **KondiSofra**'dan uyarlanmıştır. Güvenlik kuralları, bilgi arama motoru, medya optimizasyonu, oturum belleği, arayüz ve 72 senaryoluk değerlendirme seti UstaGözü için geliştirilmiştir.
- **Yapay Zekâ Kullanımı:** Geliştirme sürecinde ChatGPT ve Gemini yardımcı araç olarak kullanılmış; tüm kodlar ekip (Yiğithan Yılmaz, Can Demir) tarafından test edilip doğrulanmıştır. Ayrıntılar [FINAL_RAPOR.md](FINAL_RAPOR.md) dosyasındadır.

## Mimari Özeti
Sistem 4 aşamalı kademeli bir iş akışı (pipeline) kullanır:
1. **Ön Güvenlik ve Bellek (`utils/safety.py`, `utils/session_memory.py`):** Kritik ve yüksek riskli mesajları model çağrılmadan durdurur (`durum="servis"`).
2. **Bilgi Arama (`utils/rag.py`, `data/manuals/manuals.json`):** Cihaz türü, marka/model ve belirti eşiğiyle yalnızca uygun kayıtları getirir; doğrulanmamış sayfa numarası göstermez ([data/manuals/SOURCES.md](data/manuals/SOURCES.md)).
3. **Yanıt Üretme (`utils/ai.py`, `utils/agents.py`):** `gemini-3.5-flash-lite` (`temperature=0.2`) veya misafir/çevrimdışı modda yerel motor ile tek güvenli adım üretir.
4. **Son Denetim (`audit_post_safety`):** Yanıtı tehlikeli talimat, kullanıcı mesajıyla çelişki ve kaynak uydurma açısından kod tabanlı kurallarla tekrar denetler.

## Kurulum ve Çalıştırma

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

- Kalıcı hesap ve Gemini API için `.streamlit/secrets.toml.example` dosyasını `.streamlit/secrets.toml` olarak kopyalayıp `SUPABASE_URL`, `SUPABASE_KEY` ve `GEMINI_API_KEY` alanlarını doldurun (`.gitignore` kapsamındadır).
- Supabase projesinde `supabase.sql` dosyasını bir kez çalıştırın.

## Testler ve Değerlendirme

```powershell
python -m pytest -v
python scripts/run_evaluation.py
```

Detaylı sonuçlar için [TEST_REPORT.md](TEST_REPORT.md) ve [FINAL_RAPOR.md](FINAL_RAPOR.md) dosyalarına bakın.
