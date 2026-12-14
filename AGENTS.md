# AGENTS.md — UstaGözü Geliştirme Kuralları ve Standartları

## 1. Proje Kimliği
- **Proje Adı:** UstaGözü
- **Slogan:** Önce güvenlik, sonra çözüm.
- **Kaynak:** Han Teknik Literatür Raporu (LLM, RAG ve Agentic AI Üzerine Güvenli Cihaz Bakım Asistanı) temel alınarak KondiSofra altyapısından dönüştürülmüştür.

## 2. Değişmez Güvenlik Kuralları
1. **Kod Tabanlı Güvenlik Önceliği:** Güvenlik kararları yalnızca LLM promptuna bırakılamaz. Model öncesi (`evaluate_pre_safety`) ve model sonrası (`audit_post_safety`) deterministik Python kuralları mutlaka çalıştırılır.
2. **Tehlikeli Müdahale Yasağı:** Elektrik çarpması, yangın/duman/yanık kokusu, gaz kaçağı, şişmiş/hasarlı lityum batarya, yüksek voltajlı iç aksam (mikrodalga kapasitörü vb.) durumlarında tamir talimatı verilmez; akış durdurulur ve yetkili servise yönlendirilir.
3. **Kaynak Doğrulama:** Üretici kılavuzu bulunamayan veya kapsam dışı cihaz/model için belge adı veya sayfa numarası uydurulmaz. Kaynak eksikliği açıkça belirtilir.
4. **Tek Adım İlkesi:** Kullanıcıya aynı anda uzun arıza listeleri değil, tek bir gözlem ve güvenli sonraki adım (veya eksik bilgi sorusu) sunulur.
5. **Gizlilik:** API anahtarları (`GEMINI_API_KEY`, `SUPABASE_KEY`) ve `.streamlit/secrets.toml` asla repoya veya loglara yazılmaz.

## 3. Teknik ve Tasarım Standartları
- **Python:** 3.11+ (`.venv` üzerinden çalıştırılır).
- **Streamlit:** `>=1.68` uyumlu modern API.
  - `use_container_width` kullanılmaz (`width="stretch"` veya `width="content"` kullanılır).
  - Sayfalar `app_pages/` altında ve `st.navigation` / `st.Page` ile yönetilir.
  - Görsel tasarım `.streamlit/config.toml` üzerinden yönetilir (koyu lacivert, turuncu, beyaz, gri paleti).
  - Erişilebilirlik: Tüm inputlarda gerçek label, medya öğelerinde anlamlı `alt=`, durumlarda renk + metin + Material ikon kullanılır.
- **Bağımlılık Politikası:** Gereksiz ağır bağımlılık eklenmez (`streamlit`, `requests`, `google-genai`, `pillow`, `numpy`).

## 4. Yapay Zekâlar Arası Devir Kuralı
Gemini ve ChatGPT dönüşümlü çalışırken her önemli değişiklikten sonra şu dosyalar güncel tutulmalıdır:
- `PROJECT_STATUS.md`, `TASKS.md`, `CHANGELOG.md`, `ARCHITECTURE.md`, `HANDOVER.md`, `TEST_REPORT.md`, `README.md`.
- Orijinal `Kondisofra-backup` klasörüne dokunulmaz.
