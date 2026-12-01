"""Часть 3. Расчёт материалов для занятия по программе и числу участников."""
from .config import CONFIG


def calculate_materials(program: dict, participants_count: int) -> dict:
    """
    Возвращает {'items': [...], 'notes': [...]}.

    - participants_count <= 0 → ValueError
    - program без materials_calc → items пустой + пояснительная note
    - большая группа (> CONFIG порог) → note о делении на подгруппы
    - total_quantity округляется до 1 знака
    """
    if participants_count <= 0:
        raise ValueError("participants_count должен быть положительным числом")

    threshold = CONFIG["calculate_materials"]["large_group_threshold"]
    notes: list[str] = []

    calc = program.get("materials_calc")
    items: list[dict] = []
    if not calc:
        notes.append("Расчет материалов не настроен: у программы нет данных о расходе")
    else:
        for row in calc:
            per_person = float(row.get("per_person", 0))
            total = round(per_person * participants_count, 1)
            items.append({
                "name": row.get("name", ""),
                "quantity_per_person": per_person,
                "total_quantity": total,
                "unit": row.get("unit", ""),
            })

    if participants_count > threshold:
        notes.append(f"Группа больше {threshold} человек — рекомендуется разделить участников на подгруппы с индивидуальным контролем")

    if not items and not notes:
        notes.append("Расчет материалов не настроен")

    return {"items": items, "notes": notes}