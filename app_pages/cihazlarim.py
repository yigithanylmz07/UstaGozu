"""UstaGözü Cihaz Oturumları — Kayıtlı cihaz arıza geçmişi ve oturum belleği."""

from __future__ import annotations

import streamlit as st

from utils.data import remove, request
from utils.views import render_risk_badge

st.title("Cihaz Oturumları")
st.caption("Kayıtlı cihazlarınızın belirtilerini, denenen güvenli adımları ve risk durumlarını görüntüleyin.")

sessions = request("device_sessions")
if not sessions:
    st.info("Henüz kaydedilmiş bir cihaz oturumu yok. Bakım Asistanı üzerinden görüşmeyi kaydedebilirsiniz.", icon=":material/devices:")
    st.stop()

risk_filter = st.segmented_control(
    "Risk filtresi",
    ["Tümü", "DÜŞÜK", "ORTA", "YÜKSEK", "KRİTİK"],
    default="Tümü",
    key="session_risk_filter",
)

filtered = [
    item for item in sessions
    if risk_filter in (None, "Tümü") or item.get("risk_level") == risk_filter
]

if not filtered:
    st.caption("Seçilen risk seviyesinde kayıt bulunamadı.")
    st.stop()

for item in filtered:
    sid = item.get("id", "")
    with st.container(border=True):
        top_left, top_right = st.columns([4, 1], vertical_alignment="center")
        with top_left:
            st.subheader(item.get("title", "Cihaz Oturumu"))
            render_risk_badge(item.get("risk_level", "DÜŞÜK"), item.get("status", "soru"))
        with top_right:
            if st.button("Sil", icon=":material/delete:", key=f"del_session_{sid}", width="stretch"):
                remove("device_sessions", id=sid)
                st.rerun()

        mem = item.get("memory_json") or {}
        if symptoms := mem.get("symptoms"):
            st.markdown("**Belirtiler:** " + " · ".join(symptoms[-3:]))
        if tried := mem.get("tried_steps"):
            st.markdown("**Denenen adımlar:** " + " → ".join(t.get("step", "") for t in tried[-3:]))
        if corrections := mem.get("user_corrections"):
            st.caption("Kullanıcı düzeltmeleri: " + " | ".join(corrections))
