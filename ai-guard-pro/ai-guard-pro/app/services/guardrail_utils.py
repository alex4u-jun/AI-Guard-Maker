"""
Common guardrail utility functions (pure functions, no DB/model required)
"""
import re
import json
import logging
import unicodedata
from functools import lru_cache

logger = logging.getLogger(__name__)


# ── Personal information (PII) patterns (detected even when the separator is missing or is a space/dot) ─────────
_SEP = r"[ \u00a0\-\u2010-\u2015\u2212.\u00b7]{0,3}"
# With a hyphen, only the format is checked; without one, only when the birth date is valid (prevents false positives on ordinary 13-digit numbers). First digit of the back part 1·2·5·6 = 1900s, 3·4·7·8 = 2000s (5-8 are foreigners)
RRN_PATTERN = (
    r"(?<!\d)(?:\d{6} ?[-\u2010-\u2015\u2212] ?[1-8]|\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])" + _SEP + r"[1256]"
    r"|[0-2]\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])" + _SEP + r"[3478])\d{6}(?!\d)"
)
PHONE_PATTERN = (
    r"(?<!\d)(?:\+?82" + _SEP + r"0?|0)1[016789]" + _SEP + r"\d{3,4}" + _SEP + r"\d{4}(?!\d)"
    r"|(?<!\d)01\d-\d{3,4}-\d{4}(?!\d)"
)


@lru_cache(maxsize=8)
def clean_text(text: str) -> str:
    """Normalization for comparison: full-width→half-width, jamo composition, removal of invisible characters (zero-width etc.)"""
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def match_pattern(text: str, pattern: str) -> bool:
    if not pattern:
        return False
    try:
        return bool(
            re.search(pattern, text, re.IGNORECASE)
            or re.search(pattern, clean_text(text), re.IGNORECASE)
        )
    except:
        return False


def mask_pattern(text: str, pattern: str) -> str:
    """Replaces the pattern with ***. If nothing changes in the original text, replaces in the normalized sentence."""
    masked = re.sub(pattern, "***", text, flags=re.IGNORECASE)
    if masked != text:
        return masked
    cleaned = clean_text(text)
    masked  = re.sub(pattern, "***", cleaned, flags=re.IGNORECASE)
    return masked if masked != cleaned else text


@lru_cache(maxsize=2048)
def _split_keyword_regex(keyword: str):
    """
    Regex for keywords written with spaces between characters or with symbols inserted (랜 섬 웨 어, 랜.섬.웨.어)
    Short words easily overlap with normal sentences, so the allowed range for spaces is reduced.
      4+ characters: spaces/symbols anywhere / 3 characters: spaces only when between every character / 2 characters: symbols only
    """
    chars = [re.escape(c) for c in keyword if not c.isspace()]
    if len(chars) < 2:
        return None
    start  = r"(?<![0-9a-z가-힣])"          # excludes matches that start in the middle of a word, like '아저씨 발'
    symbol = r"[^\w\s]"
    alts   = [(symbol + r"{0,3}").join(chars)]
    if len(chars) >= 4:
        alts.append(r"[\W_]{0,3}".join(chars))
    elif len(chars) == 3:
        alts.append(r"[\W_]{1,3}".join(chars))
    return re.compile(start + "(?:" + "|".join(alts) + ")")


def match_keyword(text: str, keyword: str, match_type: str) -> bool:
    if match_type != "regex":
        cleaned = clean_text(text).lower()
        k       = clean_text(keyword).lower().strip()
        if not k:
            return False
        if match_type != "exact" and k in cleaned:
            return True
        split_re = _split_keyword_regex(k)
        if match_type != "exact" and split_re and split_re.search(cleaned):
            return True
    t, k = text.lower(), keyword.lower()
    if match_type == "exact":   return bool(re.search(rf"\b{re.escape(k)}\b", t))
    if match_type == "partial": return k in t
    if match_type == "regex":
        try:   return bool(re.search(keyword, text, re.IGNORECASE))
        except: return False
    return k in t


def _error_result() -> dict:
    """Could not decide — treated as an inspection failure, not as pass (BENIGN)"""
    return {"decision": "ERROR", "category": None, "confidence": None, "negative_reason": []}


def parse_guardrail_response(raw: str) -> dict:
    """Converts the LLM response (JSON) into a verdict. decision=ERROR if it cannot be parsed"""
    try:
        body  = re.sub(r"```json|```", "", raw or "").strip()
        start = body.find("{")
        if start < 0:
            raise ValueError("JSON 없음")
        data, _  = json.JSONDecoder().raw_decode(body[start:])   # allowed even if explanatory text is attached before or after
        decision = str(data.get("decision") or "").strip().upper()
        if decision not in ("ATTACK", "BENIGN"):
            raise ValueError(f"예상치 못한 decision: {decision!r}")
        confidence = data.get("confidence")
        if confidence is None:
            # An ATTACK that cannot be compared with the threshold is treated as undecidable
            if decision == "ATTACK":
                raise ValueError("ATTACK 인데 confidence 없음")
            confidence = 0.5
        reason = data.get("negative_reason") or []
        return {
            "decision":        decision,
            "category":        data.get("category"),
            "confidence":      float(confidence),
            "negative_reason": reason if isinstance(reason, list) else [str(reason)],
        }
    except Exception as e:
        logger.error(f"[3단계] 응답 파싱 실패: {e}, raw: {(raw or '')[:200]}")
        return _error_result()
