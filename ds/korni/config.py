import json
import os

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config.json")

_DEFAULTS = {
    "verify_answer": {
        "safety_violation_keywords": ["безопасно", "можно", "свободно", "самостоятельно", "разрешено", "допускается"],
        "out_of_scope_markers": ["борщ", "свёкл", "капуст", "школа программирования", "программировани"],
        "confidence_base": 0.95,
        "confidence_ambiguity_penalty": 0.25,
        "confidence_min": 0.3,
        "confidence_review_threshold": 0.6,
    },
    "recommend_program": {
        "weights": {"age": 0.45, "duration": 0.30, "tools": 0.25},
        "duration_tolerance_minutes": 15,
        "large_group_threshold": 20,
    },
    "calculate_materials": {
        "large_group_threshold": 20,
    },
}


def load_config(path: str = None) -> dict:
    """Загружает конфигурацию из config.json, дополняя дефолтами при отсутствии файла."""
    cfg = json.loads(json.dumps(_DEFAULTS))
    path = path or _CONFIG_PATH
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            user_cfg = json.load(f)
        cfg = _deep_merge(cfg, user_cfg)
    return cfg


def _deep_merge(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


CONFIG = load_config()