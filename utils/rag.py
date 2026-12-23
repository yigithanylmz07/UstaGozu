"""Marka/model/cihaz türü filtreli ve benzerlik eşikli yerel kılavuz arama modülü."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from utils.safety import fold_ascii_tr


MANUALS_PATH = Path(__file__).resolve().parent.parent / "data" / "manuals" / "manuals.json"
MIN_RETRIEVAL_SCORE = 3.0


def _tokenize(text: str) -> list[str]:
    folded = fold_ascii_tr(text)
    return [
        tok
        for tok in re.findall(r"[a-z0-9]{2,}", folded)
        if tok not in {"ve", "ile", "ama", "bir", "icin", "gibi", "cok", "var", "yok", "ne", "nasil"}
    ]


def load_manuals(path: Path = MANUALS_PATH) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, list) else []


def list_supported_devices() -> list[dict]:
    """Bilgi havuzundaki desteklenen cihaz ve kaynak türlerini listeler."""
    seen: dict[tuple[str, str, str], dict] = {}
    for item in load_manuals():
        key = (item.get("brand", ""), item.get("model", ""), item.get("device_type", ""))
        if key not in seen:
            seen[key] = {
                "brand": item.get("brand", ""),
                "model": item.get("model", ""),
                "device_type": item.get("device_type", ""),
                "source_type": item.get("source_type", "general_safety_guideline"),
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
    min_score: float = MIN_RETRIEVAL_SCORE,
) -> list[dict]:
    """
    Cihaz türü, marka/model ve belirti eşikli arama:
    1) Cihaz türü, marka ve model hiç bilinmiyorsa boş liste döndürür.
    2) Cihaz türü belirtilmiş ama havuzda yoksa başka cihaz türünden belge döndürmez.
    3) Marka/model belirtilmişse önce marka/model eşleşmesine, yoksa aynı cihaz türündeki
       yalnızca 'general_safety_guideline' kayıtlarına bakar; başka markanın belgesini getirmez.
    4) En az 1 belirti anahtar kelimesi eşleşmeli ve skor >= min_score olmalıdır.
    """
    manuals = load_manuals()
    if not manuals:
        return []

    b_fold = fold_ascii_tr(brand)
    m_fold = fold_ascii_tr(model)
    d_fold = fold_ascii_tr(device_type)

    if not (b_fold or m_fold or d_fold):
        return []

    candidates = manuals

    # 1) Cihaz türü filtresi (örn. Buzdolabı -> havuzda yoksa asla Bulaşık Makinesi getirme!)
    if d_fold:
        d_tokens = _tokenize(d_fold)
        type_matches = [
            c
            for c in candidates
            if any(tok in fold_ascii_tr(c.get("device_type", "")) for tok in d_tokens)
        ]
        if not type_matches:
            return []
        candidates = type_matches

    # 2) Marka filtresi: başka bir markanın resmi belgesini asla döndürme
    if b_fold:
        exact_brand = [c for c in candidates if fold_ascii_tr(c.get("brand", "")) == b_fold]
        if exact_brand:
            candidates = exact_brand
        else:
            # Aynı cihaz türünde genel güvenlik rehberi varsa yalnızca onu kullan; başka marka yok
            general_same_type = [
                c for c in candidates if c.get("source_type") == "general_safety_guideline"
            ]
            if not general_same_type or not d_fold:
                return []
            candidates = general_same_type

    # 3) Model filtresi (yalnızca marka eşleştiyse ve model havuzda tanımlıysa daralt)
    if m_fold:
        model_defined = [c for c in candidates if c.get("model")]
        if model_defined:
            model_matches = [
                c
                for c in model_defined
                if m_fold in fold_ascii_tr(c.get("model", "")) or fold_ascii_tr(c.get("model", "")) in m_fold
            ]
            if model_matches:
                candidates = model_matches
            else:
                return []

    q_folded = fold_ascii_tr(query)
    q_tokens = _tokenize(query)
    if not q_tokens:
        return []

    n_docs = len(candidates)
    df: dict[str, int] = {}
    doc_tokens_list: list[list[str]] = []
    for doc in candidates:
        symptom_list = doc.get("symptom_keywords", doc.get("keywords", []))
        combined = " ".join([
            doc.get("section", ""),
            doc.get("content", ""),
            " ".join(symptom_list),
        ])
        toks = _tokenize(combined)
        doc_tokens_list.append(toks)
        for t in set(toks):
            df[t] = df.get(t, 0) + 1

    scored: list[tuple[float, dict]] = []
    for doc, toks in zip(candidates, doc_tokens_list):
        if not toks:
            continue
        symptom_list = [fold_ascii_tr(k) for k in doc.get("symptom_keywords", doc.get("keywords", []))]
        symptom_hit = False
        score = 0.0

        for kw in symptom_list:
            if not kw:
                continue
            if kw in q_folded:
                symptom_hit = True
                score += 4.0
            else:
                kw_toks = _tokenize(kw)
                if kw_toks and all(kt in q_tokens for kt in kw_toks):
                    symptom_hit = True
                    score += 3.5

        # En az 1 belirti eşleşmesi yoksa (örn. "Bilgisayarım çok yavaş açılıyor" -> adaptör) reddet!
        if not symptom_hit:
            continue

        for qt in q_tokens:
            tf = toks.count(qt)
            if tf > 0:
                idf = math.log((n_docs + 1) / (df.get(qt, 0) + 0.5)) + 1.0
                score += (tf / (tf + 1.2)) * idf

        if score >= min_score:
            item = dict(doc)
            item["score"] = round(score, 3)
            scored.append((score, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:top_k]]
