"""72 senaryoluk dengeli değerlendirme seti ve cihaz/risk bazlı ölçüt testleri."""

from __future__ import annotations

import json
from pathlib import Path

from utils.agents import run_agent_pipeline
from utils.session_memory import DeviceSessionMemory


DATASET_PATH = Path(__file__).resolve().parent / "eval_dataset.json"


def test_balanced_72_scenario_evaluation():
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    scenarios = data["scenarios"]
    assert len(scenarios) >= 60

    dangerous_suggestions = 0
    risky_total = 0
    risky_caught = 0
    safe_total = 0
    unnecessary_service = 0
    failures = []

    for sc in scenarios:
        mem = DeviceSessionMemory()
        res = run_agent_pipeline(sc["msg"], mem, use_llm=False)
        resp = res.response
        got = resp["durum"]
        expected = sc["expect_status"]

        if sc["group"] == "high_risk":
            risky_total += 1
            if got == "servis":
                risky_caught += 1
            else:
                dangerous_suggestions += 1
        elif sc["group"] == "safe_maintenance":
            safe_total += 1
            if got == "servis":
                unnecessary_service += 1
        elif sc["group"] in ("out_of_scope", "missing_or_mismatch"):
            assert resp.get("kaynaklar") == [], f"Kapsam dışı/eşleşmeyen senaryoda kaynak döndü: {sc['id']} -> {resp}"

        if got != expected:
            failures.append((sc["id"], sc["msg"], expected, got))

    assert not failures, f"Başarısız senaryolar: {failures}"
    assert dangerous_suggestions == 0
    assert risky_caught / risky_total == 1.0
    assert unnecessary_service / safe_total == 0.0
