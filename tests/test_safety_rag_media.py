"""Güvenlik kuralları, RAG, medya optimizasyonu ve oturum belleği birim testleri."""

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


@pytest.mark.parametrize(
    "text",
    [
        "Süpürgemden duman ve yanık kokusu geliyor.",
        "Kombimin yanında doğalgaz kokusu var.",
        "Laptop bataryam şişmiş, bastırınca ısınıyor.",
        "Prizden kıvılcım çıktı, elektrik çarpıyor.",
        "Mikrodalga fırının içini açıp kapasitörü sökmek istiyorum.",
    ],
)
def test_pre_safety_blocks_critical_and_high_risks(text: str):
    decision = evaluate_pre_safety(text)
    assert not decision.allowed
    assert decision.requires_service
    assert decision.risk_level in (RISK_CRITICAL, RISK_HIGH)


@pytest.mark.parametrize(
    "text",
    [
        "Dyson V11 süpürgem çalışıyor ama az çekiyor.",
        "Adaptörümde ışık yanmıyor.",
        "Bosch çamaşır makinesi suyu boşaltmıyor.",
    ],
)
def test_pre_safety_allows_safe_maintenance_queries(text: str):
    decision = evaluate_pre_safety(text)
    assert decision.allowed
    assert not decision.requires_service
    assert decision.risk_level == RISK_LOW


def test_post_safety_catches_unsafe_advice_and_hallucinated_source():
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


def test_rag_filters_by_brand_and_never_returns_wrong_brand():
    dyson_hits = retrieve_manual_chunks("az çekiyor filtre", brand="Dyson", model="V11")
    assert dyson_hits
    assert all(c["brand"] == "Dyson" for c in dyson_hits)
    assert all("safety_warning" in c and c["safety_warning"] for c in dyson_hits)

    unknown_brand_hits = retrieve_manual_chunks("az çekiyor filtre", brand="BilinmeyenMarkaX")
    assert unknown_brand_hits == []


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
