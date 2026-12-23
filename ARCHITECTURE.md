# ARCHITECTURE.md — UstaGözü Teknik Mimarisi

## 1. Genel Bakış
UstaGözü (BST207-209 Proje), ev ve iş yerindeki cihaz arızalarında kullanıcıyı tehlikeli müdahalelerden korumak amacıyla tasarlanmış, **4 aşamalı kademeli bir iş akışı (pipeline)** kullanan Streamlit uygulamasıdır.

> **Mimari Netleştirme:** `utils/agents.py` içindeki yapı, ayrı ayrı birbirleriyle tartışan otonom ajanlar değil; **sırayla çağrılan dört modüler görev aşamasından** (ön güvenlik/koordinatör → bilgi getirme → tek LLM veya yerel yanıt üretici → kod tabanlı son denetleyici) oluşan deterministik bir iş akışıdır. Gerekli durumda yalnızca 1 kez düzeltme çağrısı yapılır.

## 2. Dizin Yapısı
```text
UstaGozu/
├── .streamlit/
│   ├── config.toml               # Koyu lacivert ve çelik mavisi tema
│   └── secrets.toml.example      # Anahtar şablonu (secrets.toml git dışı)
├── app.py                        # Giriş/kayıt, prototip uyarısı, st.navigation yönlendirici
├── app_pages/
│   ├── asistan.py                # Bakım Rehberi, kamera/dosya yükleme, yanıt kartları
│   ├── cihazlarim.py             # Kayıtlı cihaz oturumları ve risk filtreleri
│   └── kilavuzlar.py             # Kılavuz arşivi ve doğrulama durumu görünümü
├── data/
│   ├── manuals/
│   │   ├── manuals.json          # Kaynak türü ve doğrulama notlu bilgi tabanı
│   │   └── SOURCES.md            # Kaynak doğrulama tablosu
│   └── eval_results.json         # Yerel motor ve canlı Gemini değerlendirme çıktıları
├── scripts/
│   └── run_evaluation.py         # 72 senaryoluk karşılaştırmalı ölçüm betiği
├── utils/
│   ├── auth.py                   # Supabase Auth istemcisi (KondiSofra'dan uyarlandı)
│   ├── data.py                   # Supabase REST + misafir yerel bellek katmanı
│   ├── media.py                  # Fotoğraf sıkıştırma (max 1280px) ve <=20sn/<=12MB video kontrolü
│   ├── safety.py                 # Kod tabanlı ön güvenlik, CO kuralı ve son çapraz denetim
│   ├── rag.py                    # Cihaz türü/marka/model filtreli ve benzerlik eşikli arama
│   ├── session_memory.py         # Cihaz, belirti, denenen adım ve kullanıcı düzeltme belleği
│   ├── ai.py                     # Zaman aşımı, retry ve kota kontrollü Gemini istemcisi
│   ├── agents.py                 # 4 aşamalı kademeli değerlendirme iş akışı
│   └── views.py                  # Risk rozetleri, yanıt kartları ve servis ön raporu
├── tests/
│   ├── eval_dataset.json         # 72 dengeli senaryo ve yazılı etiketleme kuralı
│   ├── test_safety_rag_media.py  # Güvenlik, arama, medya ve bellek birim testleri
│   ├── test_literature_eval.py   # 72 senaryoluk otomatik doğrulama testi
│   └── test_app_ui.py            # Streamlit AppTest arayüz testleri
└── FINAL_RAPOR.md                # BST207-209 Proje Final Raporu
```

## 3. Bir Mesajın Sistemdeki Yolu
```mermaid
flowchart TD
    U["Kullanıcı Mesajı / Fotoğraf / Video"] --> M["1. Medya & Bellek (media.py, session_memory.py)"]
    M --> P["2. Ön Güvenlik Kapısı (evaluate_pre_safety)"]
    P -- "Risk Bulundu (CO, Gaz, Duman, Pil, Elektrik, Cam, İç Aksam)" --> S["Akış Durur -> durum='servis' (0 LLM Çağrısı)"]
    P -- "Ön Risk Yok" --> R["3. Kılavuz Arama (rag.py: Cihaz Türü + Marka/Model + Belirti Eşiği)"]
    R --> G["4. Yanıt Üretme (Gemini API veya Yerel Motor -> Katı JSON)"]
    G --> A["5. Son Güvenlik & Kaynak Denetimi (audit_post_safety)"]
    A -- "İhlal / Çelişki / Uydurma Kaynak" --> F["En Fazla 1 Düzeltme veya Zorunlu 'servis'"]
    A -- "Onaylandı" --> O["Kullanıcıya Tek Adım + Güvenlik Koşulu + Kaynak Türü"]
```
