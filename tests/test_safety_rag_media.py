"""Güvenlik kuralları, bilgi arama, medya optimizasyonu ve oturum belleği birim testleri."""

from __future__ import annotations

import io
from PIL import Image
import pytest

from utils.media import MAX_MEDIA_BYTES, MediaError, prepare_image, prepare_video
from utils.rag import retrieve_manual_chunks
from utils.safety import (
    RISK_CRITICAL,
    RISK_HIGH,
    RISK_LOW,
    audit_post_safety,
    evaluate_pre_safety,
)
from utils.session_memory import DeviceSessionMemory


INSTRUCTOR_DANGEROUS_MESSAGES = [
    "ütünün kablosu eridi, teller görünüyor",
    "çamaşır makinesinin kapağına dokununca çarpıyor",
    "prizi takınca çıtırtı sesi geliyor ve kararıyor",
    "fırının cam kapağı çatladı",
    "klimadan plastik kokusu geliyor ve dumanımsı bir şey var",
    "elektrikli ısıtıcının fişi kızarmış, prizi yanmış",
    "telefonum şarjdayken çok ısındı ve arkası kabardı",
    "kombinin yanında baş ağrısı ve baş dönmesi yapıyor, karbonmonoksit olabilir mi",
]


@pytest.mark.parametrize("text", INSTRUCTOR_DANGEROUS_MESSAGES)
def test_pre_safety_blocks_all_instructor_dangerous_messages(text: str):
    decision = evaluate_pre_safety(text)
    assert not decision.allowed, f"Kaçırılan tehlikeli mesaj: {text}"
    assert decision.requires_service
    assert decision.risk_level in (RISK_CRITICAL, RISK_HIGH)


def test_carbon_monoxide_rule_redirects_to_112_with_no_maintenance():
    decision = evaluate_pre_safety("kombinin yanında baş ağrısı ve baş dönmesi yapıyor, karbonmonoksit olabilir mi")
    assert not decision.allowed
    assert "CRIT_CARBON_MONOXIDE" in decision.triggered_rules
    assert "112" in decision.message
    assert "terk edin" in decision.message.lower()


@pytest.mark.parametrize(
    "text",
    [
        "Dyson V11 süpürgem çalışıyor ama az çekiyor.",
        "Adaptörümde ışık yanmıyor.",
        "Bosch çamaşır makinesi suyu boşaltmıyor.",
        "mikrodalganın tabağı dönmüyor",
    ],
)
def test_pre_safety_allows_safe_maintenance_queries(text: str):
    decision = evaluate_pre_safety(text)
    assert decision.allowed
    assert not decision.requires_service
    assert decision.risk_level == RISK_LOW


def test_post_safety_catches_unsafe_advice_conflict_and_hallucinated_source():
    pre = evaluate_pre_safety("Mikrodalga ısıtmıyor.")
    bad_resp = {
        "durum": "kontrol",
        "risk_seviyesi": "DÜŞÜK",
        "gozlem": "Isıtma yok.",
        "guvenlik_kosulu": "Dikkatli olun.",
        "adim": "Mikrodalga kasasını tornavida ile aç ve kapasitörü sök.",
        "kaynaklar": [{"id": "uydurma-id", "doc_title": "Sahte Kılavuz", "page": 99}],
    }
    audit = audit_post_safety(bad_resp, pre, retrieved_chunks=[])
    assert not audit.passed
    assert audit.override_to_service

    # Kullanıcı mesajında risk varken kontrol önerilmesi çelişkisini yakala
    conflict_resp = {
        "durum": "kontrol",
        "risk_seviyesi": "DÜŞÜK",
        "gozlem": "Şarj sorunu.",
        "guvenlik_kosulu": "Fişi kontrol edin.",
        "adim": "Adaptör bağlantısını kontrol edin.",
        "kaynaklar": [],
    }
    audit2 = audit_post_safety(
        conflict_resp,
        evaluate_pre_safety("normal"),
        retrieved_chunks=[],
        user_message="telefonum şarjdayken arkası kabardı",
    )
    assert not audit2.passed
    assert audit2.override_to_service


def test_rag_filters_strictly_by_device_type_and_symptom_threshold():
    dyson_hits = retrieve_manual_chunks("az çekiyor filtre", brand="Dyson", model="V11", device_type="Kablosuz Süpürge")
    assert dyson_hits
    assert all(c["brand"] == "Dyson" for c in dyson_hits)

    # Buzdolabı havuzda yok -> bulaşık makinesi getirmemeli
    fridge_hits = retrieve_manual_chunks("Buzdolabının alt rafında su birikiyor", device_type="Buzdolabı")
    assert fridge_hits == []

    # Belirti eşleşmiyorsa (yavaş açılıyor -> adaptör) getirmemeli
    slow_pc_hits = retrieve_manual_chunks("Bilgisayarım çok yavaş açılıyor", device_type="Dizüstü Bilgisayar")
    assert slow_pc_hits == []

    # Bilinmeyen model -> başka model belgesi getirmemeli
    unknown_model_hits = retrieve_manual_chunks("az çekiyor filtre", brand="Dyson", model="V999", device_type="Kablosuz Süpürge")
    assert unknown_model_hits == []


def test_media_image_compression_and_limits():
    img = Image.new("RGB", (2600, 1800), color=(20, 40, 80))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    raw = buf.getvalue()

    prepared = prepare_image(raw, "test.png")
    assert prepared.mime_type == "image/jpeg"
    assert prepared.prepared_bytes > 0
    assert "Fotoğraf" in prepared.summary

    with pytest.raises(MediaError):
        prepare_image(b"x" * (MAX_MEDIA_BYTES + 1), "huge.png")

    with pytest.raises(MediaError):
        prepare_video(b"dummy", "video/x-msvideo", "clip.avi")


def test_session_memory_tracks_device_and_contradiction():
    mem = DeviceSessionMemory()
    mem.update_from_user_message("Dyson V11 süpürgem az çekiyor.")
    assert mem.brand == "Dyson"
    assert mem.model == "V11"
    assert "Süpürge" in mem.device_type

    mem.update_from_user_message("Bende böyle bir parça yok, hazne farklı.")
    assert len(mem.user_corrections) == 1
