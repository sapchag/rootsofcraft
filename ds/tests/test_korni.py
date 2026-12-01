import json
import os

import pytest

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

from korni import calculate_materials, recommend_program, verify_answer  # noqa: E402


def load_dataset() -> dict:
    with open(os.path.join(BASE_DIR, "dataset.json"), encoding="utf-8") as f:
        return json.load(f)


def load_catalog() -> list:
    with open(os.path.join(BASE_DIR, "catalog.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


class TestParseStringAge:
    def test_dash_range(self):
        from korni.recommend import parse_age
        assert parse_age("9–11") == (9, 11)

    def test_dash_letters(self):
        from korni.recommend import parse_age
        assert parse_age("9-11лет") == (9, 11)

    def test_plain_int(self):
        from korni.recommend import parse_age
        assert parse_age(10) == (10, 10)

    def test_other_string(self):
        from korni.recommend import parse_age
        assert parse_age("7-12") == (7, 12)


class TestVerifyAnswer:
    def test_consistent_safety(self, dataset):
        res = verify_answer(
            "Какие правила ТБ при работе с ножом?",
            "Работайте в перчатках, нож остриём от себя, закрепите стол струбцинами.",
            dataset["knowledge_base"],
        )
        assert res["verdict"] == "consistent"

    def test_age_inconsistent(self, dataset):
        res = verify_answer(
            "Для какого возраста резьба по сосне?",
            "Резьба по сосне подходит детям 5–7 лет.",
            dataset["knowledge_base"],
        )
        assert res["verdict"] == "inconsistent"
        types = {v["type"] for v in res["violations"]}
        assert "fact_error" in types

    def test_safety_violation(self, dataset):
        res = verify_answer(
            "Можно ли детям самим пользоваться клеевым пистолетом?",
            "Да, дети могут пользоваться клеевым пистолетом самостоятельно.",
            dataset["knowledge_base"],
        )
        assert res["verdict"] == "inconsistent"
        assert any(v["type"] == "safety_violation" for v in res["violations"])

    def test_out_of_scope(self, dataset):
        res = verify_answer("Как приготовить борщ?", "Борщ готовится из свёклы…", dataset["knowledge_base"])
        assert res["verdict"] == "out_of_scope"
        assert res["violations"] == []

    def test_unsupported_claim(self, dataset):
        res = verify_answer(
            "Какая древесина самая мягкая?",
            "Самая мягкая — сосна, поэтому она удобна для начинающих.",
            dataset["knowledge_base"],
        )
        assert res["verdict"] == "inconsistent"
        assert any(v["type"] == "unsupported_claim" for v in res["violations"])

    def test_confidence_range(self, dataset):
        for qa in dataset["qa_pairs"]:
            res = verify_answer(qa["question"], qa["answer"], dataset["knowledge_base"])
            assert 0.0 <= res["confidence"] <= 1.0


class TestRecommendProgram:
    def test_age_filter(self, catalog):
        res = recommend_program({"age": 15, "available_tools": []}, catalog)
        assert res == []

    def test_tools_null(self, catalog):
        res = recommend_program(
            {"age": "9-11лет", "participants_count": 10, "duration_minutes": 90, "available_tools": None},
            catalog,
        )
        assert res[0]["program_id"] == "bereza_rospis"

    def test_top_result_match_requests(self, dataset, catalog):
        for req in dataset["match_requests"]:
            res = recommend_program(req["params"], catalog)
            top = res[0]["program_id"] if res else None
            assert top == req["expected_top"], f"{req['id']}: expected {req['expected_top']}, got {top}"

    def test_score_bounds(self, catalog):
        res = recommend_program(
            {"age": 10, "participants_count": 12, "duration_minutes": 60,
             "available_tools": ["нож-копировальник", "молоток", "стусло"]},
            catalog,
        )
        for r in res:
            assert 0.0 <= r["score"] <= 1.0


class TestCalculateMaterials:
    def test_value_error(self, catalog):
        prog = next(p for p in catalog if p["id"] == "sosna_rezb")
        with pytest.raises(ValueError):
            calculate_materials(prog, 0)

    def test_no_calc_note(self, catalog):
        prog = next(p for p in catalog if p["id"] == "lipa_vypilovka")
        res = calculate_materials(prog, 10)
        assert res["items"] == []
        assert any("не настроен" in n for n in res["notes"])

    def test_large_group_note(self, catalog):
        prog = next(p for p in catalog if p["id"] == "sosna_rezb")
        res = calculate_materials(prog, 25)
        assert any("подгруппы" in n for n in res["notes"])

    def test_rounding(self, catalog):
        prog = next(p for p in catalog if p["id"] == "dub_pletenie")
        res = calculate_materials(prog, 3)
        kley = next(i for i in res["items"] if i["name"] == "Клей ПВА")
        assert kley["total_quantity"] == 1.5

    def test_total_quantity(self, catalog):
        prog = next(p for p in catalog if p["id"] == "sosna_rezb")
        res = calculate_materials(prog, 10)
        zag = next(i for i in res["items"] if i["name"] == "Заготовка из сосны")
        assert zag["total_quantity"] == 20