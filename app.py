"""UstaGözü — Güvenli Cihaz Bakım ve Arıza Destek Platformu."""

from __future__ import annotations

import re
import time

import streamlit as st

from utils.auth import AuthError, Supabase, check_settings
from utils.data import Problem, start_demo

st.set_page_config(
    page_title="UstaGözü · Güvenli Cihaz Bakımı",
    page_icon=":material/build:",
    layout="centered",
)

state = st.session_state


def connection() -> Supabase | None:
    try:
        url = st.secrets.get("SUPABASE_URL", "").strip().rstrip("/")
        key = st.secrets.get("SUPABASE_KEY", "").strip()
    except (FileNotFoundError, ValueError, AttributeError):
        url, key = "", ""
    if not url or not key:
        return None
    problem = check_settings(url, key)
    if problem:
        st.error(problem)
        return None
    if "db" not in state or state.db.url != url or state.db.http.headers["apikey"] != key:
        state.db = Supabase(url, key)
    return state.db


def start_session(result: dict) -> None:
    if not result.get("access_token") or not result.get("user", {}).get("id"):
        raise AuthError("Oturum açılamadı. Bilgilerinizi kontrol edip tekrar deneyin.")
    state.token = result["access_token"]
    state.user_id = result["user"]["id"]
    state.expires = time.time() + int(result.get("expires_in", 3600))
    st.rerun()


def change_screen(name: str, message: str = "") -> None:
    state.screen = name
    state.notice = message
    st.rerun()


def account_form(db: Supabase | None) -> None:
    screen = state.get("screen", "Giriş yap")
    if notice := state.pop("notice", ""):
        st.info(notice)

    try:
        codes_ready = bool(db and st.secrets.get("EMAIL_CODES_READY", False))
    except (FileNotFoundError, ValueError, AttributeError):
        codes_ready = False

    if screen == "Kayıt ol":
        st.caption("E-posta ve şifrenizi belirleyin, onay beklemeden hemen başlayın.")

    with st.form(screen, clear_on_submit=True):
        email = st.text_input("E-posta", value=state.get("email_hint", ""), max_chars=254).strip()
        code = ""
        password = ""
        repeat = ""
        if screen in ("Kodu doğrula", "Şifreyi değiştir"):
            code = st.text_input("Doğrulama kodu", max_chars=10, type="password").strip()
        if screen in ("Giriş yap", "Kayıt ol", "Şifreyi değiştir"):
            password = st.text_input(
                "Yeni şifre" if screen == "Şifreyi değiştir" else "Şifre",
                type="password",
                max_chars=128,
            )
        if screen in ("Kayıt ol", "Şifreyi değiştir"):
            repeat = st.text_input("Şifre tekrar", type="password", max_chars=128)
            st.caption("En az 8 karakter.")
        submitted = st.form_submit_button(screen, type="primary", width="stretch", disabled=db is None)

    if submitted and db:
        try:
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                raise AuthError("Geçerli bir e-posta adresi girin.")
            state.email_hint = email
            if screen in ("Kayıt ol", "Şifreyi değiştir"):
                if len(password) < 8 or password != repeat:
                    raise AuthError("Şifreler aynı ve en az 8 karakter olmalıdır.")
            if screen in ("Kodu doğrula", "Şifreyi değiştir") and not re.fullmatch(r"[0-9]{6,10}", code):
                raise AuthError("Sayısal kodu girin.")
            if screen == "Giriş yap":
                if not password:
                    raise AuthError("Şifrenizi girin.")
                start_session(db.login(email, password))
            elif screen == "Kayıt ol":
                result = db.register(email, password)
                if result.get("access_token"):
                    start_session(result)
                # Eğer Supabase anında token döndürmediyse otomatik giriş dene
                try:
                    login_res = db.login(email, password)
                    start_session(login_res)
                except AuthError:
                    change_screen("Giriş yap", "Kaydınız oluşturuldu. Şimdi giriş yapabilirsiniz.")
            elif screen == "Kodu doğrula":
                start_session(db.verify(email, code, "email"))
            elif screen == "Kod gönder":
                db.send_reset(email)
                change_screen("Şifreyi değiştir", "Adres kayıtlıysa sıfırlama kodu gönderildi.")
            else:
                db.reset_password(email, code, password)
                change_screen("Giriş yap", "Şifreniz güncellendi.")
        except AuthError as error:
            st.error(str(error))

    if screen == "Giriş yap" and db:
        with st.container(horizontal=True):
            if st.button("Hesap oluştur", width="stretch"):
                change_screen("Kayıt ol")
            if codes_ready and st.button("Şifremi unuttum", width="stretch"):
                change_screen("Kod gönder")
    elif screen != "Giriş yap":
        if st.button("Girişe dön", type="tertiary"):
            change_screen("Giriş yap")


def login_screen() -> None:
    st.space("small")
    st.title("UstaGözü")
    st.markdown(
        "**Önce güvenlik, sonra çözüm.** Evdeki cihazınızda bir sorun mu var? "
        "Güvenli ilk adımı gösterelim; riskli bir durum varsa baştan uyaralım."
    )
    st.warning(
        "Bu uygulama BST207-209 Proje dersi kapsamında geliştirilen bir öğrenci prototipidir. "
        "Verilen yanıtlar kesin arıza teşhisi veya yetkili teknik servis yerine geçmez; duman, gaz kokusu, "
        "karbonmonoksit veya elektrik kaçağı şüphesinde cihaza dokunmadan 112 / 187 / yetkili servise başvurun.",
        title="Prototip ve Güvenlik Uyarısı",
        icon=":material/info:",
    )
    st.space("small")

    if db is not None:
        tab_login, tab_guest = st.tabs(["Giriş / Kayıt", "Misafir olarak dene"])
        with tab_login:
            account_form(db)
        with tab_guest:
            st.markdown(
                "Hesap açmadan da onaylı kılavuzları ve güvenlik kontrollerini deneyebilirsiniz. "
                "Misafir oturumundaki kayıtlar tarayıcı sekmesi kapandığında silinir."
            )
            if st.button("Misafir oturumunu başlat", icon=":material/play_arrow:", type="primary", width="stretch", key="demo_start"):
                start_demo()
                st.rerun()
    else:
        if st.button("Misafir olarak başla", icon=":material/play_arrow:", type="primary", width="stretch", key="demo_start"):
            start_demo()
            st.rerun()
        st.caption("Yerel kılavuz ve güvenlik kontrolleri hesap gerektirmeden çalışır.")


def logout() -> None:
    message = "Çıkış yapıldı."
    if "token" in state and "db" in state:
        try:
            state.db.logout(state.token)
        except AuthError:
            message = "Oturum kapatıldı."
    if "db" in state:
        state.db.http.close()
    state.clear()
    state.notice = message


db = connection()
if "token" in state and time.time() >= state.get("expires", 0):
    state.clear()
    change_screen("Giriş yap", "Oturum süreniz doldu. Tekrar giriş yapın.")

if state.get("demo") or ("token" in state and db):
    with st.sidebar:
        st.markdown("### UstaGözü")
        st.caption("Önce güvenlik, sonra çözüm.")
        if state.get("demo"):
            st.badge("Misafir oturumu", icon=":material/person:", color="blue")
        st.space("small")
        st.button("Çıkış yap", key="logout", icon=":material/logout:", on_click=logout, width="stretch")
        st.space("small")
        st.caption("UstaGözü yetkili teknik servis yerine geçmez. Duman, gaz kokusu veya kaçak şüphesinde cihaza dokunmayın.")

    page = st.navigation(
        [
            st.Page("app_pages/asistan.py", title="Bakım Rehberi", icon=":material/build:", default=True),
            st.Page("app_pages/cihazlarim.py", title="Cihazlarım", icon=":material/devices:"),
            st.Page("app_pages/kilavuzlar.py", title="Kılavuz Arşivi", icon=":material/menu_book:"),
        ]
    )
else:
    page = st.navigation([st.Page(login_screen, title="Giriş · UstaGözü")])

try:
    page.run()
except Problem as error:
    st.warning(str(error), icon=":material/warning:")

if not (state.get("demo") or ("token" in state and db)):
    st.caption("UstaGözü yetkili teknik servis yerine geçmez. Duman, gaz kokusu veya kaçak şüphesinde cihaza dokunmayın.")
