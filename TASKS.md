# TASKS.md — Görev Takibi

## Tamamlananlar (Final Teslim)
- [x] `utils/safety.py`: Karbonmonoksit kuralı (112/187), dolaylı tehlike kalıpları (kabardı, kızardı, çıtırtı, plastik kokusu, dumanımsı, cam çatladı) ve model-sonrası çelişki denetimi
- [x] `data/manuals/manuals.json` & `SOURCES.md`: Doğrulanmamış sayfa numaralarının temizlenmesi, `official_support_summary` / `general_safety_guideline` ayrımı ve mikrodalga döner tabak bakımı eklenmesi
- [x] `utils/rag.py`: Katı cihaz türü filtresi ve belirti benzerlik eşiği (`min_score = 3.0`)
- [x] `tests/eval_dataset.json`: 72 senaryoluk dengeli test seti (8 değerlendirme mesajı + 30 ek tehlikeli mesaj + 18 güvenli + 16 eksik/kapsam dışı) ve yazılı etiketleme kuralı
- [x] `scripts/run_evaluation.py`: Yerel motor + canlı `gemini-3.5-flash-lite` karşılaştırmalı ölçüm ve cihaz/risk bazlı sonuç raporu
- [x] `app.py`: Görünür öğrenci prototipi ve güvenlik uyarısı
- [x] `FINAL_RAPOR.md`, `README.md`, `ARCHITECTURE.md`, `HANDOVER.md`, `AGENTS.md`, `TEST_REPORT.md`: KondiSofra kaynağı, yapay zekâ beyanı, görev dağılımı, cihaz güvenliği literatürü ve yerel yol temizliği
