"""Точка входа пайплайна обработки данных платформы «Корни ремесла».

Запуск: python main.py
Печатает результаты трёх частей: проверка ответов, подбор программы, расчёт материалов.
"""

import json
import os

from korni import recommend_program, calculate_materials, verify_answer

BASE_DIR = os.path.dirname(__file__)


def load_json(name: str):
    with open(os.path.join(BASE_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def part1(dataset: dict) -> None:
    print("=" * 60)
    print("ЧАСТЬ 1. Проверка ответов AI-методиста (factual consistency)")
    print("=" * 60)
    kb = dataset["knowledge_base"]
    for qa in dataset["qa_pairs"]:
        result = verify_answer(qa["question"], qa["answer"], kb)
        status = "OK " if result["verdict"] == qa["expected"] else "MISMATCH "
        print(f"{qa['id']}: verdict={result['verdict']:<14} expected={qa['expected']:<12} "
              f"conf={result['confidence']:.2f} violations={len(result['violations'])}  {status}")


def part2(dataset: dict, catalog: list) -> None:
    print()
    print("=" * 60)
    print("ЧАСТЬ 2. Рекомендация программы по параметрам")
    print("=" * 60)
    for req in dataset["match_requests"]:
        result = recommend_program(req["params"], catalog)
        top = result[0] if result else None
        top_id = top["program_id"] if top else None
        expected = req["expected_top"]
        status = "OK " if top_id == expected else "MISMATCH "
        print(f"{req['id']}: top={top_id!s:<14} expected={expected!s:<14} score={top['score'] if top else '-'}  {status}")


def part3(catalog: list) -> None:
    print()
    print("=" * 60)
    print("ЧАСТЬ 3. Расчёт материалов")
    print("=" * 60)
    for program_id in ["sosna_rezb", "dub_pletenie", "bereza_rospis", "el_mozaika", "lipa_vypilovka"]:
        program = next(p for p in catalog if p["id"] == program_id)
        for count in (5, 10, 25):
            try:
                res = calculate_materials(program, count)
                items = res["items"]
                total = sum(i["total_quantity"] for i in items)
                print(f"{program_id}  n={count:<3} items={len(items)} total={total:.1f} notes={len(res['notes'])}")
            except ValueError as e:
                print(f"{program_id}  n={count} -> {e}")


def main() -> None:
    dataset = load_json("dataset.json")
    catalog = load_json("catalog.json")
    part1(dataset)
    part2(dataset, catalog)
    part3(catalog)


if __name__ == "__main__":
    main()