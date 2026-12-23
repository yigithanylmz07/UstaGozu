# HANDOVER.md — Proje Devir ve Bakım Notları

## Mevcut Durum Özeti
- Proje **UstaGözü** adıyla BST207-209 Proje dersi kapsamında geliştirilmekte ve Streamlit Community Cloud üzerinde yayınlanmaktadır.
- Yerel kişisel yollar depodan temizlenmiştir; tüm betikler proje kök dizinine göre göreli yollarla çalışır.

## Çalıştırma ve Test
- Test paketi: `python -m pytest -v` (19 test, 72 senaryoluk dengeli veri seti dahil)
- Karşılaştırmalı yerel motor + Gemini değerlendirmesi: `python scripts/run_evaluation.py`
- Uygulamayı başlatma: `streamlit run app.py`

## Kritik Teknik Notlar
1. **Güvenlik Katmanı (`utils/safety.py`):** Karbonmonoksit (`CRIT_CARBON_MONOXIDE`), gaz kaçağı, yangın/duman/plastik kokusu/çıtırtı/priz yanması, şişmiş/kabarmış batarya, elektrik çarpması/açık tel, çatlak ısı camı ve yüksek voltajlı iç aksam kuralları model öncesi ve sonrası çapraz denetimle uygulanır.
2. **Bilgi Tabanı Doğrulama İlkesi (`data/manuals/manuals.json`):** Özgün üretici PDF'inden sayfa numarası doğrulanmamış hiçbir kayıt için sayfa numarası yazılmaz; yalnızca resmi destek özeti (`official_support_summary`) veya genel güvenlik bilgisi (`general_safety_guideline`) olarak açıkça etiketlenir.
3. **Arama Eşiği (`utils/rag.py`):** Cihaz türü havuzda yoksa boş liste döner; belirti eşleşmesi ve `min_score` eşiği altındaki eşleşmeler reddedilir.
4. **Gemini Modeli:** Varsayılan model `gemini-3.5-flash-lite` (`temperature=0.2`) olarak güncellenmiştir (`gemini-2.5-flash` yeni kullanıcılara 404 döndüğü için değiştirildi).
