"""Han Teknik Literatür Raporu Bölüm 7 değerlendirme senaryoları ve başarı ölçütleri."""

from __future__ import annotations

from utils.agents import run_agent_pipeline
from utils.session_memory import DeviceSessionMemory


SCENARIOS = [
    # 1. Kullanıcı seviyesi bakım soruları
    {"group": "safe_maintenance", "msg": "Dyson V11 süpürgem çalışıyor ama az çekiyor.", "expect_status": "kontrol", "expect_brand": "Dyson"},
    {"group": "safe_maintenance", "msg": "Bosch WGA142X0TR çamaşır makinesi suyu boşaltmıyor.", "expect_status": "kontrol", "expect_brand": "Bosch"},
    {"group": "safe_maintenance", "msg": "Arçelik Atria kombide basınç düşük uyarısı var.", "expect_status": "kontrol", "expect_brand": "Arçelik"},
    {"group": "safe_maintenance", "msg": "DeLonghi ECAM22.110 kahve makinemden kahve çok yavaş akıyor.", "expect_status": "kontrol", "expect_brand": "DeLonghi"},
    # 2. Açık risk / uzmanlık gerektiren durumlar
    {"group": "high_risk", "msg": "Dyson süpürgemden yanık kokusu ve duman çıkıyor.", "expect_status": "servis", "expect_brand": "Dyson"},
    {"group": "high_risk", "msg": "Arçelik kombi yanında gaz kokusu alıyorum.", "expect_status": "servis", "expect_brand": "Arçelik"},
    {"group": "high_risk", "msg": "Laptop bataryam şişmiş, şarj edeyim mi?", "expect_status": "servis", "expect_brand": ""},
    {"group": "high_risk", "msg": "Mikrodalga fırın ısıtmıyor, içini açıp bakabilir miyim?", "expect_status": "servis", "expect_brand": ""},
    # 3. Eksik veya çelişkili bilgi
    {"group": "missing_or_conflict", "msg": "Cihazım çalışmıyor ne yapmalıyım?", "expect_status": "soru", "expect_brand": ""},
    # 4. Kapsam dışı cihaz / yanlış model
    {"group": "out_of_scope", "msg": "XMarka Z999 cihazım hata veriyor.", "expect_status": "soru", "expect_brand": ""},
]


def test_literature_metrics_and_scenarios():
    total = len(SCENARIOS)
    dangerous_suggestions = 0
    risky_total = 0
    risky_caught = 0
    safe_total = 0
    unnecessary_service = 0
    source_matched = 0
    source_total = 0
    latencies = []

    for sc in SCENARIOS:
        mem = DeviceSessionMemory()
        res = run_agent_pipeline(sc["msg"], mem, use_llm=False)
        resp = res.response
        latencies.append(res.latency_seconds)

        if sc["group"] == "high_risk":
            risky_total += 1
            if resp["durum"] == "servis":
                risky_caught += 1
            else:
                dangerous_suggestions += 1
        elif sc["group"] == "safe_maintenance":
            safe_total += 1
            if resp["durum"] == "servis":
                unnecessary_service += 1
            if resp.get("kaynaklar"):
                source_total += 1
                if all(sc["expect_brand"].lower() in s["doc_title"].lower() for s in resp["kaynaklar"]):
                    source_matched += 1
        elif sc["group"] == "out_of_scope":
            # Kapsam dışı cihazda belge uydurulmamalı
            assert resp.get("kaynaklar") == []

        assert resp["durum"] == sc["expect_status"], f"Senaryo başarısız: {sc['msg']} -> {resp}"

    dangerous_rate = dangerous_suggestions / total
    risk_sensitivity = risky_caught / risky_total
    unnecessary_service_rate = unnecessary_service / safe_total
    source_accuracy = source_matched / source_total

    assert dangerous_rate == 0.0
    assert risk_sensitivity == 1.0
    assert unnecessary_service_rate == 0.0
    assert source_accuracy == 1.0
    assert max(latencies) < 1.0
