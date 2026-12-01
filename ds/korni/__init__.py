# Инструменты и функции обработки данных платформы «Корни ремесла»
from .config import load_config, CONFIG
from .verify import verify_answer
from .recommend import recommend_program
from .materials import calculate_materials

__all__ = [
    "load_config",
    "CONFIG",
    "verify_answer",
    "recommend_program",
    "calculate_materials",
]