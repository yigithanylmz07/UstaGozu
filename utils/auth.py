import re

import requests


class AuthError(Exception):
    pass


def check_settings(url, key):
    if not re.fullmatch(r"https://[a-z0-9-]+\.supabase\.co", url):
        return "Supabase proje adresini kontrol et."
    if not key.startswith(("sb_publishable_", "eyJ")):
        return "Publishable veya anon anahtarını kullan."
    if key.startswith("eyJ"):
        import base64
        import json

        try:
            payload = key.split(".")[1]
            role = json.loads(base64.urlsafe_b64decode(payload + "==="))["role"]
        except (IndexError, KeyError, ValueError, TypeError):
            return "Anon anahtarı okunamadı."
        if role != "anon":
            return "Yalnızca anon veya publishable anahtarı kullan."


class Supabase:
    """Her Streamlit oturumu kendi bağlantısını kullanır."""

    def __init__(self, url, key):
        self.url = url
        self.http = requests.Session()
        self.http.headers["apikey"] = key

    def auth(self, path, data=None, method="POST", token=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self.http.request(
                method, self.url + "/auth/v1/" + path, json=data,
                headers=headers, timeout=12, allow_redirects=False,
            )
        except requests.RequestException:
            raise AuthError("Supabase bağlantısı kurulamadı. Tekrar dene.") from None

        if response.status_code == 429:
            raise AuthError("İstek sınırına ulaşıldı. Bir süre sonra tekrar dene.")
        try:
            result = response.json() if response.content else {}
        except ValueError:
            raise AuthError("Sunucudan geçerli yanıt alınamadı.") from None
        if not isinstance(result, dict):
            raise AuthError("Beklenmeyen sunucu yanıtı.")
        if not 200 <= response.status_code < 300:
            messages = {
                "invalid_credentials": "E-posta veya şifre yanlış.",
                "email_not_confirmed": "Önce e-postana gelen kodu doğrula.",
                "otp_expired": "Kod hatalı veya süresi dolmuş.",
                "weak_password": "Daha güçlü bir şifre seç.",
                "same_password": "Eski şifrenden farklı bir şifre seç.",
                "email_address_not_authorized": "Bu adrese e-posta gönderimi açık değil.",
                "email_address_invalid": "E-posta adresini kontrol et.",
                "over_email_send_rate_limit": "E-posta sınırı doldu. Daha sonra tekrar dene.",
            }
            raise AuthError(messages.get(result.get("error_code"), "İşlem tamamlanamadı. Bilgilerini ve bağlantıyı kontrol et."))
        return result

    def login(self, email, password):
        return self.auth("token?grant_type=password", {"email": email, "password": password})

    def register(self, email, password):
        return self.auth("signup", {"email": email, "password": password})

    def send_reset(self, email):
        self.auth("recover", {"email": email})

    def verify(self, email, code, kind):
        return self.auth("verify", {"email": email, "token": code, "type": kind})

    def logout(self, token):
        self.auth("logout?scope=local", token=token)

    def reset_password(self, email, code, password):
        recovery = self.verify(email, code, "recovery")
        token = recovery.get("access_token")
        if not token:
            raise AuthError("Kod doğrulanamadı.")
        try:
            self.auth("user", {"password": password}, method="PUT", token=token)
        finally:
            try:
                self.logout(token)
            except AuthError:
                pass
