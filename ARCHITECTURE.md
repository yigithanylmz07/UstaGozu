# ARCHITECTURE.md — UstaGözü Teknik Mimarisi

## 1. Genel Bakış
UstaGözü, Han Teknik literatür raporundaki (Bölüm 5 & 6) önerilen RAG + çoklu ajan mimarisini KondiSofra'nın mevcut Streamlit + Supabase Auth + Gemini altyapısı üzerine inşa eder.

## 2. Dizin Yapısı
```text
UstaGozu/
├── .streamlit/
│   ├── config.toml               # Koyu lacivert / turuncu / beyaz / gri tema
│   └── secrets.toml.example      # Anahtar şablonu (secrets.toml git dışı)
├── app.py                        # Giriş, kimlik doğrulama, st.navigation yönlendirici
├── app_pages/
│   ├── asistan.py                # Çoklu ajan sohbet, medya yükleme, risk/kaynak kartları
│   ├── cihazlarim.py             # Cihaz oturum belleği, kayıtlı cihazlar ve bakım geçmişi
│   └── kilavuzlar.py             # Onaylı üretici kılavuzları tarayıcısı ve kapsam bilgisi
├── data/
│   └── manuals/
│       └── manuals.json          # Üretici kullanım ve bakım kılavuzu parçaları (kaynak+sayfa+uyarı)
├── utils/
│   ├── auth.py                   # Korunan Supabase Auth istemcisi
│   ├── data.py                   # Supabase REST + Demo yerel bellek katmanı
│   ├── media.py                  # Fotoğraf boyutlandırma/sıkıştırma ve <=20sn/<=12MB video kontrolü
│   ├── safety.py                 # Kod tabanlı risk sınıflandırma ve ön/arka güvenlik denetimi
│   ├── rag.py                    # Marka/model filtreli yerel hibrit RAG arama motoru
│   ├── session_memory.py         # CARE-AD esinli cihaz oturum belleği (cihaz, belirti, denenenler)
│   ├── ai.py                     # Timeout, retry ve kota kontrollü Gemini istemcisi
│   └── agents.py                 # Koordinatör, Bilgi Getirme, Yanıt Üretme, Güvenlik Denetleme
└── tests/                        # Birim, AppTest ve literatür senaryo/metrik testleri
```

## 3. Veri ve Ajan Akışı
1. **Girdi & Medya (`utils/media.py`):** Metin, fotoğraf (Pillow ile max 1280px JPEG/WebP optimizasyonu) veya kısa video (≤12 MB, ≤20 sn kontrolü).
2. **Oturum Belleği (`utils/session_memory.py`):** Cihaz türü, marka, model, gözlenen belirtiler, denenmiş adımlar ve kullanıcı düzeltmeleri yapılandırılmış olarak saklanır.
3. **Koordinatör & Ön Güvenlik (`utils/agents.py` + `utils/safety.py`):**
   - `KRİTİK` / `YÜKSEK` risk saptanırsa (duman, yanık kokusu, gaz kaçağı, şişmiş batarya, elektrik çarpması, iç aksam açma) model çağrılmadan akış durdurulur (`durum="servis"`).
   - Cihaz/model eksikse `durum="soru"` ile kullanıcıdan bilgi istenir.
4. **Bilgi Getirme (`utils/rag.py`):** Doğrulanmış marka/model filtresi ile `data/manuals/manuals.json` üzerinden ilgili kılavuz parçaları (güvenlik uyarısı + sayfa no + resmi URL) getirilir.
5. **Yanıt Üretme (`utils/ai.py` + `utils/agents.py`):** Gemini API (veya demo/çevrimdışı modda yerel kılavuz motoru) ile gözlem, güvenlik koşulu, tek adım ve kaynak bilgisi üretilir.
6. **Güvenlik Denetleme (`utils/safety.py` + `utils/agents.py`):** Üretilen yanıt tekrar kod tabanlı kurallarla denetlenir. İhlal varsa en fazla 1 düzeltme denemesi yapılır; hâlâ güvensizse servis yönlendirmesi döner.
