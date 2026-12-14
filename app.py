"""UstaGözü — Güvenli Cihaz Bakım ve Arıza Destek Platformu (Giriş ve Yönlendirme)."""

from __future__ import annotations

import re
import time

import streamlit as st

from utils.auth import AuthError, Supabase, check_settings
from utils.data import Problem, start_demo

st.set_page_config(
    page_title="UstaGözü · Güvenli Cihaz Bakım Asistanı",
    page_icon=":material/verified_user:",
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
        raise AuthError("Oturum açılamadı. Tekrar giriş yapın.")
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
        st.caption("E-posta adresinizle hesap oluşturun. Cihaz oturumlarınız güvenle saklanır.")
    elif screen == "Kodu doğrula":
        st.caption("E-postanıza gelen doğrulama kodunu girin.")
    elif screen == "Şifreyi değiştir":
        st.caption("Tek kullanımlık kodu ve yeni şifrenizi girin.")

    with st.form(screen, clear_on_submit=True):
        email = st.text_input("E-posta", value=state.get("email_hint", ""), max_chars=254).strip()
        code = ""
        password = ""
        repeat = ""
        if screen in ("Kodu doğrula", "Şifreyi değiştir"):
            code = st.text_input("E-posta kodu", max_chars=10, type="password").strip()
        if screen in ("Giriş yap", "Kayıt ol", "Şifreyi değiştir"):
            password = st.text_input(
                "Yeni şifre" if screen == "Şifreyi değiştir" else "Şifre",
                type="password",
                max_chars=128,
            )
        if screen in ("Kayıt ol", "Şifreyi değiştir"):
            repeat = st.text_input("Şifre tekrar", type="password", max_chars=128)
            st.caption("En az 8 karakter kullanın.")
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
                raise AuthError("E-postadaki sayısal kodu girin.")
            if screen == "Giriş yap":
                if not password:
                    raise AuthError("Şifrenizi girin.")
                start_session(db.login(email, password))
            elif screen == "Kayıt ol":
                result = db.register(email, password)
                if result.get("access_token"):
                    start_session(result)
                if not codes_ready:
                    change_screen("Giriş yap", "E-postanızdaki doğrulama bağlantısını onaylayıp giriş yapın.")
                change_screen("Kodu doğrula", "Gelen kutunuzu kontrol edin.")
            elif screen == "Kodu doğrula":
                start_session(db.verify(email, code, "email"))
            elif screen == "Kod gönder":
                db.send_reset(email)
                change_screen("Şifreyi değiştir", "Adres kayıtlıysa şifre sıfırlama kodu gönderildi.")
            else:
                db.reset_password(email, code, password)
                change_screen("Giriş yap", "Şifreniz güncellendi. Yeni şifrenizle giriş yapın.")
        except AuthError as error:
            st.error(str(error))

    if screen == "Giriş yap" and db:
        with st.container(horizontal=True):
            if st.button("Kayıt ol", width="stretch"):
                change_screen("Kayıt ol")
            if codes_ready and st.button("Şifremi unuttum", width="stretch"):
                change_screen("Kod gönder")
        if st.button("Kayıt kodum var", type="tertiary"):
            change_screen("Kodu doğrula")
    elif screen != "Giriş yap":
        if st.button("Girişe dön", type="tertiary"):
            change_screen("Giriş yap")


def login_screen() -> None:
    st.title("UstaGözü", icon=":material/verified_user:")
    st.markdown("**Önce güvenlik, sonra çözüm.** — Ev ve iş yerindeki cihaz arızalarında tehlikeyi durduran, yalnızca üretici kılavuzuna dayanan akıllı bakım asistanı.")

    # İnsanların standart AI yerine neden UstaGözü'nü seçeceğini gösteren sade 3 kart
    grid = st.grid(3)
    with grid.cell():
        with st.container(border=True, height="stretch"):
            st.markdown(":red[:material/gpp_bad:] **Kırmızı Çizgi Kalkanı**")
            st.caption("Duman, gaz, şişmiş pil ve yüksek voltajda AI'dan bağımsız durdurma.")
    with grid.cell():
        with st.container(border=True, height="stretch"):
            st.markdown(":blue[:material/menu_book:] **Sayfa Numaralı Kılavuz**")
            st.caption("Tahmin yok: her öneri gerçek üretici belgesi ve sayfasıyla gelir.")
    with grid.cell():
        with st.container(border=True, height="stretch"):
            st.markdown(":green[:material/description:] **Tek Tıkla Servis Raporu**")
            st.caption("Belirtiler ve denenen adımlar teknisyene hazır özet olarak indirilir.")

    st.space("small")
    if st.button("Hızlı Dene (Demo Modu)", icon=":material/play_arrow:", type="primary", width="stretch", key="demo_start"):
        start_demo()
        st.rerun()
    st.caption("Kayıt gerekmez: yerel kılavuz RAG ve kod tabanlı güvenlik motoru anında açılır.")

    if db is not None:
        st.subheader(state.get("screen", "Giriş yap"))
        account_form(db)
    else:
        with st.expander("Hesapla giriş yap (Supabase bağlantısı kurulduğunda)", icon=":material/login:"):
            st.caption("Kalıcı hesaplar için `.streamlit/secrets.toml` içine Supabase ayarları eklenmelidir.")
            account_form(db)


def logout() -> None:
    message = "Çıkış yapıldı."
    if "token" in state and "db" in state:
        try:
            state.db.logout(state.token)
        except AuthError:
            message = "Yerel oturum kapatıldı."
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
        st.markdown("### :material/verified_user: UstaGözü")
        st.caption("Önce güvenlik, sonra çözüm.")
        if state.get("demo"):
            st.badge("Demo modu · Yerel motor", icon=":material/science:", color="orange")
        st.space("small")
        st.button("Çıkış yap", key="logout", icon=":material/logout:", on_click=logout, width="stretch")

    page = st.navigation(
        [
            st.Page("app_pages/asistan.py", title="Bakım Asistanı", icon=":material/build_circle:", default=True),
            st.Page("app_pages/cihazlarim.py", title="Cihaz Oturumları", icon=":material/devices:"),
            st.Page("app_pages/kilavuzlar.py", title="Üretici Kılavuzları", icon=":material/menu_book:"),
        ]
    )
else:
    page = st.navigation([st.Page(login_screen, title="Giriş · UstaGözü")])

try:
    page.run()
except Problem as error:
    st.warning(str(error), icon=":material/warning:")

st.caption("UstaGözü yetkili teknik servis yerine geçmez. Şüpheli veya tehlikeli durumlarda cihaza müdahale etmeyin.")
