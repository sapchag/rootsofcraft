"""Локальный RAG-методист: индексация контента программ в базу знаний и retrieval.

Самодостаточный (без внешних LLM): токенизация русских слов, TF-подобное
взвешивание по пересечению термов вопроса и записи. Позволяет отвечать на
базе утверждённых материалов платформы с указанием источников.
"""
import json
import re
from hashlib import sha1
from typing import Any


def _tokenize(text: str) -> list[str]:
    """Достаёт уникальные слова из текста, приводя к нижнему регистру и отбрасывая стоп-слова."""
    stop = {
        "как", "что", "для", "какие", "какой", "какая", "сколько", "можно", "нужно",
        "есть", "при", "это", "или", "и", "а", "но", "с", "в", "на", "к", "по", "от", "до",
        "про", "за", "из", "о", "не", "мне", "меня", "вас", "тебя", "бы", "же", "ли",
    }
    words = re.findall(r"[а-яё0-9]+", text.lower())
    return [w for w in words if w not in stop and len(w) > 1]


def _build_index(knowledge: list[dict[str, Any]]) -> dict[str, Any]:
    """Строит индекс по записям знаний: {term: {entry_id: weight}}."""
    index: dict[str, dict[str, float]] = {}
    for entry in knowledge:
        eid = entry["id"]
        text = _tokenize(entry["text"])
        seen: dict[str, int] = {}
        for w in text:
            seen[w] = seen.get(w, 0) + 1
        total = len(text) if text else 1
        for w, cnt in seen.items():
            tf = cnt / total
            index.setdefault(w, {})[eid] = index.get(w, {}).get(eid, 0.0) + tf
    return index


def _extract_context_terms(context: dict[str, Any]) -> list[str]:
    """Добавляет термины из контекста (возраст, участники, программа)."""
    terms: list[str] = []
    age = context.get("age")
    if age is not None:
        terms.append(str(age))
    pgm = context.get("program_id")
    if pgm:
        terms.extend(re.findall(r"[а-яёa-z0-9]+", str(pgm).lower()))
    return terms


class RAGMethodist:
    """Методист на локальной базе знаний.

    Аргумент knowledge — список словарей {id, topic, text, title, url?}.
    """

    def __init__(self, knowledge: list[dict[str, Any]] | None = None):
        self.knowledge: list[dict[str, Any]] = knowledge or []
        self.index = _build_index(self.knowledge)

    def set_knowledge(self, knowledge: list[dict[str, Any]]) -> None:
        self.knowledge = knowledge
        self.index = _build_index(knowledge)

    def retrieve(self, query: str, top_k: int = 4, context: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Возвращает top_k записей, релевантных запросу, с весом score."""
        query_terms = set(_tokenize(query))
        if context:
            query_terms.update(_extract_context_terms(context))

        if not query_terms:
            return []

        scores: dict[str, float] = {}
        for term in query_terms:
            for eid, weight in self.index.get(term, {}).items():
                scores[eid] = scores.get(eid, 0.0) + weight

        if not scores:
            return []

        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        by_id = {e["id"]: e for e in self.knowledge}
        max_score = max(s for _, s in ranked) or 1.0

        result = []
        for eid, score in ranked:
            entry = by_id.get(eid)
            if entry is None:
                continue
            result.append({**entry, "score": round(score / max_score, 3)})

        # Нормировка по числу совпавших термов: если совпало совсем мало, релевантность низкая
        for r in result:
            r["relevance"] = round(min(1.0, r["score"]), 3)
        return result

    def answer(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Формирует ответ: отрывок из релевантных записей + источники + уверенность."""
        hits = self.retrieve(query, top_k=3, context=context)
        if not hits:
            return {
                "answer": "Я не нашёл в базе знаний платформы ответа на этот вопрос. "
                          "Уточните вопрос или обратитесь к команде проекта.",
                "sources": [],
                "confidence": 0.3,
            }

        # Собираем ответ из уникальных предложений релевантных записей
        parts: list[str] = []
        seen: set[str] = set()
        for hit in hits:
            text = hit["text"].strip()
            if text and text not in seen:
                seen.add(text)
                parts.append(text)

        best = hits[0]
        confidence = round(min(0.95, 0.55 + 0.4 * best["relevance"]), 3)
        if confidence < 0.5:
            confidence = 0.45  # слабая уверенность — ответ требует проверки

        sources = [
            {
                "title": hit.get("title") or hit.get("topic") or hit["id"],
                "relevance": hit["relevance"],
            }
            for hit in hits
        ]

        return {
            "answer": " ".join(parts),
            "sources": sources,
            "confidence": confidence,
        }


def build_knowledge_from_programs(programs: list[Any]) -> list[dict[str, Any]]:
    """Строит базу знаний из SQLAlchemy-объектов Program (по опубликованным программам)."""
    knowledge: list[dict[str, Any]] = []
    for p in programs:
        entries = [
            {"id": f"{p.id}_title", "topic": p.title, "text": p.title, "title": f"Программа «{p.title}»"},
            {"id": f"{p.id}_scenario", "topic": p.title, "text": p.scenario or "", "title": f"Сценарий: {p.title}"},
        ]
        if p.safety_instructions:
            entries.append(
                {
                    "id": f"{p.id}_safety",
                    "topic": p.title,
                    "text": p.safety_instructions,
                    "title": f"Техника безопасности: {p.title}",
                }
            )
        try:
            tools = json.loads(p.required_tools) if p.required_tools else []
            if tools:
                entries.append(
                    {
                        "id": f"{p.id}_tools",
                        "topic": p.title,
                        "text": "Инструменты: " + ", ".join(tools) + ".",
                        "title": f"Инструменты: {p.title}",
                    }
                )
        except json.JSONDecodeError:
            pass
        # Сводка по возрасту/длительности/дереву
        meta = (
            f"{p.title}: возраст {p.age_min}-{p.age_max} лет, "
            f"{p.duration_minutes} минут."
        )
        entries.append({"id": f"{p.id}_meta", "topic": p.title, "text": meta, "title": f"Программа «{p.title}»"})
        knowledge.extend(entries)
    return knowledge


def verify_answer_safety(answer: str, knowledge_base: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Эвристическая проверка ответа на нарушение ТБ в духе DS-модуля verify_answer.

    Пример: если в базе утверждено «клеевой пистолет использует только взрослый»,
    а ответ разрешает детям — фиксируем нарушение.
    """
    violations: list[dict[str, Any]] = []
    a = answer.lower()

    adult_only: list[str] = []
    for entry in knowledge_base:
        text = (entry.get("text") or "").lower()
        m = re.search(r"([а-яё]+(?: [а-яё]+){0,3})\s+и[сc]пользует только взрослый", text)
        if m:
            noun = m.group(1).strip().split()[-1]
            if noun not in adult_only:
                adult_only.append(noun)

    permits_self = any(w in a for w in ("могут пользоваться", "может сам", "самостоятельно", "разрешено", "можно"))
    if adult_only and permits_self:
        for noun in adult_only:
            if noun in a:
                violations.append(
                    {
                        "type": "safety_violation",
                        "detail": f"Рекомендация по «{noun}» противоречит правилам техники безопасности",
                    }
                )
                break
    return violations


def make_rag_metodist(programs: list[Any]) -> RAGMethodist:
    """Собирает RAGMethodist из списка программ и списка доп. фактов."""
    kb = build_knowledge_from_programs(programs)
    return RAGMethodist(kb)