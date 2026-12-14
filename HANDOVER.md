# HANDOVER.md — Yapay Zekâlar Arası Devir Notları

## Mevcut Durum Özeti
- Orijinal proje `C:\Users\ewled\.gemini\antigravity\scratch\Kondisofra-backup` altında dokunulmadan saklanmaktadır.
- Yeni UstaGözü projesi `C:\Users\ewled\.gemini\antigravity\scratch\UstaGozu` içinde çalışır durumdadır.
- Tüm 14 otomatik test (`pytest -v`) ve Streamlit Agent API canlı doğrulaması geçmiştir.

## Önemli Notlar
1. **Test Ortamı:** Testler `.venv\Scripts\python.exe -m pytest -v` ile çalıştırılır.
2. **Güvenlik Kuralı Hassasiyeti:** `utils/safety.py` içindeki Türkçe regex kalıplarında kelime sınırı (`\b`) kullanılmıştır (`keskin` kelimesinin `kes` ile yanlış eşleşmesi düzeltilmiştir). Yeni kalıp eklerken `test_literature_eval.py` içindeki gereksiz servis oranı mutlaka kontrol edilmelidir.
3. **RAG Filtreleme:** `utils/rag.py` cihaz türü, marka ve model bilinmiyorsa veya model havuzda yoksa boş liste döndürerek yanlış belge önerilmesini engeller.
4. **Canlı Anahtarlar:** Üretim ortamında `.streamlit/secrets.toml` dosyasına `GEMINI_API_KEY` ve Supabase bilgileri girilerek `use_llm=True` akışı aktif edilir.
