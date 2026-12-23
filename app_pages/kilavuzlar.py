"""UstaGözü Üretici Kılavuzları — Desteklenen cihaz belgeleri ve bakım sınırları."""

from __future__ import annotations

import streamlit as st

from utils.rag import list_supported_devices, load_manuals

st.title("Kılavuz Arşivi")
st.caption("Sistemde yalnızca aşağıda listelenen doğrulanmış üretici belgeleri ve güvenlik sınırları kullanılır.")

supported = list_supported_devices()
manuals = load_manuals()

query = st.text_input(
    "Kılavuzlarda ara",
    placeholder="Marka, model veya belirti yazın (örn. Dyson, filtre, kombi)...",
    key="manual_search",
)

st.subheader("Desteklenen Cihaz Kapsamı")
for dev in supported:
    if query and query.lower() not in f"{dev['brand']} {dev['model']} {dev['device_type']} {dev['doc_title']}".lower():
        continue
    with st.container(border=True):
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        with c1:
            st.markdown(f"**{dev['brand']} {dev['model']}** — {dev['device_type']}")
            st.caption(f"Belge: {dev['doc_title']}")
        with c2:
            if dev["user_allowed"]:
                st.badge("Kullanıcı Bakımı Açık", icon=":material/check_circle:", color="green")
            else:
                st.badge("Yalnızca Yetkili Servis", icon=":material/gpp_bad:", color="red")

st.subheader("Kılavuz Parçaları ve Güvenlik Uyarıları")
for chunk in manuals:
    haystack = f"{chunk['brand']} {chunk['model']} {chunk['section']} {chunk['content']} {chunk['safety_warning']}".lower()
    if query and query.lower() not in haystack:
        continue
    with st.container(border=True):
        page_label = f" (Sayfa {chunk['page']})" if chunk.get("page") else " (Genel / Özet)"
        st.markdown(f"**{chunk['doc_title']}** · *{chunk['section']}*{page_label}")
        if note := chunk.get("verification_note"):
            st.caption(note)
        st.warning(chunk["safety_warning"], title="Güvenlik Uyarısı", icon=":material/warning:")
        st.markdown(chunk["content"])
        st.link_button("Resmi Üretici Desteği", chunk["source_url"], icon=":material/open_in_new:")
