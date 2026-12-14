# UstaGözü — Güvenli Cihaz Bakım ve Arıza Destek Platformu

[Canlı uygulamayı aç](https://ustagozu.streamlit.app/)

**Slogan:** Önce güvenlik, sonra çözüm.

UstaGözü, Han Teknik literatür incelemesi doğrultusunda KondiSofra altyapısı üzerine inşa edilmiş; elektrik, yangın, gaz ve batarya risklerini kod tabanlı kurallarla engelleyen, üretici kullanım kılavuzlarına dayalı (RAG) ve 4 rollü çoklu ajan mimarisine sahip güvenli cihaz bakım asistanıdır.

## Hızlı Başlangıç

```powershell
cd UstaGozu
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\streamlit.exe run app.py
```

1. Giriş ekranında **Hızlı Dene (Demo Modu)** düğmesine tıklayın (Supabase veya Gemini anahtarı gerekmez).
2. **Bakım Asistanı** sayfasında örnek bir cihaz arızası seçin veya fotoğraf/kısa video (≤12 MB, ≤20 sn) ile belirtiyi yazın.
3. **Cihaz Oturumları** sayfasından kayıtlı cihaz geçmişinizi ve risk seviyelerini takip edin.
4. **Üretici Kılavuzları** sayfasından desteklenen marka/modelleri ve güvenlik sınırlarını inceleyin.

## Kalıcı Hesap ve Gemini Yapılandırması

- `.streamlit/secrets.toml.example` dosyasını `.streamlit/secrets.toml` olarak kopyalayıp `SUPABASE_URL`, `SUPABASE_KEY` ve `GEMINI_API_KEY` değerlerini girin (`.streamlit/secrets.toml` dosyası `.gitignore` kapsamındadır).
- Supabase projesinde `supabase.sql` dosyasını bir kez çalıştırın.

## Testleri Çalıştırma

```powershell
.venv\Scripts\python.exe -m pytest -v
```
