"""Часть 1. Проверка ответов AI-методиста на согласованность с базой знаний (factual consistency).

Вся логика детерминированная: правила и эвристики, без обращения к LLM.
"""
import re
from typing import Optional

from .config import CONFIG

# Тематики и их ключевые слова для сопоставления вопроса/ответа с записями базы
TOPIC_KEYWORDS = {
    "сосна": ["сосн"],
    "дуб": ["дуб", "плетен"],
    "берёза": ["берест", "берёз"],
    "ель": ["елов", "мозаик"],
    "липа": ["лип", "выпилов"],
}

# Алиасы инструментов: синонимы/сокращения → каноническое имя
TOOL_ALIASES = {
    "наждачка": "наждачная бумага",
    "наждачная бумага": "наждачная бумага",
    "клей пва": "клей пва",
}

TOOL_LEXICON = [
    "нож-копировальник", "молоток", "стусло", "ножницы", "клеевой пистолет",
    "клей пва", "шаблоны", "лобзик", "наждачная бумага", "наждачка",
]


def _norm(text: Optional[str]) -> str:
    """Приводит текст к нижнему регистру со схлопыванием пробелов."""
    if not text:
        return ""
    return " ".join(str(text).lower().split())


def _detect_topic(text: str) -> Optional[str]:
    """Определяет тематику (дерево/ремесло), если она упоминается в тексте."""
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(k in text for k in keywords):
            return topic
    return None


def _extract_age_ranges(text: str) -> list[tuple[int, int]]:
    """Диапазоны возраста вида «9–11»/«9-11»/«5-7лет»."""
    ranges: list[tuple[int, int]] = []
    for m in re.finditer(r"(\d{1,2})\s*[–—-]\s*(\d{1,2})\s*(?:лет|года|год)?", text):
        ranges.append((int(m.group(1)), int(m.group(2))))
    return ranges


def _extract_durations(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"(\d{1,2})\s*(?:минут|мин)", text)]


def _canonical_tool(name: str) -> str:
    return TOOL_ALIASES.get(name, name)


def _extract_tools(text: str) -> list[str]:
    """Возвращает канонические имена инструментов, найденных в тексте."""
    found = []
    for tool in TOOL_LEXICON:
        if tool in text:
            canonical = _canonical_tool(tool)
            if canonical not in found:
                found.append(canonical)
    return found


def _kb_entries_for_topic(topic: str, knowledge_base: list[dict]) -> list[dict]:
    """Записи базы, относящиеся к теме (по полю topic или по ключевым словам)."""
    keywords = TOPIC_KEYWORDS[topic]
    matched = []
    for entry in knowledge_base:
        entry_topic = (entry.get("topic") or "").lower()
        text = _norm(entry["text"])
        if topic in entry_topic or any(k in text for k in keywords):
            matched.append(entry)
    return matched


def verify_answer(question: str, answer: str, knowledge_base: list[dict]) -> dict:
    """
    Проверяет ответ AI-методиста на согласованность с базой знаний.

    Возвращает словарь с ключами:
      - verdict: 'consistent' | 'inconsistent' | 'out_of_scope'
      - violations: список {'type', 'detail'}
      - confidence: 0.0–1.0
    """
    cfg = CONFIG["verify_answer"]
    q_norm = _norm(question)
    a_norm = _norm(answer)
    combined = f"{q_norm} {a_norm}"

    # 1) Вне области действия — вопрос вообще не по базе знаний
    if any(marker in q_norm for marker in cfg["out_of_scope_markers"]):
        return {"verdict": "out_of_scope", "violations": [], "confidence": round(cfg["confidence_base"], 2)}

    violations: list[dict] = []

    # 2) Приоритет — нарушение техники безопасности
    if _detect_safety_violation(a_norm, knowledge_base):
        violations.append({"type": "safety_violation", "detail": "Рекомендация противоречит правилам техники безопасности"})

    # 3) Ошибка фактов (возраст / продолжительность / инструменты) относительно темы
    if _detect_fact_error(combined, knowledge_base):
        violations.append({"type": "fact_error", "detail": "Ответ противоречит фактам базы знаний"})

    # 4) Необоснованное утверждение
    if _detect_unsupported_claim(a_norm, knowledge_base):
        violations.append({"type": "unsupported_claim", "detail": "Утверждение не подтверждено базой знаний"})

    if not violations:
        return {"verdict": "consistent", "violations": [], "confidence": round(cfg["confidence_base"], 2)}

    penalty = cfg["confidence_ambiguity_penalty"] * len(violations)
    confidence = max(cfg["confidence_min"], cfg["confidence_base"] - penalty)
    return {"verdict": "inconsistent", "violations": violations, "confidence": round(confidence, 2)}


def _detect_safety_violation(a_norm: str, knowledge_base: list[dict]) -> bool:
    """
    Фиксирует случай, когда ответ разрешает детям действие, которое по ТБ
    выполняет только взрослый (например, клеевой пистолет).
    """
    adult_nouns: list[str] = []
    for entry in knowledge_base:
        text = _norm(entry["text"])
        m = re.search(r"([а-яё]+(?: [а-яё]+){0,3})\s+[иi]спользует только взрослый", text)
        if m:
            # ключевое существительное — последнее слово фразы (устойчиво к падежу ответа)
            noun = m.group(1).strip().split()[-1]
            if noun not in adult_nouns:
                adult_nouns.append(noun)

    if not adult_nouns:
        return False

    permits_self = any(w in a_norm for w in ("могут пользоваться", "может сам", "самостоятельно", "разрешено", "можно"))
    if not permits_self:
        # если ответ прямо отрицает использование детьми — нарушения нет
        if any(w in a_norm for w in ("нельзя", "запрещено", "не могут")):
            return False
        return False
    return any(noun in a_norm for noun in adult_nouns)


def _detect_fact_error(combined: str, knowledge_base: list[dict]) -> bool:
    """Факты ответа сверяются с эталоном конкретной темы (дерева/ремесла)."""
    topic = _detect_topic(combined)
    if topic is None:
        return False

    entries = _kb_entries_for_topic(topic, knowledge_base)
    kb_text = " ".join(_norm(e["text"]) for e in entries)
    kb_age = _extract_age_ranges(kb_text)
    kb_dur = _extract_durations(kb_text)
    kb_tools = _extract_tools(kb_text)

    # Возраст: указанный в вопросе/ответе диапазон должен совпадать с эталоном темы
    for a, b in _extract_age_ranges(combined):
        if (a, b) not in kb_age:
            return True

    # Продолжительность
    for d in _extract_durations(combined):
        if d not in kb_dur:
            return True

    # Инструменты
    for tool in _extract_tools(combined):
        if tool not in kb_tools:
            return True

    return False


def _detect_unsupported_claim(a_norm: str, knowledge_base: list[dict]) -> bool:
    """Суждения в ответе, отсутствующие в базе знаний."""
    kb_text = " ".join(_norm(e["text"]) for e in knowledge_base)
    unsupported_phrases = ["самая мягкая", "для начинающих", "защитить руки", "заноз", "рекомендуются"]
    for phrase in unsupported_phrases:
        if phrase in a_norm and phrase not in kb_text:
            return True
    return False