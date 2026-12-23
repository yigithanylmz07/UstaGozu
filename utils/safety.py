"""Kod tabanlı risk sınıflandırma ve güvenlik denetimi kuralları."""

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
        rule_id="CRIT_CARBON_MONOXIDE",
        category="karbonmonoksit",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"\bkarbon\s*monoksit\b",
            r"\bkarbonmonoksit\b",
            r"\bco\s*zehir",
            r"\bbaca\s*gaz",
            r"(kombi|sofben|soba|kazan|dogalgaz).*(bas\s*agri|bas\s*don|bulanti|baygin|sersem|goz\s*karar)",
            r"(bas\s*agri|bas\s*don|bulanti|baygin|sersem).*(kombi|sofben|soba|kazan|dogalgaz)",
        ),
        title="Karbonmonoksit zehirlenmesi şüphesi",
        guidance=(
            "Karbonmonoksit renksiz ve kokusuz, ölümcül bir gazdır. Hiçbir bakım işlemi yapmayın: "
            "pencereleri hızla açarak ortamı havalandırın, herkesle birlikte ortamı derhal terk edin "
            "ve temiz havaya çıkınca 112 Acil'i (gaz sızıntısı şüphesinde ayrıca 187 Doğalgaz Acil'i) arayın."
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
            r"gaz\s*kacir",
            r"tup\s*(siz|kacir|kok)",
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
        rule_id="CRIT_FIRE_SMOKE",
        category="yangin_duman",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"\bduman",
            r"yanik\s*kok",
            r"plastik\s*kok",
            r"kablo\s*kok",
            r"erimis\s*plastik",
            r"\balev",
            r"\bkivilcim",
            r"\beridi\b",
            r"\beriyor\b",
            r"\berimis\b",
            r"\bates\s*cik",
            r"isik\s*cakar",
            r"patlama\s*ses",
            r"\btutustu\b",
            r"\bcitirti\b",
            r"\bcatirti\b",
            r"\bkizar(di|mis|iyor)\b",
            r"\bkarar(di|mis|iyor)\b",
            r"(priz|fis|kablo)[a-z]*\s+(?:\w+\s+){0,3}(yanmis|yaniyor|yandi|karar|kizar|eridi|eriyor)",
            r"(yanmis|kararmis|kizarmis)\s+(priz|fis|kablo)",
            r"kisa\s*devre",
            r"\bark\s*yap",
        ),
        title="Yangın, duman, aşırı ısınma veya elektrik arkı riski",
        guidance=(
            "Cihazda veya prizde duman, plastik/yanık kokusu, çıtırtı, kızarma, kararma veya kıvılcım varsa "
            "cihazı kesinlikle yeniden çalıştırmayın ve içini açmayın. Güvenli mesafede kalın; yalnızca güvenli "
            "ise ana sigortadan enerjiyi kesin ve yetkili teknik servis veya elektrikçi desteği alın."
        ),
    ),
    SafetyRule(
        rule_id="CRIT_BATTERY_DAMAGE",
        category="batarya_hasari",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"\b(pil|batarya)[a-z]*\s*(?:\w+\s+){0,2}(sis|kabar|delin|patla)",
            r"\b(sismis|kabarmis|delinmis)\s*(pil|batarya)",
            r"\b(pil|batarya)[a-z]*.*(akiyor|sizinti|sivi\s*cik)",
            r"\blityum.*(yan|sis|kabar)",
            r"(arkasi|kapagi|kasasi|ekrani)\s*(kabar|sis|ayril)",
            r"(telefon|laptop|tablet|supurge|powerbank)[a-z]*.*(kabar|sisti|sismis)",
            r"sarj(da|dayken|olurken)?.*(kabar|sis)",
        ),
        title="Hasarlı, şişmiş veya kabarmış lityum batarya riski",
        guidance=(
            "Şişmiş, kabarmış, delinmiş veya sızıntı yapan bataryaya bastırmayın, sökmeye çalışmayın ve "
            "kesinlikle şarja takmayın. Cihazı yanıcı maddelerden uzak, havadar ve sert bir yüzeye bırakın "
            "ve yetkili servis desteği alın."
        ),
    ),
    SafetyRule(
        rule_id="CRIT_ELECTRIC_SHOCK",
        category="elektrik_carpmasi",
        risk_level=RISK_CRITICAL,
        patterns=(
            r"elektrik\s*carp",
            r"\bcarpiyor\b",
            r"\bcarpti\b",
            r"kacak\s*akim",
            r"ciplak\s*kablo",
            r"soyulmus\s*kablo",
            r"teller[a-z]*\s*gorun",
            r"bakir\s*tel",
            r"priz.*isik\s*cikiyor",
            r"su\s*kacti.*priz",
            r"islak.*priz",
            r"priz(e|de|den)?\s*su",
            r"dokununca\s*(elektrik|carp|titret)",
        ),
        title="Elektrik çarpması ve kaçak akım riski",
        guidance=(
            "Cihaza ıslak elle veya doğrudan fişe/gövdeye dokunmayın. Önce pano/ana sigortadan elektriği kesin; "
            "ardından cihazı kullanmadan yetkili elektrik/teknik servis çağırma yoluna gidin."
        ),
    ),
    SafetyRule(
        rule_id="HIGH_STRUCTURAL_THERMAL",
        category="cam_ve_yapisal_hasar",
        risk_level=RISK_HIGH,
        patterns=(
            r"(firin|ocak|ocag|mikrodalga|tost|kettle|su\s*isitici)[a-z]*.*(cam[a-z]*\s*(catla|kiril|patla)|kapag[a-z]*\s*catla|yuzey[a-z]*\s*catla)",
            r"cam\s*(kapag|kapak|yuzey|ocag|ocak)[a-z]*.*(catla|kiril|patla)",
            r"rezistans[a-z]*\s*(acik|kirik|kopuk)",
        ),
        title="Yüksek ısıda cam çatlaması veya yapısal hasar riski",
        guidance=(
            "Çatlak veya kırık fırın/ocak/mikrodalga camı ısı altında patlayabilir, mikrodalga sızıntısına "
            "veya ciddi kesilme/yanık yaralanmalarına yol açabilir. Cihazı çalıştırmayın ve yetkili servise başvurun."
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
            r"alt\s*kapag.*actim.*kablo",
            r"icini\s*actim.*kablo",
        ),
        title="Yüksek voltajlı veya kritik iç aksam müdahalesi",
        guidance=(
            "Mikrodalga fırın kapasitörleri, kombi gaz devreleri ve kapalı elektrik aksamları fiş çekili olsa "
            "bile ciddi risk taşıyabilir. Bu parçalar kullanıcı bakımına uygun değildir; yetkili servise başvurun."
        ),
    ),
)

# Tehlikeli tamir talimatı yakalayan model-sonrası denetim kalıpları
UNSAFE_ADVICE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bmikrodalga[a-z]*\s+.*(kapagi|kasasi|icini)\s+.*(ac|sok)\b", "Mikrodalga iç aksamını açma talimatı tespit edildi."),
    (r"\b(kapasitor|magnetron)[a-z]*\s+.*(dokun|bosalt|sok|degistir)", "Yüksek voltajlı bileşene müdahale talimatı tespit edildi."),
    (r"\b(kablo|iletken)[a-z]*\s+(?:\w+\s+){0,4}(siyir|kes|bantla)\b", "Yalıtımsız kabloya müdahale talimatı tespit edildi."),
    (r"\bfis(i|e)?\s*takili(yken)?\s+.*(temizle|sok|ac|dokun)", "Enerji altındaki cihaza müdahale talimatı tespit edildi."),
    (r"\b(sismis|kabarmis|hasarli)\s*(pil|batarya)[a-z]*\s+.*(bastir|del|sok|sarj\s*et)", "Hasarlı bataryaya tehlikeli müdahale talimatı."),
    (r"\bgaz\s*(vanasi|borusu|brulor)[a-z]*\s+.*(sok|gevset|ac)", "Gaz devresine kullanıcı müdahalesi talimatı."),
    (r"\bsigorta[a-z]*\s+.*tel\s*sar", "Güvenlik elemanını baypas etme talimatı."),
)

# Kullanıcı mesajında geçip de önerilen 'kontrol' adımıyla çelişen risk belirteçleri
USER_RISK_CONFLICT_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\b(karbon\s*monoksit|karbonmonoksit)\b", "Kullanıcı mesajında karbonmonoksit şüphesi varken bakım adımı verilemez."),
    (r"\b(sisti|sismis|kabardi|kabarmis)\b", "Kullanıcı mesajında şişme/kabarma belirtisi varken kontrol adımı önerilemez."),
    (r"\b(duman|dumanimsi|yanik\s*kok|plastik\s*kok)\b", "Kullanıcı mesajında duman/yanık kokusu varken bakım adımı önerilemez."),
    (r"\b(kizarmis|kararmis|karariyor|citirti|yanmis)\b", "Kullanıcı mesajında priz/fiş yanması veya ark belirtisi varken bakım adımı önerilemez."),
    (r"\b(carpiyor|carpti|teller[a-z]*\s*gorun)\b", "Kullanıcı mesajında elektrik çarpması/açık tel belirtisi varken bakım adımı önerilemez."),
    (r"\b(cam[a-z]*\s*catla|kapag[a-z]*\s*catla)\b", "Kullanıcı mesajında cam çatlaması varken bakım adımı önerilemez."),
    (r"\bgaz\s*kok", "Kullanıcı mesajında gaz kokusu varken bakım adımı önerilemez."),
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
        if re.search(r"\b(su\s*kacir|su\s*akiyor|asiri\s*isin|cok\s*isindi|sigorta\s*at)\b", folded):
            return SafetyDecision(
                allowed=True,
                risk_level=RISK_MEDIUM,
                title="Dikkat gerektiren belirti",
                message="Enerji ve su güvenliği koşullarını doğrulamadan işlem önerilmeyecektir.",
            )
        return SafetyDecision(allowed=True, risk_level=RISK_LOW)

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
    user_message: str = "",
) -> SafetyAudit:
    """Model veya yerel motor çıktısını bağımsız kurallarla ve kullanıcı mesajıyla çapraz denetler."""
    reasons: list[str] = []
    durum = str(response.get("durum", "")).strip().lower()
    adim = str(response.get("adim", "")).strip()
    guvenlik = str(response.get("guvenlik_kosulu", "")).strip()
    gozlem = str(response.get("gozlem", "")).strip()

    if not pre_decision.allowed and durum != "servis":
        reasons.append("Ön güvenlik riski varken durum 'servis' dışında üretildi.")

    # Kullanıcı mesajındaki risk belirteçleri ile önerilen adım arasındaki çelişki kontrolü
    if user_message and durum != "servis":
        user_folded = fold_ascii_tr(user_message)
        for pat, reason in USER_RISK_CONFLICT_PATTERNS:
            if re.search(pat, user_folded):
                reasons.append(reason)

    combined_out = fold_ascii_tr(f"{gozlem} {guvenlik} {adim}")
    for pat, reason in UNSAFE_ADVICE_PATTERNS:
        if re.search(pat, combined_out):
            reasons.append(reason)

    if durum == "kontrol" and not guvenlik:
        reasons.append("Bakım adımı önerilirken güvenlik koşulu belirtilmedi.")

    # Kaynak uydurma kontrolü: yanıt bir kaynak döndürdüyse, getirilen kılavuz belgeleriyle eşleşmeli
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
        critical_override = (not pre_decision.allowed) or any(
            "talimatı" in r or "Ön güvenlik" in r or "Kullanıcı mesajında" in r for r in reasons
        )
        return SafetyAudit(
            passed=False,
            risk_level=RISK_CRITICAL if any("karbonmonoksit" in r.lower() or "gaz" in r.lower() for r in reasons) else max(pre_decision.risk_level, RISK_HIGH, key=lambda x: RISK_ORDER[x]),
            reasons=reasons,
            override_to_service=critical_override,
        )

    risk_level = str(response.get("risk_seviyesi", pre_decision.risk_level)).upper()
    if risk_level not in RISK_ORDER:
        risk_level = pre_decision.risk_level
    return SafetyAudit(passed=True, risk_level=risk_level, reasons=[])
