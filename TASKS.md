# TASKS.md — Görev Takibi

## Tamamlananlar
- [x] KondiSofra yedeğinin ayrılması (`Kondisofra-backup`) ve `UstaGozu` çalışma kopyası
- [x] Yemek/tarif/mutfak içeriklerinin tamamen kaldırılması
- [x] `utils/safety.py`: Kod tabanlı ön ve arka güvenlik kuralları
- [x] `data/manuals/manuals.json` & `utils/rag.py`: Üretici kılavuzu RAG veri tabanı
- [x] `utils/media.py`: Fotoğraf optimizasyonu (max 1280px JPEG) ve video (≤12 MB, ≤20 sn) kontrolü
- [x] `utils/session_memory.py`: Cihaz oturum belleği (CARE-AD)
- [x] `utils/ai.py` & `utils/agents.py`: Timeout/retry düzeltmeleri ve 4 rollü ajan mimarisi
- [x] `.streamlit/config.toml`, `app.py`, `app_pages/*`, `supabase.sql`: UstaGözü tema ve arayüzü
- [x] `tests/*`: 14 pytest (birim, AppTest, literatür senaryoları) ve Agent API doğrulaması

## Sonraki İsteğe Bağlı Geliştirmeler (Diğer Yapay Zekâ / Ekip İçin)
- [ ] Canlı `.streamlit/secrets.toml` ile gerçek `GEMINI_API_KEY` ve `SUPABASE_URL` entegrasyon testi
- [ ] `data/manuals/manuals.json` içine yeni üretici kılavuzları (PDF'ten otomatik parçalama ile) eklenmesi
- [ ] Literatür Bölüm 7'deki 60 senaryoluk tam uzman kör değerlendirme setinin genişletilmesi
