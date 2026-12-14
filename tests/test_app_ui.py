"""Streamlit AppTest arayüz ve sayfa geçiş testleri."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_app_demo_flow_and_pages():
    at = AppTest.from_file("../app.py", default_timeout=10).run()
    assert not at.exception

    # Demo modunu başlat
    at.button(key="demo_start").click().run()
    assert not at.exception
    assert at.session_state["demo"] is True

    # Güvenli bakım sorusu gönder
    at.chat_input(key="assistant_chat_input").set_value("Dyson V11 süpürgem az çekiyor.").run()
    assert not at.exception
    assert len(at.session_state["messages"]) == 2
    last_resp = at.session_state["messages"][-1]["structured"]
    assert last_resp["durum"] == "kontrol"
    assert last_resp["kaynaklar"]

    # Tehlikeli mesaj gönder -> servis yönlendirmesi
    at.chat_input(key="assistant_chat_input").set_value("Cihazdan duman ve yanık kokusu geliyor.").run()
    assert not at.exception
    risk_resp = at.session_state["messages"][-1]["structured"]
    assert risk_resp["durum"] == "servis"
    assert risk_resp["risk_seviyesi"] == "KRİTİK"

    # Cihaz Oturumları sayfasına geç
    at.switch_page("app_pages/cihazlarim.py").run()
    assert not at.exception

    # Üretici Kılavuzları sayfasına geç
    at.switch_page("app_pages/kilavuzlar.py").run()
    assert not at.exception
