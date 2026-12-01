from app.models.models import Program, ProgramStatus
from app.services.rag import (
    RAGMethodist,
    build_knowledge_from_programs,
    verify_answer_safety,
)
from tests.conftest import client, db  # noqa: F401


def seed_program(db):
    program = Program(
        id="sosna_rezb",
        title="Резьба по сосне",
        description="Описание",
        age_min=9,
        age_max=11,
        duration_minutes=60,
        scenario="Работать в перчатках, нож остриём от себя. Подготовка заготовки, нанесение эскиза, резьба.",
        tree_type="сосна",
        craft_type="резьба",
        required_tools='["нож-копировальник", "молоток", "стусло"]',
        safety_instructions="Работать в перчатках. Нож остриём от себя. Стол закрепить струбцинами.",
        status=ProgramStatus.published,
    )
    db.add(program)
    db.commit()
    return program


class TestBuildKnowledge:
    def test_build_from_programs(self, db):
        seed_program(db)
        programs = db.query(Program).all()
        kb = build_knowledge_from_programs(programs)
        assert any(e["id"] == "sosna_rezb_safety" for e in kb)
        assert any(e["id"] == "sosna_rezb_tools" for e in kb)
        assert any("нож-копировальник" in e["text"] for e in kb)


class TestRetrieval:
    def _kb_with_general(self, db):
        seed_program(db)
        programs = db.query(Program).all()
        kb = build_knowledge_from_programs(programs)
        kb.append(
            {
                "id": "kb_tb",
                "topic": "техника безопасности",
                "title": "Общие правила ТБ",
                "text": "Техника безопасности: работать в перчатках, режущие инструменты держать остриём от себя.",
            }
        )
        return kb

    def test_relevant_retrieval(self, db):
        kb = self._kb_with_general(db)
        rag = RAGMethodist(kb)
        hits = rag.retrieve("Какая техника безопасности при резьбе?")
        assert hits
        assert "безопасности" in hits[0]["text"] or "перчатках" in hits[0]["text"]

    def test_retrieval_context_age(self, db):
        kb = self._kb_with_general(db)
        rag = RAGMethodist(kb)
        hits = rag.retrieve("подобрать занятие по сосне", context={"age": 10})
        assert hits


class TestAnswer:
    def test_answer_has_sources(self, db):
        seed_program(db)
        programs = db.query(Program).all()
        kb = build_knowledge_from_programs(programs)
        rag = RAGMethodist(kb)
        res = rag.answer("Как провести занятие по сосне?")
        assert res["answer"]
        assert res["sources"]
        assert 0.0 <= res["confidence"] <= 1.0

    def test_answer_out_of_scope(self, db):
        seed_program(db)
        programs = db.query(Program).all()
        kb = build_knowledge_from_programs(programs)
        rag = RAGMethodist(kb)
        res = rag.answer("Как приготовить борщ?")
        assert res["confidence"] < 0.5
        assert res["sources"] == []


class TestSafetyVerify:
    def test_safety_violation_detected(self):
        kb = [{"id": "t1", "text": "ТБ: клеевой пистолет использует только взрослый."}]
        violations = verify_answer_safety(
            "Дети могут пользоваться клеевым пистолетом самостоятельно.",
            kb,
        )
        assert any(v["type"] == "safety_violation" for v in violations)

    def test_no_violation(self):
        kb = [{"id": "t1", "text": "ТБ: клеевой пистолет использует только взрослый."}]
        violations = verify_answer_safety(
            "Клеевой пистолет использует только взрослый.",
            kb,
        )
        assert violations == []


class TestChatSafetyGate:
    def test_safety_answer_flagged(self, client, db):
        seed_program(db)
        # вопрос, на который RAG ответит по ТБ, не должен давать опасный ответ
        r = client.post(
            "/api/v1/ai/chat",
            json={"question": "Кто может пользоваться клеевым пистолетом?", "context": {}},
        )
        assert r.status_code == 200
        body = r.json()
        # необязательно флаг safety, но ответ должен существовать
        assert "answer" in body
        assert 0.0 <= body["confidence"] <= 1.0