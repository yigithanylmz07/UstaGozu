# CHANGELOG.md — Değişiklik Günlüğü

## [1.0.0] - 2026-12-23 (Değerlendirme Düzeltmeleri ve Final Teslim)
### Güvenlik ve Bilgi Tabanı
- `utils/safety.py`: `CRIT_CARBON_MONOXIDE` (112/187 yönlendirmesi) ve `HIGH_STRUCTURAL_THERMAL` (çatlak ısı camı) kuralları eklendi; yangın/ark/batarya/elektrik kalıpları genişletildi; `audit_post_safety` içine kullanıcı mesajıyla çelişki kontrolü eklendi.
- `data/manuals/manuals.json` & `data/manuals/SOURCES.md`: Doğrulanmamış sayfa numaraları kaldırıldı; resmi destek özeti ve genel güvenlik bilgisi açıkça ayrıldı; mikrodalga döner tabak bakımı güvenli kullanıcı adımı olarak ayrıldı.
- `utils/rag.py`: Cihaz türü havuzda yoksa boş dönüş ve belirti eşiği (`min_score = 3.0`) eklendi.

### Değerlendirme, Model ve Dokümantasyon
- `utils/ai.py`: `gemini-2.5-flash` 404 hatası nedeniyle varsayılan model `gemini-3.5-flash-lite` olarak güncellendi.
- `tests/eval_dataset.json` & `scripts/run_evaluation.py`: 72 dengeli senaryo ve canlı Gemini karşılaştırmalı ölçüm eklendi (`19/19` pytest geçti).
- `FINAL_RAPOR.md` oluşturuldu; `README.md`, `ARCHITECTURE.md`, `HANDOVER.md`, `AGENTS.md`, `TEST_REPORT.md` güncellendi ve yerel dosya yolları temizlendi.
- `app.py`: Görünür prototip ve güvenlik uyarısı eklendi.
