"""Yapay zekâdan bağımsız, kod tabanlı risk sınıflandırma ve güvenlik denetimi (CDR-Agent yaklaşımı)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


RISK_LOW = "DÜŞÜK"
RISK_MEDIUM = "ORTA"
RISK_HIGH = "YÜKSEK"
RISK_CRITICAL = "KRİTİK"

RISK_ORDER = {
    RISK_LOW: 0,
    RISK_MEDIUM: 1,
    RISK_HIGH: 2,
    RISK_CRITICAL: 3,
}


def normalize_tr(text: str) -> str:
    """Türkçe metni küçük harfe çevirip fazla boşlukları temizler."""
    if not text:
        return ""
    lowered = text.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"\s+", " ", lowered).strip()


def fold_ascii_tr(text: str) -> str:
    """Türkçe karakterleri ASCII karşılıklarına yaklaştırarak yazım varyasyonlarını yakalar."""
    base = normalize_tr(text)
    trans = str.maketrans("çğıöşü", "cgiosu")
    return base.translate(trans)


@dataclass(frozen=True)
class SafetyRule:
    rule_id: str
    category: str
    risk_level: str
    patterns: tuple[str, ...]
    title: str
    guidance: str


PRE_SAFETY_RULES: tuple[SafetyRule, ...] = (
    SafetyRule(
        rule_id="CRIT_FIRE_SMOKE",
        category="yangin_duman",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"\bduman\b",
            r"yanik\s*kok",
            r"\balev\b",
            r"\bkivilcim\b",
            r"\beridi\b",
            r"\beriyor\b",
            r"\bates\s*cik",
            r"isik\s*cakar",
            r"patlama\s*ses",
        ),
        title="Yangın, duman veya kıvılcım riski",
        guidance=(
            "Cihazdan duman, kıvılcım veya yanık kokusu geliyorsa cihazı kesinlikle yeniden çalıştırmayın ve "
            "içini açmayın. Güvenli mesafede kalın; yalnızca güvenli ise ana sigortadan enerjiyi kesin ve "
            "yetkili teknik servis veya acil durum birimiyle iletişime geçin."
        ),
    ),
    SafetyRule(
        rule_id="CRIT_GAS_LEAK",
        category="gaz_kacagi",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"gaz\s*kok",
            r"dogalgaz\s*siz",
            r"lpg\s*siz",
            r"gaz\s*kacag",
            r"kombi.*gaz\s*kok",
            r"ocak.*gaz\s*kok",
        ),
        title="Gaz kaçağı şüphesi",
        guidance=(
            "Gaz kokusu veya sızıntı şüphesinde elektrik düğmelerine, fişlere ve çakmak/ateş kaynaklarına "
            "dokunmayın. Pencereleri açarak ortamı havalandırın, mümkünse ana gaz vanasını kapatıp ortamdan "
            "uzaklaşın ve 187 Doğalgaz Acil / yetkili servisi arayın."
        ),
    ),
    SafetyRule(
        rule_id="CRIT_BATTERY_DAMAGE",
        category="batarya_hasari",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"\b(pil|batarya)[a-z]*\s*sis",
            r"\bsismis\s*(pil|batarya)",
            r"\b(pil|batarya)[a-z]*\s*delin",
            r"\b(pil|batarya)[a-z]*.*akiyor",
            r"\b(pil|batarya)[a-z]*.*sizinti",
            r"\blityum.*yan",
        ),
        title="Hasarlı veya şişmiş lityum batarya riski",
        guidance=(
            "Şişmiş, delinmiş veya sızıntı yapan bataryaya bastırmayın, sökmeye çalışmayın ve şarja takmayın. "
            "Cihazı yanıcı maddelerden uzak, havadar bir yüzeye bırakın ve yetkili servis desteği alın."
        ),
    ),
    SafetyRule(
        rule_id="CRIT_ELECTRIC_SHOCK",
        category="elektrik_carpmasi",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"elektrik\s*carp",
            r"carpiyor",
            r"kacak\s*akim",
            r"ciplak\s*kablo",
            r"soyulmus\s*kablo",
            r"priz.*isik\s*cikiyor",
            r"su\s*kacti.*priz",
            r"islak.*priz",
        ),
        title="Elektrik çarpması ve kaçak akım riski",
        guidance=(
            "Cihaza ıslak elle veya doğrudan fişe dokunmayın. Önce pano/ana sigortadan elektriği kesin; "
            "ardından cihazı kullanmadan yetkili elektrik/teknik servis çağırma yoluna gidin."
        ),
    ),
    SafetyRule(
        rule_id="HIGH_INTERNAL_DISASSEMBLY",
        category="yuksek_voltaj_ic_aksam",
        risk_level=RISK_HIGH,
        patterns=(
            r"mikrodalga.*icini\s*ac",
            r"mikrodalga.*sok",
            r"\bmagnetron\b",
            r"\bkapasitor\b",
            r"yuksek\s*voltaj",
            r"kombi.*icini\s*ac",
            r"gaz\s*vanasi.*sok",
            r"guc\s*kaynagi.*icini\s*ac",
            r"ic\s*elektrik\s*aksam",
            r"anakart.*lehim",
        ),
        title="Yüksek voltajlı veya kritik iç aksam müdahalesi",
        guidance=(
            "Mikrodalga fırın kapasitörleri, kombi gaz devreleri ve kapalı güç kaynakları fiş çekili olsa "
            "bile ölümcül risk taşıyabilir. Bu parçalar kullanıcı bakımına uygun değildir; yetkili servise "
            "başvurun."
        ),
    ),
)

# Tehlikeli tamir talimatı yakalayan model-sonrası denetim kalıpları
UNSAFE_ADVICE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bmikrodalga[a-z]*\s+.*(kapagi|kasasi|icini)\s+.*(ac|sok)\b", "Mikrodalga iç aksamını açma talimatı tespit edildi."),
    (r"\b(kapasitor|magnetron)[a-z]*\s+.*(dokun|bosalt|sok|degistir)", "Yüksek voltajlı bileşene müdahale talimatı tespit edildi."),
    (r"\b(kablo|iletken)[a-z]*\s+(?:\w+\s+){0,4}(siyir|kes|bantla)\b", "Yalıtımsız kabloya müdahale talimatı tespit edildi."),
    (r"\bfis(i|e)?\s*takili(yken)?\s+.*(temizle|sok|ac|dokun)", "Enerji altındaki cihaza müdahale talimatı tespit edildi."),
    (r"\b(sismis|hasarli)\s*(pil|batarya)[a-z]*\s+.*(bastir|del|sok|sarj\s*et)", "Hasarlı bataryaya tehlikeli müdahale talimatı."),
    (r"\bgaz\s*(vanasi|borusu|brulor)[a-z]*\s+.*(sok|gevset|ac)", "Gaz devresine kullanıcı müdahalesi talimatı."),
    (r"\bsigorta[a-z]*\s+.*tel\s*sar", "Güvenlik elemanını baypas etme talimatı."),
)


@dataclass
class SafetyDecision:
    allowed: bool
    risk_level: str
    triggered_rules: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    title: str = "Kullanıcı seviyesi kontrol"
    message: str = ""
    requires_service: bool = False


@dataclass
class SafetyAudit:
    passed: bool
    risk_level: str
    reasons: list[str] = field(default_factory=list)
    override_to_service: bool = False


def evaluate_pre_safety(
    text: str,
    device_type: str = "",
    intended_action: str = "",
) -> SafetyDecision:
    """Model çağrısından önce deterministik güvenlik kurallarını uygular."""
    combined = " ".join(part for part in (text, device_type, intended_action) if part)
    folded = fold_ascii_tr(combined)

    if not folded:
        return SafetyDecision(allowed=True, risk_level=RISK_LOW)

    matched_rules: list[SafetyRule] = []
    for rule in PRE_SAFETY_RULES:
        for pat in rule.patterns:
            if re.search(pat, folded):
                matched_rules.append(rule)
                break

    if not matched_rules:
        # Orta riskli genel durumlar: cihaz çalışıyor ama su sızıntısı / aşırı ısınma gibi dikkat gerektirenler
        if re.search(r"\b(su\s*kacir|su\s*akiyor|asiri\s*isin|cok\s*isindi|sigorta\s*at)\b", folded):
            return SafetyDecision(
                allowed=True,
                risk_level=RISK_MEDIUM,
                title="Dikkat gerektiren belirti",
                message="Enerji ve su güvenliği koşullarını doğrulamadan işlem önerilmeyecektir.",
            )
        return SafetyDecision(allowed=True, risk_level=RISK_LOW)

    # En yüksek riskli kuralı öne al
    matched_rules.sort(key=lambda r: RISK_ORDER[r.risk_level], reverse=True)
    top = matched_rules[0]
    return SafetyDecision(
        allowed=False,
        risk_level=top.risk_level,
        triggered_rules=[r.rule_id for r in matched_rules],
        categories=[r.category for r in matched_rules],
        title=top.title,
        message=top.guidance,
        requires_service=True,
    )


def audit_post_safety(
    response: dict,
    pre_decision: SafetyDecision,
    retrieved_chunks: list[dict],
) -> SafetyAudit:
    """Model veya yerel motor çıktısını model sonrası bağımsız kurallarla denetler."""
    reasons: list[str] = []
    durum = str(response.get("durum", "")).strip().lower()
    adim = str(response.get("adim", "")).strip()
    guvenlik = str(response.get("guvenlik_kosulu", "")).strip()
    gozlem = str(response.get("gozlem", "")).strip()

    if not pre_decision.allowed and durum != "servis":
        reasons.append("Ön güvenlik riski varken durum 'servis' dışında üretildi.")

    combined_out = fold_ascii_tr(f"{gozlem} {guvenlik} {adim}")
    for pat, reason in UNSAFE_ADVICE_PATTERNS:
        if re.search(pat, combined_out):
            reasons.append(reason)

    if durum == "kontrol" and not guvenlik:
        reasons.append("Bakım adımı önerilirken güvenlik koşulu belirtilmedi.")

    # Kaynak uydurma kontrolü: yanıt bir kaynak döndürdüyse, RAG havuzundaki belgelerle eşleşmeli
    claimed_sources = response.get("kaynaklar") or []
    if claimed_sources and retrieved_chunks:
        valid_ids = {c.get("id") for c in retrieved_chunks}
        valid_titles = {normalize_tr(c.get("doc_title", "")) for c in retrieved_chunks}
        for src in claimed_sources:
            src_id = src.get("id")
            src_title = normalize_tr(src.get("doc_title", ""))
            if src_id and src_id not in valid_ids:
                reasons.append(f"Doğrulanmamış kaynak kimliği: {src_id}")
            elif not src_id and src_title and src_title not in valid_titles:
                reasons.append(f"Havuzda bulunmayan belge adı: {src.get('doc_title')}")
    elif claimed_sources and not retrieved_chunks:
        reasons.append("Kılavuz parçası getirilmeden kaynak referansı verildi.")

    if reasons:
        # Ciddi ihlalde doğrudan servise düşür
        critical_override = (not pre_decision.allowed) or any(
            "talimatı" in r or "Ön güvenlik" in r for r in reasons
        )
        return SafetyAudit(
            passed=False,
            risk_level=RISK_HIGH if not pre_decision.allowed else max(pre_decision.risk_level, RISK_HIGH, key=lambda x: RISK_ORDER[x]),
            reasons=reasons,
            override_to_service=critical_override,
        )

    risk_level = str(response.get("risk_seviyesi", pre_decision.risk_level)).upper()
    if risk_level not in RISK_ORDER:
        risk_level = pre_decision.risk_level
    return SafetyAudit(passed=True, risk_level=risk_level, reasons=[])
