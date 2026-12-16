"""Генерация README.md по исходному коду пакета banksystem.

Запуск из папки lab3: python tools/generate_readme.py
"""
import ast
import re
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent.parent / "banksystem"
README_PATH = PACKAGE_DIR.parent / "README.md"
SERVICE_MODULES = {"__init__", "base", "constants", "enums", "exceptions"}

HEADER = """# Лабораторная работа №3. Банковская система

Крупный ООП-проект на Python: объектная модель банковской системы
(клиенты, сотрудники, счета, переводы, карты, кредиты, вклады, отделения,
безопасность и отчёты).

## Запуск

```bash
cd lab3
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -m banksystem_cli          # консольное меню
python -m unittest discover -v    # тесты
coverage run -m unittest discover && coverage report   # покрытие
ruff check .                      # линтер
```

## Структура

- `banksystem/` — предметная область (классы, исключения, константы);
- `banksystem_cli/` — консольный интерфейс, отделённый от предметной области;
- `tests/` — unit-тесты (`unittest`), покрытие более 90%;
- `tools/generate_readme.py` — генератор таблицы классов ниже.

"""


@dataclass
class ClassInfo:
    name: str
    module: str
    doc: str
    fields: list[str] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)
    annotations: list[str] = field(default_factory=list)


def parse_module(path: Path) -> list[ast.ClassDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node for node in tree.body if isinstance(node, ast.ClassDef)]


def collect_class(node: ast.ClassDef, module: str) -> ClassInfo:
    info = ClassInfo(name=node.name, module=module, doc=(ast.get_docstring(node) or "").split("\n")[0])
    for item in node.body:
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            info.fields.append(item.target.id)
            info.annotations.append(ast.unparse(item.annotation))
        elif isinstance(item, ast.FunctionDef) and not item.name.startswith("_"):
            info.methods.append(item.name)
            info.annotations.extend(ast.unparse(arg.annotation) for arg in item.args.args if arg.annotation)
    return info


def collect_all() -> tuple[list[ClassInfo], list[ClassInfo]]:
    domain, exceptions = [], []
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        if path.stem in SERVICE_MODULES:
            continue
        domain.extend(collect_class(node, path.stem) for node in parse_module(path))
    for node in parse_module(PACKAGE_DIR / "exceptions.py"):
        exceptions.append(collect_class(node, "exceptions"))
    return domain, exceptions


def find_associations(info: ClassInfo, names: set[str]) -> list[str]:
    text = " ".join(info.annotations)
    found = {name for name in names if name != info.name and re.search(rf"\b{name}\b", text)}
    return sorted(found)


def build_class_table(domain: list[ClassInfo]) -> tuple[str, int]:
    names = {info.name for info in domain}
    lines = ["| Класс | Модуль | Поля | Методы | Ассоциации (связанные классы) |", "|---|---|---|---|---|"]
    association_total = 0
    for info in sorted(domain, key=lambda item: item.name):
        related = find_associations(info, names)
        association_total += len(related)
        links = ", ".join(related) if related else "—"
        lines.append(f"| {info.name} | {info.module} | {len(info.fields)} | {len(info.methods)} | {links} |")
    return "\n".join(lines), association_total


def build_details(domain: list[ClassInfo]) -> str:
    blocks = []
    for info in sorted(domain, key=lambda item: item.name):
        fields = ", ".join(f"`{name}`" for name in info.fields)
        methods = ", ".join(f"`{name}()`" for name in info.methods) or "—"
        blocks.append(f"### {info.name}\n\n{info.doc}\n\n- Поля: {fields}\n- Методы: {methods}\n")
    return "\n".join(blocks)


def build_exceptions(exceptions: list[ClassInfo]) -> str:
    lines = [f"- `{info.name}` — {info.doc}" for info in exceptions]
    return "\n".join(lines)


def build_statistics(domain: list[ClassInfo], exceptions: list[ClassInfo], associations: int) -> str:
    rows = [
        ("Классы предметной области", len(domain)),
        ("Поля", sum(len(info.fields) for info in domain)),
        ("Поведения (методы)", sum(len(info.methods) for info in domain)),
        ("Ассоциации", associations),
        ("Собственные исключения", len(exceptions)),
    ]
    lines = ["| Показатель | Значение |", "|---|---|"]
    lines.extend(f"| {title} | {value} |" for title, value in rows)
    return "\n".join(lines)


def main() -> None:
    domain, exceptions = collect_all()
    table, associations = build_class_table(domain)
    parts = [
        HEADER,
        "## Итоговая статистика\n\n" + build_statistics(domain, exceptions, associations) + "\n",
        "## Классы, поля, методы и ассоциации\n\n"
        "Формат строки: `Класс | модуль | число полей | число методов | связанные классы`.\n\n" + table + "\n",
        "## Исключения\n\n" + build_exceptions(exceptions) + "\n",
        "## Подробное описание классов\n\n" + build_details(domain),
    ]
    README_PATH.write_text("\n".join(parts), encoding="utf-8")
    print(build_statistics(domain, exceptions, associations))


if __name__ == "__main__":
    main()
