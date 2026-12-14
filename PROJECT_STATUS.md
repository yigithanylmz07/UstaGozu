# PROJECT_STATUS.md — Mevcut Proje Durumu

- **Son Güncelleme:** 2026-12-14
- **Aktif Aşama:** Faz 1 Tamamlandı (Çekirdek Dönüşüm, RAG, Çoklu Ajan, Güvenlik & Testler)
- **Çalışan Bileşenler:**
  - `app.py` + `app_pages/{asistan,cihazlarim,kilavuzlar}.py` (Koyu lacivert, turuncu, beyaz, gri tema)
  - `utils/safety.py` (Model öncesi ve sonrası bağımsız risk & kaynak denetimi)
  - `utils/rag.py` + `data/manuals/manuals.json` (Marka/model filtreli üretici kılavuzu arama)
  - `utils/media.py` (Pillow fotoğraf sıkıştırma, ≤12 MB / ≤20 sn video doğrulama)
  - `utils/session_memory.py` (Cihaz, marka, model, belirti, denenen adım ve kullanıcı düzeltme belleği)
  - `utils/ai.py` (Sınırlı yeniden deneme, zaman aşımı kontrolü ve tek kota düşümü)
  - `utils/agents.py` (Koordinatör, Bilgi Getirme, Yanıt Üretme, Güvenlik Denetleme)
- **Doğrulanmamış / Dış Bağımlı Alanlar:**
  - Gerçek Gemini API anahtarı ve canlı Supabase projesi ile uçtan uca üretim testi (anahtarlar yerel ortamda tanımlı olmadığı için `use_llm=False` ve Demo Modu ile doğrulanmıştır).
