"""UstaGözü ortak arayüz bileşenleri (erişilebilir renk+metin+ikon rozetleri, yanıt kartları ve servis raporu)."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
import streamlit as st


RISK_BADGE_MAP = {
    "DÜŞÜK": ("green", ":material/verified_user:", "Düşük Risk"),
    "ORTA": ("orange", ":material/warning:", "Orta Risk — Dikkat"),
    "YÜKSEK": ("red", ":material/gpp_maybe:", "Yüksek Risk — Uzman Gerekli"),
    "KRİTİK": ("red", ":material/gpp_bad:", "Kritik Risk — Müdahaleyi Durdurun"),
}

STATUS_BADGE_MAP = {
    "kontrol": ("green", ":material/build:", "Güvenli Kontrol Adımı"),
    "soru": ("orange", ":material/help:", "Ek Bilgi Gerekli"),
    "servis": ("red", ":material/support_agent:", "Yetkili Servise Yönlendirildi"),
    "tamam": ("green", ":material/task_alt:", "Bakım Tamamlandı"),
}


def build_service_report_text(resp: dict, memory_dict: dict | None = None) -> str:
    """Teknisyen veya yetkili servise gösterilmek üzere sade, hazır özet raporu üretir."""
    mem = memory_dict or {}
    now_tr = datetime.now(timezone(timedelta(hours=3))).strftime("%d.%m.%Y %H:%M")
    brand = resp.get("marka") or mem.get("brand") or "Belirtilmedi"
    model = resp.get("model") or mem.get("model") or "Belirtilmedi"
    dtype = resp.get("cihaz_turu") or mem.get("device_type") or "Belirtilmedi"
    symptoms = mem.get("symptoms") or []
    tried = [t.get("step", "") for t in (mem.get("tried_steps") or []) if t.get("step")]
    corrections = mem.get("user_corrections") or []

    lines = [
        "=== USTAGÖZÜ SERVİS ÖN RAPORU ===",
        f"Tarih: {now_tr} (TR)",
        f"Cihaz Türü: {dtype}",
        f"Marka / Model: {brand} / {model}",
        f"Risk Seviyesi: {resp.get('risk_seviyesi', '-')} | Durum: {resp.get('durum', '-')}",
        "",
        "Gözlemlenen Belirtiler:",
        *(f"- {s}" for s in (symptoms or [resp.get("gozlem", "-")])),
        "",
        "Denenen Kullanıcı Seviyesi Adımlar:",
        *(f"- {t}" for t in (tried or ["Henüz adım uygulanmadı (veya güvenlik nedeniyle durduruldu)."])),
    ]
    if corrections:
        lines.extend(["", "Kullanıcı Notları / Düzeltmeleri:", *(f"- {c}" for c in corrections)])
    lines.extend([
        "",
        "Güvenlik Değerlendirmesi:",
        resp.get("guvenlik_kosulu", "-"),
        "",
        "Not: Bu rapor UstaGözü güvenlik ön değerlendirmesiyle oluşturulmuştur.",
    ])
    return "\n".join(lines)


def render_risk_badge(risk_level: str, status: str) -> None:
    r_color, r_icon, r_text = RISK_BADGE_MAP.get(risk_level, ("orange", ":material/info:", risk_level))
    s_color, s_icon, s_text = STATUS_BADGE_MAP.get(status, ("blue", ":material/info:", status))
    with st.container(horizontal=True):
        st.badge(r_text, icon=r_icon, color=r_color)
        st.badge(s_text, icon=s_icon, color=s_color)


def render_structured_response(
    resp: dict,
    steps: list | None = None,
    latency: float | None = None,
    memory_dict: dict | None = None,
    msg_id: str = "live",
) -> None:
    """Ajan yanıtını güvenlik koşulu, gözlem, tek adım ve doğrulanmış kaynaklarla gösterir."""
    risk = str(resp.get("risk_seviyesi", "ORTA")).upper()
    durum = str(resp.get("durum", "soru")).lower()

    render_risk_badge(risk, durum)

    if steps:
        label = f"Ajan Denetim Akışı ({len(steps)} aşama" + (f" · {latency:.2f} sn" if latency is not None else "") + ")"
        with st.status(label, type="compact", state="complete"):
            for step in steps:
                s_label = step["label"] if isinstance(step, dict) else step.label
                s_role = step["role"] if isinstance(step, dict) else step.role
                s_detail = step["detail"] if isinstance(step, dict) else step.detail
                with st.status(f"{s_role}: {s_label}", type="step", state="complete"):
                    st.markdown(s_detail)

    if durum == "servis":
        st.error(
            resp.get("guvenlik_kosulu", "Güvenlik nedeniyle cihaza müdahale etmeyin."),
            title="Önce Güvenlik — İşlem Durduruldu",
            icon=":material/gpp_bad:",
        )
    elif risk == "ORTA":
        st.warning(resp.get("guvenlik_kosulu", ""), title="Güvenlik Koşulu", icon=":material/warning:")
    else:
        st.info(resp.get("guvenlik_kosulu", ""), title="Güvenlik Koşulu", icon=":material/shield:")

    with st.container(border=True):
        st.markdown(f":material/visibility: **Gözlem:** {resp.get('gozlem', '-')}")
        st.markdown(f":material/arrow_forward: **Sonraki Adım:** {resp.get('adim', '-')}")
        if soru := resp.get("eksik_bilgi_sorusu"):
            st.markdown(f":material/help_outline: **Yanıtınız Bekleniyor:** {soru}")

    sources = resp.get("kaynaklar") or []
    if sources:
        with st.container(border=True):
            st.caption(":material/menu_book: **Doğrulanmış Üretici Kılavuzu Kaynakları**")
            for src in sources:
                st.markdown(
                    f"- **{src.get('doc_title')}** — *{src.get('section', '')}* "
                    f":blue-badge[Sayfa {src.get('page', '?')}] · [Resmi Kaynak]({src.get('source_url', '#')})"
                )
    elif durum == "kontrol":
        st.caption(":material/info: Bu öneri için yerel üretici kılavuzu sayfası eşleşmedi.")

    if durum == "servis" and memory_dict is not None:
        report_txt = build_service_report_text(resp, memory_dict)
        st.download_button(
            "Teknisyen İçin Servis Ön Raporu İndir",
            data=report_txt,
            file_name="ustagozu_servis_raporu.txt",
            mime="text/plain",
            icon=":material/download:",
            key=f"dl_report_{msg_id}",
        )
