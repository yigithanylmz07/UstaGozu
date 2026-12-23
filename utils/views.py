"""UstaGözü ortak arayüz bileşenleri."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
import streamlit as st


RISK_BADGE_MAP = {
    "DÜŞÜK": ("green", ":material/verified_user:", "Düşük risk"),
    "ORTA": ("orange", ":material/warning:", "Dikkat gerektirir"),
    "YÜKSEK": ("red", ":material/gpp_maybe:", "Yüksek risk — uzman işi"),
    "KRİTİK": ("red", ":material/gpp_bad:", "Tehlike — müdahaleyi durdurun"),
}

STATUS_BADGE_MAP = {
    "kontrol": ("green", ":material/build:", "Güvenli adım"),
    "soru": ("orange", ":material/help:", "Bilgi bekleniyor"),
    "servis": ("red", ":material/support_agent:", "Yetkili servis gerekli"),
    "tamam": ("green", ":material/task_alt:", "Tamamlandı"),
}


def build_service_report_text(resp: dict, memory_dict: dict | None = None) -> str:
    """Teknisyen veya yetkili servise gösterilmek üzere sade özet raporu üretir."""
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
        f"Risk: {resp.get('risk_seviyesi', '-')} | Durum: {resp.get('durum', '-')}",
        "",
        "Belirtiler:",
        *(f"- {s}" for s in (symptoms or [resp.get("gozlem", "-")])),
        "",
        "Denenen Adımlar:",
        *(f"- {t}" for t in (tried or ["Uygulanmadı / güvenlik nedeniyle durduruldu."])),
    ]
    if corrections:
        lines.extend(["", "Kullanıcı Notları:", *(f"- {c}" for c in corrections)])
    lines.extend([
        "",
        "Güvenlik Notu:",
        resp.get("guvenlik_kosulu", "-"),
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
    """Yanıtı sade ve doğal bir yapıda gösterir."""
    risk = str(resp.get("risk_seviyesi", "ORTA")).upper()
    durum = str(resp.get("durum", "soru")).lower()

    render_risk_badge(risk, durum)

    if durum == "servis":
        st.error(
            resp.get("guvenlik_kosulu", "Güvenlik nedeniyle cihaza müdahale etmeyin."),
            title="Önce güvenlik — İşlem durduruldu",
            icon=":material/gpp_bad:",
        )
    elif risk == "ORTA":
        st.warning(resp.get("guvenlik_kosulu", ""), title="Güvenlik koşulu", icon=":material/warning:")
    else:
        st.info(resp.get("guvenlik_kosulu", ""), title="Başlamadan önce", icon=":material/shield:")

    with st.container(border=True):
        st.markdown(f"**Durum özeti:** {resp.get('gozlem', '-')}")
        st.markdown(f"**Yapılacak adım:** {resp.get('adim', '-')}")
        if soru := resp.get("eksik_bilgi_sorusu"):
            st.markdown(f"**Soru:** {soru}")

    sources = resp.get("kaynaklar") or []
    if sources:
        for src in sources:
            page_str = f" · Sayfa {src['page']}" if src.get("page") else ""
            kind_str = (
                "Resmi destek özeti"
                if src.get("source_type") == "official_support_summary"
                else "Genel güvenlik bilgisi"
            )
            st.caption(
                f":material/menu_book: **{src.get('doc_title')}** ({kind_str}{page_str}) · "
                f"{src.get('section', '')} — [Destek sayfası]({src.get('source_url', '#')})"
            )

    if steps:
        with st.expander(f"Kontrol detayları ({len(steps)} adım)", icon=":material/checklist:"):
            for step in steps:
                s_label = step["label"] if isinstance(step, dict) else step.label
                s_detail = step["detail"] if isinstance(step, dict) else step.detail
                st.caption(f"• **{s_label}** — {s_detail}")

    if durum == "servis" and memory_dict is not None:
        report_txt = build_service_report_text(resp, memory_dict)
        st.download_button(
            "Teknisyen için servis özeti indir",
            data=report_txt,
            file_name="ustagozu_servis_raporu.txt",
            mime="text/plain",
            icon=":material/download:",
            key=f"dl_report_{msg_id}",
        )
