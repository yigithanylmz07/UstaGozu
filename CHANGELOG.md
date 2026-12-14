# CHANGELOG.md — Değişiklik Günlüğü

## [0.2.0] - 2026-12-14 (KondiSofra → UstaGözü Dönüşümü)
### Eklenenler
- `utils/safety.py`: Elektrik, yangın/duman, gaz kaçağı, hasarlı batarya ve yüksek voltajlı iç aksam kuralları + model sonrası denetim (`audit_post_safety`).
- `utils/rag.py` & `data/manuals/manuals.json`: Üretici kılavuzu parçaları (Dyson V11/V8, Bosch WGA142X0TR/SMS46IW04T, Arçelik Atria, DeLonghi ECAM22.110, Genel Adaptör/Mikrodalga) ve marka/model filtreli arama.
- `utils/media.py`: Pillow ile EXIF/boyut optimizasyonu ve ≤12 MB / ≤20 sn video doğrulama.
- `utils/session_memory.py`: Cihaz, belirti, denenen adım ve kullanıcı düzeltmesi oturum belleği.
- `utils/agents.py`: Koordinatör, Bilgi Getirme, Yanıt Üretme ve Güvenlik Denetleme ajan akışı.
- `app_pages/{asistan,cihazlarim,kilavuzlar}.py` ve `tests/{test_safety_rag_media,test_literature_eval,test_app_ui}.py`.

### Değiştirilenler / Kaldırılanlar
- `utils/ai.py`: `attempts=1` kaynaklı hata/timeout sorunu sınırlı retry ve artırılmış zaman aşımı ile giderildi; kota düşümü etkileşim başına 1'e indirildi.
- `.streamlit/config.toml`: Koyu lacivert, turuncu, beyaz, gri ve yeşil/sarı/kırmızı güvenlik paleti uygulandı.
- Tüm yemek, tarif, kalori ve antrenman dosya/referansları kaldırıldı.
