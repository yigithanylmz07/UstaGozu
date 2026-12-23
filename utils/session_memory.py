"""Cihaz oturum belleği: cihaz türü, marka, model, belirtiler ve denenen adımları takip eder."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from utils.safety import fold_ascii_tr


KNOWN_BRANDS = (
    "dyson", "bosch", "siemens", "arcelik", "beko", "philips",
    "delonghi", "samsung", "lg", "vaillant", "baymak", "demirdokum",
    "apple", "lenovo", "hp", "asus", "dell", "xiaomi", "fakir", "arzum",
)

DEVICE_CATEGORIES = {
    "supurge": "Kablosuz / Elektrikli Süpürge",
    "dyson": "Kablosuz Süpürge",
    "camasir": "Çamaşır Makinesi",
    "bulasik": "Bulaşık Makinesi",
    "kombi": "Kombi",
    "sofben": "Şofben",
    "soba": "Soba / Isıtıcı",
    "isitici": "Elektrikli Isıtıcı",
    "buzdolabi": "Buzdolabı",
    "kahve": "Kahve Makinesi",
    "espresso": "Kahve Makinesi",
    "delonghi": "Kahve Makinesi",
    "mikrodalga": "Mikrodalga Fırın",
    "firin": "Fırın",
    "ocak": "Ocak",
    "klima": "Klima",
    "utu": "Ütü",
    "kettle": "Su Isıtıcısı",
    "telefon": "Akıllı Telefon",
    "tablet": "Tablet",
    "powerbank": "Taşınabilir Şarj (Powerbank)",
    "laptop": "Dizüstü Bilgisayar",
    "bilgisayar": "Dizüstü Bilgisayar",
    "sarj": "Şarj Adaptörü / Güç",
    "adaptor": "Şarj Adaptörü / Güç",
}


@dataclass
class DeviceSessionMemory:
    """Tek bir arıza görüşmesi boyunca cihaz ve adım geçmişini tutar."""

    device_type: str = ""
    brand: str = ""
    model: str = ""
    symptoms: list[str] = field(default_factory=list)
    tried_steps: list[dict[str, str]] = field(default_factory=list)
    user_corrections: list[str] = field(default_factory=list)
    last_media_summary: str = ""

    def to_dict(self) -> dict:
        return {
            "device_type": self.device_type,
            "brand": self.brand,
            "model": self.model,
            "symptoms": list(self.symptoms),
            "tried_steps": list(self.tried_steps),
            "user_corrections": list(self.user_corrections),
            "last_media_summary": self.last_media_summary,
        }

    @classmethod
    def from_dict(cls, data: dict | None) -> "DeviceSessionMemory":
        if not isinstance(data, dict):
            return cls()
        return cls(
            device_type=str(data.get("device_type", "")),
            brand=str(data.get("brand", "")),
            model=str(data.get("model", "")),
            symptoms=list(data.get("symptoms", [])),
            tried_steps=list(data.get("tried_steps", [])),
            user_corrections=list(data.get("user_corrections", [])),
            last_media_summary=str(data.get("last_media_summary", "")),
        )

    def update_from_user_message(self, message: str, media_summary: str = "") -> list[str]:
        """Kullanıcı mesajından cihaz, marka, model ve düzeltme sinyallerini çıkarır."""
        notes: list[str] = []
        folded = fold_ascii_tr(message)

        if media_summary:
            self.last_media_summary = media_summary

        for brand in KNOWN_BRANDS:
            if re.search(rf"\b{re.escape(brand)}\b", folded):
                pretty = "Arçelik" if brand == "arcelik" else "Demirdöküm" if brand == "demirdokum" else brand.capitalize()
                if self.brand.lower() != pretty.lower():
                    self.brand = pretty
                    notes.append(f"Marka belirlendi: {pretty}")
                break

        for kw, label in DEVICE_CATEGORIES.items():
            if re.search(rf"\b{re.escape(kw)}", folded):
                if not self.device_type:
                    self.device_type = label
                    notes.append(f"Cihaz türü: {label}")
                break

        # Basit alfanümerik model yakalama (örn. V11, V8, WGA142X, ECAM22, ThinkPad)
        model_match = re.search(r"\b([a-z]{1,4}[- ]?\d{1,5}[a-z0-9-]{0,6})\b", folded)
        if model_match:
            candidate = model_match.group(1).upper().replace(" ", "")
            # "12 MB", "20 SN", "1 ADIM" gibi genel birimleri ele
            if not re.fullmatch(r"\d+(MB|KB|SN|DK|CM|MM|KG|W|V)", candidate) and len(candidate) >= 2:
                if self.model != candidate:
                    self.model = candidate
                    notes.append(f"Model güncellendi: {candidate}")

        # Çelişki / düzeltme sinyali (Ke 2024: kullanıcı düzeltmesini dikkate al)
        contradiction_pats = (
            r"bende\s*(boyle\s*bir\s*)?parca\s*yok",
            r"oyle\s*bir\s*(dugme|parca|hazne|filtre)\s*yok",
            r"zaten\s*(denedim|yaptim|baktim|temizledim)",
            r"isik\s*(hic\s*)?(yok|yanmiyor)",
            r"yanlis\s*(model|cihaz)",
        )
        for pat in contradiction_pats:
            if re.search(pat, folded):
                clean_msg = message.strip()[:160]
                if clean_msg and clean_msg not in self.user_corrections:
                    self.user_corrections.append(clean_msg)
                    notes.append("Kullanıcı düzeltmesi/denenen adım kaydedildi.")
                break

        clean_sym = message.strip()[:180]
        if clean_sym and clean_sym not in self.symptoms:
            self.symptoms.append(clean_sym)
            if len(self.symptoms) > 8:
                self.symptoms = self.symptoms[-8:]

        return notes

    def record_assistant_step(self, step_text: str, status: str) -> None:
        if not step_text or status != "kontrol":
            return
        short = step_text.strip()[:180]
        if not self.tried_steps or self.tried_steps[-1].get("step") != short:
            self.tried_steps.append({"step": short, "status": status})
            if len(self.tried_steps) > 10:
                self.tried_steps = self.tried_steps[-10:]

    def summary_text(self) -> str:
        parts = []
        if self.device_type or self.brand or self.model:
            parts.append(f"Cihaz: {self.brand or '?'} {self.model or ''} ({self.device_type or 'Belirsiz'})".strip())
        if self.symptoms:
            parts.append("Belirtiler: " + " | ".join(self.symptoms[-3:]))
        if self.tried_steps:
            parts.append("Önerilen adımlar: " + " | ".join(x["step"] for x in self.tried_steps[-3:]))
        if self.user_corrections:
            parts.append("Kullanıcı düzeltmeleri: " + " | ".join(self.user_corrections[-3:]))
        if self.last_media_summary:
            parts.append("Son medya: " + self.last_media_summary)
        return "\n".join(parts) if parts else "Henüz cihaz bilgisi yok."
