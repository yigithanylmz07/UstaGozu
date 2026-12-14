"""Supabase REST ve yerel demo oturum veri katmanı."""

from __future__ import annotations

from copy import deepcopy
from uuid import uuid4

import requests
import streamlit as st

s = st.session_state


class Problem(Exception):
    """Kullanıcıya güvenli biçimde gösterilen işlem hatası."""


def request(table: str, method: str = "GET", body=None, **filters):
    if s.get("demo"):
        return local(table, method, body, filters)
    if not s.get("token"):
        st.stop()
    params = {k: f"eq.{v}" for k, v in filters.items()}
    headers = {"Authorization": "Bearer " + s.token}
    if method == "POST" and not table.startswith("rpc/"):
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
    try:
        r = s.db.http.request(
            method,
            s.db.url + "/rest/v1/" + table,
            params=params,
            json=body,
            headers=headers,
            timeout=12,
            allow_redirects=False,
        )
        if r.status_code == 401:
            raise Problem("Oturum geçersiz. Çıkış yapıp tekrar giriş yapın.")
        if r.status_code == 409:
            raise Problem("Bu kayıt zaten mevcut.")
        if not 200 <= r.status_code < 300:
            raise Problem(f"Veritabanı işlemi tamamlanamadı ({r.status_code}).")
        return r.json() if r.content else []
    except (requests.RequestException, ValueError):
        raise Problem("Veritabanına ulaşılamadı. Tekrar deneyin.") from None


def save(table: str, **row):
    request(table, "POST", {"user_id": s.user_id, **row})


def remove(table: str, **filters):
    if not filters:
        raise Problem("Silinecek kayıt seçilmedi.")
    request(table, "DELETE", **filters)


def start_demo() -> None:
    s.demo = True
    s.user_id = "demo"
    s.memory = {}
    example_data()


def example_data() -> None:
    """Örnek cihaz bakım oturumlarını yerel demo belleğine yükler."""
    save(
        "device_sessions",
        id="demo-dyson-v11",
        title="Dyson V11 — Çekiş Azalması",
        device_type="Kablosuz Süpürge",
        brand="Dyson",
        model="V11",
        status="kontrol",
        risk_level="DÜŞÜK",
        memory_json={
            "device_type": "Kablosuz Süpürge",
            "brand": "Dyson",
            "model": "V11",
            "symptoms": ["Süpürgem çalışıyor ama az çekiyor"],
            "tried_steps": [{"step": "Toz haznesi boşaltıldı", "status": "kontrol"}],
            "user_corrections": [],
            "last_media_summary": "",
        },
    )


def local(table: str, method: str, body, filters: dict):
    rows = s.memory.setdefault(table, [])
    if method == "GET":
        if not filters:
            return deepcopy(rows)
        return deepcopy([r for r in rows if all(r.get(k) == v for k, v in filters.items())])
    if method == "DELETE":
        s.memory[table] = [r for r in rows if not all(r.get(k) == v for k, v in filters.items())]
        return []
    body = dict(body or {})
    body.setdefault("id", str(uuid4()))
    for r in rows:
        if r.get("id") == body["id"]:
            r.update(body)
            return []
    rows.append(deepcopy(body))
    return []
