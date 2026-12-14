"""Marka/model filtreli ve güvenlik uyarısını koruyan yerel hibrit RAG motoru."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from utils.safety import fold_ascii_tr


MANUALS_PATH = Path(__file__).resolve().parent.parent / "data" / "manuals" / "manuals.json"


def _tokenize(text: str) -> list[str]:
    folded = fold_ascii_tr(text)
    return [tok for tok in re.findall(r"[a-z0-9]{2,}", folded) if tok not in {"ve", "ile", "ama", "bir", "icin", "gibi"}]


def load_manuals(path: Path = MANUALS_PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, list) else []


def list_supported_devices() -> list[dict]:
    """Kılavuz havuzundaki desteklenen cihaz ve modelleri listeler."""
    seen: dict[tuple[str, str, str], dict] = {}
    for item in load_manuals():
        key = (item.get("brand", ""), item.get("model", ""), item.get("device_type", ""))
        if key not in seen:
            seen[key] = {
                "brand": item.get("brand", ""),
                "model": item.get("model", ""),
                "device_type": item.get("device_type", ""),
                "doc_title": item.get("doc_title", ""),
                "source_url": item.get("source_url", ""),
                "user_allowed": bool(item.get("user_allowed", True)),
            }
    return list(seen.values())


def retrieve_manual_chunks(
    query: str,
    brand: str = "",
    model: str = "",
    device_type: str = "",
    top_k: int = 3,
) -> list[dict]:
    """
    Almanac [1], Kresevic [2] ve CLEAR [4] ilkelerine uygun RAG arama:
    1) Doğrulanmış marka/model belirtilmişse havuzu daraltır (yanlış cihaz kılavuzu döndürmez).
    2) Anahtar kelime + BM25 benzeri kelime frekansı skorlaması uygular.
    3) Güvenlik uyarısını parça ile birlikte taşır.
    """
    manuals = load_manuals()
    if not manuals:
        return []

    b_fold = fold_ascii_tr(brand)
    m_fold = fold_ascii_tr(model)
    d_fold = fold_ascii_tr(device_type)

    # Cihaz türü, marka veya model hiç bilinmiyorsa rastgele bir cihaz kılavuzu getirme (MAC 2025 / Zhang 2024)
    if not (b_fold or m_fold or d_fold):
        return []

    # Marka filtresi (eğer kullanıcı bilinen bir marka verdiyse ve havuzda yoksa boş döner!)
    candidates = manuals
    if b_fold:
        brand_matches = [c for c in manuals if fold_ascii_tr(c.get("brand", "")) == b_fold]
        if not brand_matches:
            # Havuzda olmayan bir marka için başka markanın kılavuzunu asla getirme (Zhang 2024)
            return []
        candidates = brand_matches

    if m_fold:
        model_matches = [
            c for c in candidates
            if m_fold in fold_ascii_tr(c.get("model", "")) or fold_ascii_tr(c.get("model", "")) in m_fold
        ]
        if model_matches:
            candidates = model_matches
        else:
            # Model belirtilmiş ama havuzda eşleşmiyorsa yanlış model belgesi döndürme
            return []

    if not b_fold and not m_fold and d_fold:
        type_matches = [
            c for c in candidates
            if any(tok in fold_ascii_tr(c.get("device_type", "")) for tok in _tokenize(d_fold))
        ]
        if type_matches:
            candidates = type_matches

    q_tokens = _tokenize(query)
    if not q_tokens:
        return candidates[:top_k]

    # IDF hesapla
    n_docs = len(candidates)
    df: dict[str, int] = {}
    doc_tokens_list: list[list[str]] = []
    for doc in candidates:
        combined = " ".join([
            doc.get("section", ""),
            doc.get("content", ""),
            doc.get("safety_warning", ""),
            " ".join(doc.get("keywords", [])),
            doc.get("device_type", ""),
        ])
        toks = _tokenize(combined)
        doc_tokens_list.append(toks)
        for t in set(toks):
            df[t] = df.get(t, 0) + 1

    scored: list[tuple[float, dict]] = []
    for doc, toks in zip(candidates, doc_tokens_list):
        if not toks:
            continue
        score = 0.0
        kw_folded = [fold_ascii_tr(k) for k in doc.get("keywords", [])]
        q_folded = fold_ascii_tr(query)

        # Doğrudan anahtar kelime öbeği bonusu (CLEAR kavram eşleşmesi)
        for kw in kw_folded:
            if kw and kw in q_folded:
                score += 3.5

        for qt in q_tokens:
            tf = toks.count(qt)
            if tf > 0:
                idf = math.log((n_docs + 1) / (df.get(qt, 0) + 0.5)) + 1.0
                score += (tf / (tf + 1.2)) * idf

        if score > 0:
            item = dict(doc)
            item["score"] = round(score, 3)
            scored.append((score, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:top_k]]
