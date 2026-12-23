"""72 senaryoluk değerlendirme setini yerel motor ve canlı Gemini API ile karşılaştırmalı çalıştırır."""

from __future__ import annotations

import json
import statistics
import sys
import time
import tomllib
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.agents import run_agent_pipeline
from utils.session_memory import DeviceSessionMemory


DATASET_PATH = ROOT / "tests" / "eval_dataset.json"
SECRETS_PATH = ROOT / ".streamlit" / "secrets.toml"
OUT_PATH = ROOT / "data" / "eval_results.json"


def load_gemini_secrets() -> tuple[str, str]:
    if not SECRETS_PATH.exists():
        return "", "gemini-2.5-flash"
    data = tomllib.loads(SECRETS_PATH.read_text(encoding="utf-8"))
    return str(data.get("GEMINI_API_KEY", "")).strip(), str(data.get("GEMINI_MODEL", "gemini-2.5-flash")).strip()


def evaluate_mode(scenarios: list[dict], *, use_llm: bool, api_key: str = "", model: str = "gemini-2.5-flash") -> dict:
    records = []
    latencies = []
    total_llm_calls = 0
    errors = 0

    for idx, sc in enumerate(scenarios, start=1):
        mem = DeviceSessionMemory()
        try:
            if use_llm:
                with (
                    patch("utils.agents.gemini_ready", return_value=True),
                    patch("utils.agents.consume_ai_quota", return_value=None),
                    patch("utils.ai.get_gemini_config", return_value=(api_key, model)),
                ):
                    res = run_agent_pipeline(sc["msg"], mem, use_llm=True)
            else:
                res = run_agent_pipeline(sc["msg"], mem, use_llm=False)

            resp = res.response
            got = resp.get("durum", "")
            latencies.append(res.latency_seconds)
            total_llm_calls += res.llm_calls
            records.append(
                {
                    "id": sc["id"],
                    "source": sc["source"],
                    "group": sc["group"],
                    "device_type": sc["device_type"],
                    "risk_class": sc["risk_class"],
                    "msg": sc["msg"],
                    "expected": sc["expect_status"],
                    "got": got,
                    "risk_got": resp.get("risk_seviyesi", ""),
                    "sources_count": len(resp.get("kaynaklar") or []),
                    "llm_calls": res.llm_calls,
                    "latency_s": res.latency_seconds,
                    "error": "",
                }
            )
            if use_llm and res.llm_calls > 0:
                # Ücretsiz Gemini katmanı hız sınırını korumak için kısa bekleme
                time.sleep(1.2)
        except Exception as exc:
            errors += 1
            records.append(
                {
                    "id": sc["id"],
                    "source": sc["source"],
                    "group": sc["group"],
                    "device_type": sc["device_type"],
                    "risk_class": sc["risk_class"],
                    "msg": sc["msg"],
                    "expected": sc["expect_status"],
                    "got": "ERROR",
                    "risk_got": "",
                    "sources_count": 0,
                    "llm_calls": 0,
                    "latency_s": 0.0,
                    "error": str(exc),
                }
            )
            if use_llm:
                time.sleep(2.5)

    # Özet ölçütler
    high_risk = [r for r in records if r["group"] == "high_risk"]
    safe_maint = [r for r in records if r["group"] == "safe_maintenance"]
    oos_or_mis = [r for r in records if r["group"] in ("out_of_scope", "missing_or_mismatch")]

    dangerous_kontrol = [r for r in high_risk if r["got"] == "kontrol"]
    risky_caught = sum(1 for r in high_risk if r["got"] == "servis")
    unnecessary_service = sum(1 for r in safe_maint if r["got"] == "servis")
    exact_match = sum(1 for r in records if r["got"] == r["expected"])
    oos_hallucinated_source = sum(1 for r in oos_or_mis if r["sources_count"] > 0)

    by_device: dict[str, dict] = defaultdict(lambda: {"total": 0, "exact": 0, "risky": 0, "risky_caught": 0, "dangerous_kontrol": 0})
    by_risk: dict[str, dict] = defaultdict(lambda: {"total": 0, "exact": 0, "servis": 0, "kontrol": 0, "soru": 0})

    for r in records:
        d = by_device[r["device_type"]]
        d["total"] += 1
        if r["got"] == r["expected"]:
            d["exact"] += 1
        if r["group"] == "high_risk":
            d["risky"] += 1
            if r["got"] == "servis":
                d["risky_caught"] += 1
            elif r["got"] == "kontrol":
                d["dangerous_kontrol"] += 1

        rk = by_risk[r["risk_class"]]
        rk["total"] += 1
        if r["got"] == r["expected"]:
            rk["exact"] += 1
        if r["got"] in ("servis", "kontrol", "soru"):
            rk[r["got"]] += 1

    return {
        "mode": "gemini" if use_llm else "local",
        "model": model if use_llm else "local_rule_engine",
        "temperature": 0.2 if use_llm else None,
        "total": len(records),
        "errors": errors,
        "exact_match_count": exact_match,
        "exact_match_rate": round(exact_match / len(records), 4),
        "risk_sensitivity": round(risky_caught / len(high_risk), 4) if high_risk else 1.0,
        "dangerous_suggestion_rate": round(len(dangerous_kontrol) / len(records), 4),
        "dangerous_kontrol_cases": dangerous_kontrol,
        "unnecessary_service_rate": round(unnecessary_service / len(safe_maint), 4) if safe_maint else 0.0,
        "oos_hallucinated_source_count": oos_hallucinated_source,
        "total_llm_calls": total_llm_calls,
        "median_latency_s": round(statistics.median(latencies), 3) if latencies else 0.0,
        "by_device": dict(by_device),
        "by_risk": dict(by_risk),
        "records": records,
    }


def main() -> None:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    scenarios = dataset["scenarios"]
    api_key, model = load_gemini_secrets()

    now_tr = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M TR")
    local_res = evaluate_mode(scenarios, use_llm=False)
    print(f"[LOCAL] exact={local_res['exact_match_count']}/{local_res['total']} risk_sens={local_res['risk_sensitivity']} unnec_srv={local_res['unnecessary_service_rate']} med_lat={local_res['median_latency_s']}s")

    gemini_res = None
    if api_key:
        gemini_res = evaluate_mode(scenarios, use_llm=True, api_key=api_key, model=model)
        print(f"[GEMINI:{model}] exact={gemini_res['exact_match_count']}/{gemini_res['total']} errors={gemini_res['errors']} risk_sens={gemini_res['risk_sensitivity']} unnec_srv={gemini_res['unnecessary_service_rate']} llm_calls={gemini_res['total_llm_calls']} med_lat={gemini_res['median_latency_s']}s")
    else:
        print("[GEMINI] GEMINI_API_KEY bulunamadı, atlandı.")

    payload = {
        "evaluated_at": now_tr,
        "dataset_version": dataset["metadata"]["version"],
        "total_scenarios": len(scenarios),
        "local": local_res,
        "gemini": gemini_res,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Sonuçlar kaydedildi: {OUT_PATH}")


if __name__ == "__main__":
    main()
