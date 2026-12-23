# AGENTS.md — UstaGözü Geliştirme Kuralları ve Standartları

## 1. Proje Kimliği
- **Proje Adı:** UstaGözü
- **Ders:** BST207-209 Proje
- **Ekip:** Yiğithan Yılmaz (2526006048), Can Demir (2526006025)
- **Slogan:** Önce güvenlik, sonra çözüm.
- **Altyapı Kaynağı:** Kimlik doğrulama (`utils/auth.py`), Supabase REST katmanı (`utils/data.py`) ve günlük istek kotası (`supabase.sql`) ekibimizin önceki projesi olan KondiSofra'dan devralınmış; uygulama mantığı, güvenlik kuralları, bilgi tabanı, değerlendirme seti ve arayüz UstaGözü için yeniden geliştirilmiştir.

## 2. Değişmez Güvenlik Kuralları
1. **Kod Tabanlı Güvenlik Önceliği:** Güvenlik kararları yalnızca LLM promptuna bırakılamaz. Model öncesi (`evaluate_pre_safety`) ve model sonrası (`audit_post_safety`, kullanıcı mesajı çapraz denetimi dahil) deterministik Python kuralları mutlaka çalıştırılır.
2. **Tehlikeli Müdahale Yasağı:** Karbonmonoksit şüphesi (112/187 yönlendirmesi), gaz kaçağı, yangın/duman/plastik kokusu/priz yanması/çıtırtı, şişmiş veya kabarmış lityum batarya, elektrik çarpması/açık tel, çatlak ısı camı ve yüksek voltajlı iç aksam müdahalesinde tamir talimatı verilmez; akış durdurulur (`durum="servis"`).
3. **Kaynak Doğrulama:** Özgün üretici PDF'inden doğrulanmamış hiçbir parça için sayfa numarası verilmez. Doğrulanamayan parçalar `general_safety_guideline` olarak işaretlenir; kapsam dışı veya eşik altı sorgularda kaynak gösterilmez.
4. **Tek Adım İlkesi:** Kullanıcıya uzun arıza listeleri değil, tek gözlem ve tek güvenli sonraki adım (veya eksik bilgi sorusu) sunulur.
5. **Gizlilik:** API anahtarları (`GEMINI_API_KEY`, `SUPABASE_KEY`), `.streamlit/secrets.toml` ve kişisel yerel dosya yolları asla repoya yazılmaz.

## 3. Teknik Standartlar
- **Python:** 3.11+, **Streamlit:** `>=1.68` (`use_container_width` kullanılmaz; `width="stretch"`/`width="content"` kullanılır).
- **Mimari Tanımı:** Sistem 4 aşamalı kademeli bir iş akışı (pipeline) kullanır (kod tabanlı ön güvenlik/koordinatör → kılavuz arama → tek LLM/yerel yanıt üretici → kod tabanlı son denetleyici).
- **Testler:** Her değişiklikten sonra `pytest -v` (19 test, 72 dengeli senaryo dahil) çalıştırılır.
