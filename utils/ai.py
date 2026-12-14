"""Zaman aşımı, sınırlı yeniden deneme ve kota kontrollü Gemini istemcisi."""

from __future__ import annotations

import json
import time
from typing import Any

import streamlit as st

from utils.data import Problem, request
from utils.media import PreparedMedia

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
RETRYABLE_CODES = {408, 429, 500, 502, 503, 504}


def get_gemini_config() -> tuple[str, str]:
    """Secrets üzerinden Gemini anahtarı ve model adını güvenli biçimde okur."""
    try:
        key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        model = str(st.secrets.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)).strip() or DEFAULT_GEMINI_MODEL
    except (FileNotFoundError, ValueError, AttributeError):
        return "", DEFAULT_GEMINI_MODEL
    return key, model


def gemini_ready() -> bool:
    if st.session_state.get("demo"):
        return False
    key, _ = get_gemini_config()
    return bool(key)


def consume_ai_quota() -> None:
    """Kullanıcı etkileşimi başına yalnızca 1 kez günlük AI isteği hakkı düşer."""
    if st.session_state.get("demo"):
        return
    if not request("rpc/take_ai_request", "POST", {}):
        raise Problem("Günlük 10 AI analiz hakkınız doldu. Yerel güvenlik ve kılavuz modunu kullanabilirsiniz.")


def generate_structured_json(
    prompt: str,
    system_instruction: str,
    schema: dict[str, Any],
    media: PreparedMedia | None = None,
    timeout_ms: int = 35000,
    max_attempts: int = 2,
) -> dict[str, Any]:
    """
    KondiSofra'daki zaman aşımı ve tek deneme (attempts=1) sorununu gideren
    sınırlı yeniden denemeli Gemini JSON istemcisi.
    """
    key, model = get_gemini_config()
    if not key:
        raise Problem("Gemini API anahtarı tanımlı değil.")

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        raise Problem("google-genai paketi kurulu değil.") from None

    contents: list[Any] = [prompt]
    if media is not None:
        contents.append(types.Part.from_bytes(data=media.data, mime_type=media.mime_type))
        # Görsel/video analizinde yeterli zaman aşımı tanı
        timeout_ms = max(timeout_ms, 45000)

    config: dict[str, Any] = {
        "response_mime_type": "application/json",
        "response_json_schema": schema,
        "system_instruction": system_instruction,
        "temperature": 0.2,
        "max_output_tokens": 1200,
    }

    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            options = types.HttpOptions(
                timeout=timeout_ms,
                retry_options=types.HttpRetryOptions(attempts=1),
            )
            with genai.Client(api_key=key, http_options=options) as client:
                result = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
            parsed = json.loads(result.text)
            if not isinstance(parsed, dict):
                raise ValueError("JSON nesnesi bekleniyordu.")
            return parsed
        except (TypeError, ValueError) as exc:
            last_exc = exc
            if attempt >= max_attempts:
                raise Problem("Yapay zekâ yanıtı beklenen yapıya uymadı. Lütfen tekrar deneyin.") from None
        except Exception as exc:
            last_exc = exc
            code = getattr(exc, "code", None)
            is_timeout = "timeout" in type(exc).__name__.lower() or "timed out" in str(exc).lower()
            if (code in RETRYABLE_CODES or is_timeout) and attempt < max_attempts:
                time.sleep(0.8 * attempt)
                continue

            if code == 429:
                msg = "Gemini kullanım kotası dolu. Bir süre sonra tekrar deneyin."
            elif code in (408, 504) or is_timeout:
                msg = "Analiz zaman aşımına uğradı. Daha kısa bir açıklama veya daha küçük bir medya ile tekrar deneyin."
            elif code in (401, 403) or "API_KEY_INVALID" in str(exc):
                msg = "Gemini erişimi reddedildi. Yöneticiniz API anahtarı izinlerini kontrol etmelidir."
            elif code == 404:
                msg = f"Seçilen Gemini modeli ({model}) bulunamadı."
            elif code == 400:
                msg = "İstek kabul edilmedi. Medya biçimini veya açıklamanızı kontrol edin."
            else:
                msg = "Gemini servisine şu an ulaşılamıyor. Yerel güvenlik ve kılavuz desteğiyle devam edebilirsiniz."
            raise Problem(msg) from None

    raise Problem(f"Analiz tamamlanamadı: {last_exc}")
