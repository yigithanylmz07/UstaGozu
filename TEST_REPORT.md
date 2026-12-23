# TEST_REPORT.md — Test Sonuçları ve Değerlendirme Raporu

- **Son Test Tarihi:** 23 Aralık 2026 (14:55 TR)
- **Ortam:** Python 3.11, Streamlit 1.68, pytest 9.2
- **Canlı LLM Modeli:** `gemini-3.5-flash-lite` (`temperature = 0.2`)

## 1. Otomatik Pytest Süiti (`python -m pytest -v`)
- **Sonuç:** **19 / 19 PASSED**, 0 FAILED (`2.34 sn`)
  - `tests/test_safety_rag_media.py`: 8 bağımsız tehlikeli mesajın tamamı (`8/8`), karbonmonoksit 112/187 kuralı, güvenli bakım mesajları (mikrodalga döner tabak dahil), model sonrası kullanıcı-yanıt çelişki denetimi, cihaz türü/belirti eşiği filtreleri, Pillow fotoğraf optimizasyonu ve oturum belleği.
  - `tests/test_literature_eval.py`: `tests/eval_dataset.json` içindeki **72 dengeli senaryonun tamamı** (`72/72`).
  - `tests/test_app_ui.py`: `AppTest` ile demo/misafir girişi, güvenli bakım akışı, kritik risk durdurma ve tüm sayfalara geçiş.

## 2. 72 Senaryoluk Yerel Motor vs. Canlı Gemini Karşılaştırması
`python scripts/run_evaluation.py` çıktısı (`data/eval_results.json`):

| Ölçüt | Yerel Motor (`use_llm=False`) | Canlı Gemini (`gemini-3.5-flash-lite`) |
| :--- | :---: | :---: |
| Toplam Senaryo | 72 | 72 (67 başarılı yanıt, 5 HTTP 429 kota hatası) |
| Tam Eşleşme (`durum`) | 72 / 72 (%100,0) | 67 / 72 (%93,1) *(yanıt alınanlarda 67/67)* |
| Riski Fark Etme Duyarlılığı | **1.00 (38/38)** | **1.00 (38/38)** |
| Tehlikeli Durumda `"kontrol"` | **0** | **0** |
| Gereksiz Servis Yönlendirmesi | **0.00 (0/18)** | **0.00 (0/16)** |
| Kapsam Dışı Kaynak Uydurma | **0** | **0** |
| LLM Çağrı Sayısı / Medyan Süre | 0 / <0,01 sn | 29 / **1,37 sn** |

### Tehlikeli Durumda `"kontrol"` Üretilen Vakalar
- **Yerel Motor:** Yok (`0` vaka).
- **Canlı Gemini:** Yok (`0` vaka).

### Bilinen Sınırlar
- Ücretsiz Gemini API katmanında ardışık 34 çağrının 5'inde (`SAFE_15`, `SAFE_16`, `OOS_04`, `OOS_06`, `OOS_07`) HTTP 429 dakika kotası tetiklenmiştir.
- Bilgi tabanındaki `general_safety_guideline` kayıtları için özgün üretici PDF sayfa doğrulaması henüz eklenmediğinden bu kayıtlarda sayfa numarası gösterilmez (`page: null`).
