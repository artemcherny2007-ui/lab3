"""Логика планировщика дня: модель задачи и управление списком дел."""

from dataclasses import asdict, dataclass
from datetime import datetime
import json

PRIORITIES = ("Низкий", "Средний", "Высокий")


class PlannerError(Exception):
    """Исключение для ошибок валидации и работы с файлами."""


def validate_time(time_str: str) -> str:
    """Проверяет формат ЧЧ:ММ и возвращает время вида '09:30'."""
    try:
        parsed = datetime.strptime(time_str.strip(), "%H:%M")
        return parsed.strftime("%H:%M")
    except ValueError as exc:
        raise PlannerError(
            "Неверный формат времени. Введите ЧЧ:ММ (например, 09:00)."
        ) from exc


@dataclass
class Task:
    """Модель одной задачи в плане на день."""

    title: str
    start_time: str
    end_time: str
    priority: str = "Средний"
    completed: bool = False

    def __post_init__(self) -> None:
        """Проверяет корректность данных сразу при создании задачи."""
        self.title = str(self.title).strip()
        if not self.title:
            raise PlannerError("Название задачи не может быть пустым.")

        self.start_time = validate_time(str(self.start_time))
        self.end_time = validate_time(str(self.end_time))

        if self.end_time <= self.start_time:
            raise PlannerError("Время окончания должно быть позже начала.")

        if self.priority not in PRIORITIES:
            raise PlannerError(f"Неизвестный приоритет: {self.priority}.")

        self.completed = bool(self.completed)


class DayPlanner:
    """Хранит список задач дня и отвечает за операции с ними."""

    def __init__(self) -> None:
        self.tasks: list[Task] = []

    def get_task(self, index: int) -> Task:
        """Возвращает задачу по индексу в списке."""
        if not 0 <= index < len(self.tasks):
            raise PlannerError("Выбранная задача не найдена.")
        return self.tasks[index]

    def add_task(self, task: Task) -> None:
        """Добавляет задачу и сортирует план по времени начала."""
        self.tasks.append(task)
        self.tasks.sort(key=lambda item: (item.start_time, item.end_time))

    def update_task(self, index: int, updated_task: Task) -> None:
        """Обновляет задачу по индексу, сохраняя статус выполнения."""
        old_task = self.get_task(index)
        updated_task.completed = old_task.completed
        self.tasks[index] = updated_task
        self.tasks.sort(key=lambda item: (item.start_time, item.end_time))

    def toggle_task(self, index: int) -> None:
        """Переключает статус выполнения задачи по её номеру в списке."""
        task = self.get_task(index)
        task.completed = not task.completed

    def delete_task(self, index: int) -> None:
        """Удаляет задачу по её номеру в списке."""
        self.get_task(index)
        self.tasks.pop(index)

    def clear(self) -> None:
        """Очищает весь список задач."""
        self.tasks.clear()

    def get_stats(self) -> tuple[int, int]:
        """Возвращает пару (всего задач, выполнено задач)."""
        total = len(self.tasks)
        done = sum(1 for task in self.tasks if task.completed)
        return total, done

    def save_to_file(self, file_path: str) -> None:
        """Сохраняет список задач в JSON-файл."""
        try:
            data = [asdict(task) for task in self.tasks]
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=4)
        except OSError as exc:
            raise PlannerError(f"Не удалось сохранить файл: {exc}") from exc

    def load_from_file(self, file_path: str) -> None:
        """Загружает список задач из JSON-файла."""
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                raw_data = json.load(file)
            if not isinstance(raw_data, list):
                raise PlannerError("Некорректная структура файла.")
            loaded = [Task(**item) for item in raw_data]
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            raise PlannerError(f"Ошибка чтения файла: {exc}") from exc

        loaded.sort(key=lambda item: (item.start_time, item.end_time))
        self.tasks = loaded