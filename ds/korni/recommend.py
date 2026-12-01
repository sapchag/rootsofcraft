"""Часть 2. Рекомендация программы по параметрам специалиста.

Детерминированная эвристика: age-фильтр + взвешенная оценка возраста,
продолжительности и доступности инструментов. Обработка «грязных» параметров.
"""
import re
from typing import Optional

from .config import CONFIG


def parse_age(value) -> Optional[tuple[int, int]]:
    """
    Возвращает диапазон возраста (min, max). Принимает int или строки вида
    '9–11', '9-11лет', '7-12', '10'.
    """
    if value is None:
        return None
    s = str(value).strip().lower()
    m = re.match(r"^(\d{1,2})\s*[–—-]\s*(\d{1,2})", s)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        return (lo, hi) if lo <= hi else (hi, lo)
    m2 = re.match(r"^(\d{1,2})$", s)
    if m2:
        v = int(m2.group(1))
        return (v, v)
    return None


def _age_fit_score(age_range: Optional[tuple[int, int]], program: dict) -> float:
    """Насколько возраст участников попадает в возрастную вилку программы (0–1)."""
    if age_range is None:
        return 0.0
    user_lo, user_hi = age_range
    p_lo, p_hi = program["age_min"], program["age_max"]
    # одиночный возраст (точка): 1.0, если внутри вилки программы
    if user_lo == user_hi:
        return 1.0 if p_lo <= user_lo <= p_hi else 0.0
    # интервал: доля перекрытия относительно длины пользовательского интервала
    overlap = min(user_hi, p_hi) - max(user_lo, p_lo)
    if overlap >= 0:
        user_span = max(1, user_hi - user_lo)
        return overlap / user_span
    return 0.0


def _duration_fit_score(duration: Optional[int], program: dict) -> float:
    """Близость продолжительности (0–1), с допуском из конфигурации."""
    tolerance = CONFIG["recommend_program"]["duration_tolerance_minutes"]
    if duration is None:
        target = (program["age_min"] + program["age_max"]) / 2
        diff = abs(program["duration_minutes"] - 45.0)
        return max(0.0, 1.0 - diff / (2 * tolerance))
    diff = abs(duration - program["duration_minutes"])
    if diff <= tolerance:
        return 1.0
    return max(0.0, 1.0 - (diff - tolerance) / (2 * tolerance))


def _tools_score(available_tools, program: dict) -> float:
    """Доля требуемых инструментов, доступных у специалиста."""
    required = program.get("required_tools") or []
    if not required:
        # Нет данных о требуемых инструментах — нейтральный (не максимальный) балл,
        # чтобы программа с «пустыми» required_tools не выигрывала у точных совпадений по длительности.
        return 0.5
    available = set(t.lower() for t in (available_tools or []) if t)
    if not available:
        return 0.0
    matched = sum(1 for t in required if t.lower() in available)
    return matched / len(required)


def recommend_program(params: dict, programs: list[dict]) -> list[dict]:
    """
    Возвращает ранжированный список словарей:
    {program_id, score (0–1), reasons (list[str]), missing_tools (list[str])}.
    """
    cfg = CONFIG["recommend_program"]
    weights = cfg["weights"]

    age_range = parse_age(params.get("age"))
    duration = params.get("duration_minutes")
    available_tools = params.get("available_tools")

    if age_range is not None and age_range[0] == age_range[1]:
        user_age = age_range[0]
    else:
        user_age = None

    # Фильтр по возрасту: программа не подходит, если возраст вне вилки
    eligible = []
    for program in programs:
        p_lo, p_hi = program["age_min"], program["age_max"]
        if age_range is not None:
            # если задан одиночный возраст или интервал — должен пересекаться с вилкой
            overlap = min(age_range[1], p_hi) - max(age_range[0], p_lo)
            if overlap < 0:
                continue
        eligible.append(program)

    results = []
    for program in eligible:
        age_score = _age_fit_score(age_range, program)
        dur_score = _duration_fit_score(duration, program)
        tools_score = _tools_score(available_tools, program)

        if age_score == 0.0:
            continue

        # Веса из конфигурации нормализованы к 1.0
        score = weights["age"] * age_score + weights["duration"] * dur_score + weights["tools"] * tools_score
        score = round(min(1.0, score), 3)

        reasons: list[str] = []
        if age_score > 0:
            reasons.append("возраст подходит")
        if dur_score >= 1.0:
            reasons.append("подходит по продолжительности")
        if tools_score >= 1.0:
            reasons.append("все инструменты есть")
        elif tools_score > 0.5:
            reasons.append("большинство инструментов доступно")

        required = set(t.lower() for t in (program.get("required_tools") or []))
        avail = set(t.lower() for t in (available_tools or []) if t)
        missing_tools = sorted(required - avail)

        results.append({
            "program_id": program["id"],
            "score": score,
            "reasons": reasons,
            "missing_tools": missing_tools,
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return results