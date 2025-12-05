import json
from pathlib import Path

# Папка проекта (D:\kasandra project)
BASE_DIR = Path(__file__).resolve().parent

# Папка с json-ами: data/tests_data
TESTS_DIR = BASE_DIR / "data" / "tests_data"


def load_sections():
    """
    Загружает все секции теста из файлов section1.json ... section4.json.
    Возвращает список Python-объектов (каждый — содержимое одного JSON).
    """
    sections = []

    for i in range(1, 5):
        path = TESTS_DIR / f"section{i}.json"
        if not path.exists():
            raise FileNotFoundError(f"Не найден файл {path}")
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        sections.append(data)

    return sections


if __name__ == "__main__":
    # Простая проверка: попробуем загрузить и вывести краткую инфу
    secs = load_sections()
    for idx, section in enumerate(secs, start=1):
        length = len(section) if hasattr(section, "__len__") else "N/A"
        print(f"Секция {idx}: тип={type(section)}, элементов={length}")
