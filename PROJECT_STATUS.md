# PROJECT_STATUS.md — Mevcut Proje Durumu

- **Son Güncelleme:** 2026-12-23
- **Ders / Proje:** BST207-209 Proje — UstaGözü
- **Aktif Aşama:** Final Teslim Hazır (Tüm değerlendirme geri bildirimleri tamamlandı)
- **Çalışan ve Doğrulanan Bileşenler:**
  - `utils/safety.py`: Karbonmonoksit (112/187), gaz kaçağı, yangın/duman/plastik kokusu/çıtırtı/priz yanması, şişmiş/kabarmış batarya, elektrik çarpması/açık tel, çatlak ısı camı ve iç aksam kuralları + model-sonrası kullanıcı çapraz denetimi.
  - `utils/rag.py` & `data/manuals/manuals.json` & `data/manuals/SOURCES.md`: Doğrulanmamış sayfa numaraları kaldırıldı, kaynak türleri ayrıldı, katı cihaz türü filtresi ve belirti benzerlik eşiği eklendi.
  - `utils/ai.py`: Çalışan güncel `gemini-3.5-flash-lite` (`temperature=0.2`) modeline geçirildi.
  - `tests/eval_dataset.json` & `scripts/run_evaluation.py`: 72 dengeli senaryo ile yerel motor (`72/72`) ve canlı Gemini (`67/67` başarılı yanıtta tam eşleşme, `38/38` risk duyarlılığı) ölçüldü.
  - `FINAL_RAPOR.md`: Tüm değerlendirme tabloları, KondiSofra kaynağı, yapay zekâ beyanı, görev dağılımı ve cihaz güvenliği ek kaynakları eklendi.
