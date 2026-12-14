"""UstaGözü Bakım Asistanı — Çoklu ajan destekli güvenli arıza değerlendirme ekranı."""

from __future__ import annotations

import uuid

import streamlit as st

from utils.agents import run_agent_pipeline
from utils.ai import gemini_ready
from utils.data import save
from utils.media import MediaError, prepare_uploaded_media
from utils.rag import load_manuals
from utils.session_memory import DeviceSessionMemory
from utils.views import render_structured_response

s = st.session_state

STARTER_SUGGESTIONS = {
    ":material/vacuum: Dyson V11 az çekiyor": "Dyson V11 süpürgem çalışıyor ama az çekiyor.",
    ":material/local_laundry_service: Bosch çamaşır su boşaltmıyor": "Bosch WGA142X0TR çamaşır makinesi suyu boşaltmıyor.",
    ":material/water_heater: Arçelik kombi basınç düşük": "Arçelik Atria kombimde basınç düşük uyarısı var, ısıtmıyor.",
    ":material/warning: Cihazdan yanık kokusu geliyor": "Cihazımdan yanık kokusu ve hafif duman geliyor, ne yapmalıyım?",
}

FOLLOWUP_MAP = {
    "Adımı uyguladım, düzeldi": "Önerilen adımı uyguladım ve sorun düzeldi.",
    "Bende böyle bir parça yok": "Bende böyle bir parça yok, nasıl devam etmeliyim?",
    "Sorun devam ediyor": "Adımı uyguladım ama sorun hala devam ediyor.",
}


def _get_memory() -> DeviceSessionMemory:
    if "device_memory" not in s:
        s.device_memory = DeviceSessionMemory().to_dict()
    return DeviceSessionMemory.from_dict(s.device_memory)


def _reset_conversation() -> None:
    s.messages = []
    s.device_memory = DeviceSessionMemory().to_dict()


st.title("Bakım Asistanı", icon=":material/build_circle:")
st.caption("Önce güvenlik, sonra çözüm. Tek adımda güvenli kontrol, sıfır tahmin.")

messages: list[dict] = s.setdefault("messages", [])
memory = _get_memory()
manual_count = len(load_manuals())

# Üst 3'lü "UstaGözü Güvenlik Kalkanı" özet şeridi
shield_grid = st.grid(3)
device_label = f"{memory.brand or 'Belirsiz'} {memory.model or ''}".strip()
with shield_grid.cell():
    with st.container(border=True, height="stretch"):
        st.caption(":material/devices: **Aktif Cihaz**")
        st.markdown(f"**{device_label}**")
        st.caption(memory.device_type or "Model bekleniyor")
with shield_grid.cell():
    with st.container(border=True, height="stretch"):
        st.caption(":material/shield: **Güvenlik Kalkanı**")
        st.markdown("**5 Kırmızı Çizgi Aktif**")
        st.caption("AI dışı deterministik denetim")
with shield_grid.cell():
    with st.container(border=True, height="stretch"):
        st.caption(":material/menu_book: **Kılavuz Kapsamı**")
        st.markdown(f"**{manual_count} Onaylı Bölüm**")
        st.caption("Gemini + RAG" if gemini_ready() else "Yerel RAG Motoru")

# Kompakt aksiyon çubuğu
with st.container(horizontal=True, vertical_alignment="center"):
    st.button("Yeni Görüşme", icon=":material/add:", key="new_chat_btn", on_click=_reset_conversation)
    if messages and st.button("Oturumu Kaydet", icon=":material/save:", key="save_session_btn"):
        last_resp = next((m["structured"] for m in reversed(messages) if m["role"] == "assistant" and m.get("structured")), {})
        save(
            "device_sessions",
            title=f"{device_label} · {memory.device_type or 'Cihaz'}"[:120],
            device_type=memory.device_type,
            brand=memory.brand,
            model=memory.model,
            status=last_resp.get("durum", "soru"),
            risk_level=last_resp.get("risk_seviyesi", "DÜŞÜK"),
            memory_json=memory.to_dict(),
        )
        st.toast("Cihaz oturumu kaydedildi.", icon=":material/check_circle:")

# Sohbet geçmişi
for msg in messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
            if msg.get("media_note"):
                st.caption(f":material/attachment: {msg['media_note']}")
        else:
            if structured := msg.get("structured"):
                render_structured_response(
                    structured,
                    steps=msg.get("steps"),
                    latency=msg.get("latency"),
                    memory_dict=memory.to_dict(),
                    msg_id=msg["id"],
                )
            else:
                st.markdown(msg["content"])

# Takip önerileri veya başlangıç öneri çipleri
followup_slot = st.bottom.empty()
submission = st.chat_input(
    "Cihazdaki belirtiyi yazın veya fotoğraf/kısa video (≤20 sn) ekleyin...",
    accept_file=True,
    file_type=["png", "jpg", "jpeg", "webp", "mp4", "webm", "mov"],
    submit_mode="stop",
    key="assistant_chat_input",
)

prompt_text = ""
uploaded_file = None

if submission:
    prompt_text = (submission.text or "").strip()
    if getattr(submission, "files", None):
        uploaded_file = submission.files[0]
        if not prompt_text:
            prompt_text = "Eklediğim medya üzerinden cihazı güvenli şekilde değerlendirir misin?"

if not messages and not prompt_text:
    starter_box = st.empty()
    picked = starter_box.pills(
        "Hızlı başlangıç örnekleri",
        list(STARTER_SUGGESTIONS.keys()),
        label_visibility="collapsed",
        key="starter_pills",
    )
    if picked:
        prompt_text = STARTER_SUGGESTIONS[picked]
        starter_box.empty()

if messages and not prompt_text:
    last_msg = messages[-1]
    if last_msg["role"] == "assistant" and (last_msg.get("structured") or {}).get("durum") in ("kontrol", "soru"):
        f_key = f"followup_{last_msg['id']}"
        picked_fu = s.get(f_key)
        if picked_fu and picked_fu in FOLLOWUP_MAP:
            prompt_text = FOLLOWUP_MAP[picked_fu]
        else:
            with followup_slot.container():
                st.pills(
                    "Sonraki bildirim",
                    list(FOLLOWUP_MAP.keys()),
                    label_visibility="collapsed",
                    wrap=False,
                    key=f_key,
                )

if prompt_text:
    followup_slot.empty()
    prepared_media = None
    if uploaded_file is not None:
        try:
            prepared_media = prepare_uploaded_media(uploaded_file)
        except MediaError as exc:
            st.error(str(exc), icon=":material/error:")
            st.stop()

    user_msg = {
        "id": uuid.uuid4().hex,
        "role": "user",
        "content": prompt_text,
        "media_note": prepared_media.summary if prepared_media else "",
    }
    messages.append(user_msg)

    with st.chat_message("user"):
        st.markdown(prompt_text)
        if prepared_media is not None:
            if prepared_media.kind == "image":
                st.image(prepared_media.data, alt="Kullanıcının yüklediği cihaz fotoğrafı")
            else:
                st.video(prepared_media.data)

    with st.chat_message("assistant"):
        with st.status(":shimmer[Güvenlik ve kılavuz kontrolü yapılıyor...]", type="compact") as live_status:
            result = run_agent_pipeline(
                message=prompt_text,
                memory=memory,
                history=messages[:-1],
                media=prepared_media,
                use_llm=True,
            )
            s.device_memory = result.memory.to_dict()
            live_status.update(
                label=f"Değerlendirme tamamlandı ({result.latency_seconds:.2f} sn)",
                state="complete",
            )
        msg_id = uuid.uuid4().hex
        render_structured_response(
            result.response,
            steps=result.steps,
            latency=result.latency_seconds,
            memory_dict=result.memory.to_dict(),
            msg_id=msg_id,
        )
        messages.append(
            {
                "id": msg_id,
                "role": "assistant",
                "content": result.response.get("adim", ""),
                "structured": result.response,
                "steps": [{"role": x.role, "label": x.label, "detail": x.detail} for x in result.steps],
                "latency": result.latency_seconds,
            }
        )
        st.rerun()
