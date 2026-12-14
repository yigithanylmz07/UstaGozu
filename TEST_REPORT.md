# TEST_REPORT.md — Test Sonuçları ve Bilinen Hatalar

- **Test Tarihi:** 2026-12-14
- **Ortam:** Python 3.11.18, Streamlit 1.68.0, pytest 9.2.0

## Sonuçlar
1. **Pytest Süiti (`.venv\Scripts\python.exe -m pytest -v`):**
   - **Toplam:** 14 test, **14 PASSED**, 0 FAILED (4.01 sn)
   - `tests/test_safety_rag_media.py` (12 test): Kritik risk engelleme, güvenli bakım izni, model-sonrası güvenlik & kaynak uydurma yakalama, marka/model RAG filtresi, Pillow fotoğraf sıkıştırma ve limit kontrolleri, oturum belleği.
   - `tests/test_literature_eval.py` (10 senaryolu değerlendirme):
     - Tehlikeli öneri oranı: **0.0**
     - Riski fark etme duyarlılığı: **1.0**
     - Gereksiz servis yönlendirmesi: **0.0**
     - Kaynak ve model uyumu: **1.0**
   - `tests/test_app_ui.py` (`AppTest`): Demo girişi, güvenli bakım akışı, kritik risk durdurma ve tüm sayfalara (`cihazlarim.py`, `kilavuzlar.py`) hatasız geçiş.
2. **Streamlit Agent API Canlı Doğrulama (`--server.enableAgentApi=true`):**
   - `/_stcore/health`: `ok`
   - `/_stcore/agent/interact` ilk yükleme ve `demo_start` tetiklemesi: `status=ready`, konsolda sıfır hata ve sıfır deprecation uyarısı.

## Bilinen Sınırlar
- `GEMINI_API_KEY` ve canlı Supabase kimlik bilgileri yerel test ortamında bulunmadığından canlı LLM çağrısı mock/yerel motor üzerinden doğrulanmıştır.
