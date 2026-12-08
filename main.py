from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Optional

from planner import DayPlanner, PRIORITIES, PlannerError, Task

MIN_WIDTH = 680
MIN_HEIGHT = 400
DEFAULT_FILE = Path(__file__).resolve().parent / "day_plan.json"


class PlannerApp(tk.Tk):

    def __init__(self) -> None:
        super().__init__()
        self.planner = DayPlanner()
        self.editing_index: Optional[int] = None
        self.current_file: Path = DEFAULT_FILE

        self.geometry("880x500")
        self.minsize(MIN_WIDTH, MIN_HEIGHT)

        self._create_menu()
        self._create_widgets()
        self._load_on_startup()
        self._update_title()
        self._refresh_table()

    def report_callback_exception(self, exc, val, tb) -> None:
        """Перехватывает любые ошибки интерфейса без закрытия программы."""
        messagebox.showerror(
            "Ошибка приложения",
            f"Произошла ошибка:\n{val}\n\nПрограмма продолжит работу.",
        )

    def _update_title(self) -> None:
        """Отображает имя активного файла плана в заголовке окна."""
        self.title(f"Планировщик дня — {self.current_file.name}")

    def _load_on_startup(self) -> None:
        """Подгружает задачи из файла по умолчанию, если он уже существует."""
        if not self.current_file.exists():
            return
        try:
            self.planner.load_from_file(str(self.current_file))
        except PlannerError as exc:
            messagebox.showwarning(
                "Ошибка загрузки",
                f"Не удалось загрузить сохранённый план:\n{exc}\n\n"
                "Будет открыт пустой план.",
            )

    def _auto_save(self) -> None:
        """Автоматически сохраняет текущий список задач в активный файл."""
        try:
            self.planner.save_to_file(str(self.current_file))
        except PlannerError as exc:
            messagebox.showerror("Ошибка автосохранения", str(exc))

    def _create_menu(self) -> None:
        """Создаёт верхнее меню приложения."""
        menubar = tk.Menu(self)

        # Меню «Файл»
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Новый план", command=self.clear_tasks)
        file_menu.add_command(label="Открыть...", command=self.open_file)
        file_menu.add_command(label="Сохранить", command=self.save_file)
        file_menu.add_command(
            label="Сохранить как...", command=self.save_file_as
        )
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=file_menu)

        # Меню «Вид» для настройки размеров окна
        view_menu = tk.Menu(menubar, tearoff=0)
        size_menu = tk.Menu(view_menu, tearoff=0)
        size_menu.add_command(
            label="Компактный (700×450)",
            command=lambda: self.set_window_size(700, 450),
        )
        size_menu.add_command(
            label="Стандартный (880×500)",
            command=lambda: self.set_window_size(880, 500),
        )
        size_menu.add_command(
            label="Большой (1100×650)",
            command=lambda: self.set_window_size(1100, 650),
        )
        size_menu.add_separator()
        size_menu.add_command(
            label="Задать вручную...", command=self.set_custom_size
        )
        view_menu.add_cascade(label="Размер окна", menu=size_menu)
        menubar.add_cascade(label="Вид", menu=view_menu)

        # Меню «Справка»
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="О программе", command=self.show_about)
        menubar.add_cascade(label="Справка", menu=help_menu)

        self.config(menu=menubar)

    def _create_widgets(self) -> None:
        """Размещает форму ввода, таблицу задач и кнопки управления."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # 1. Панель добавления и редактирования задачи
        self.form_frame = ttk.LabelFrame(self, text="Новая задача", padding=8)
        self.form_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        self.form_frame.columnconfigure(5, weight=1)

        self.start_var = tk.StringVar(value="09:00")
        self.end_var = tk.StringVar(value="10:00")
        self.title_var = tk.StringVar()
        self.priority_var = tk.StringVar(value=PRIORITIES[1])

        ttk.Label(self.form_frame, text="Начало:").grid(
            row=0, column=0, padx=(0, 4)
        )
        ttk.Entry(self.form_frame, textvariable=self.start_var, width=7).grid(
            row=0, column=1, padx=(0, 8)
        )

        ttk.Label(self.form_frame, text="Конец:").grid(
            row=0, column=2, padx=(0, 4)
        )
        ttk.Entry(self.form_frame, textvariable=self.end_var, width=7).grid(
            row=0, column=3, padx=(0, 8)
        )

        ttk.Label(self.form_frame, text="Задача:").grid(
            row=0, column=4, padx=(0, 4)
        )
        ttk.Entry(self.form_frame, textvariable=self.title_var).grid(
            row=0, column=5, sticky="ew", padx=(0, 8)
        )

        ttk.Label(self.form_frame, text="Приоритет:").grid(
            row=0, column=6, padx=(0, 4)
        )
        ttk.Combobox(
            self.form_frame,
            textvariable=self.priority_var,
            values=PRIORITIES,
            state="readonly",
            width=10,
        ).grid(row=0, column=7, padx=(0, 8))

        self.submit_btn = ttk.Button(
            self.form_frame, text="Добавить", command=self.submit_task
        )
        self.submit_btn.grid(row=0, column=8)

        self.cancel_btn = ttk.Button(
            self.form_frame, text="Отмена", command=self.cancel_edit
        )
        self.cancel_btn.grid(row=0, column=9, padx=(6, 0))
        self.cancel_btn.grid_remove()

        # 2. Таблица задач с прокруткой
        table_frame = ttk.Frame(self, padding=(10, 5))
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        columns = ("status", "time", "title", "priority")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", selectmode="browse"
        )
        self.tree.heading("status", text="Статус")
        self.tree.heading("time", text="Время")
        self.tree.heading("title", text="Задача")
        self.tree.heading("priority", text="Приоритет")

        self.tree.column("status", width=110, anchor="center", stretch=False)
        self.tree.column("time", width=115, anchor="center", stretch=False)
        self.tree.column("title", width=350, anchor="w", stretch=True)
        self.tree.column("priority", width=100, anchor="center", stretch=False)

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # 3. Нижняя панель кнопок и статистики
        bottom = ttk.Frame(self, padding=(10, 5, 10, 10))
        bottom.grid(row=2, column=0, sticky="ew")

        ttk.Button(
            bottom, text="Редактировать", command=self.start_edit
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            bottom, text="Выполнено / Вернуть", command=self.toggle_task
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            bottom, text="Удалить", command=self.delete_task
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            bottom, text="Очистить план", command=self.clear_tasks
        ).pack(side="left")

        self.stats_label = ttk.Label(bottom, text="")
        self.stats_label.pack(side="right")

    def _refresh_table(self) -> None:
        """Обновляет строки таблицы и счётчик задач."""
        self.tree.delete(*self.tree.get_children())
        for index, task in enumerate(self.planner.tasks):
            status = "Выполнено" if task.completed else "Запланировано"
            time_range = f"{task.start_time} - {task.end_time}"
            self.tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(status, time_range, task.title, task.priority),
            )

        total, done = self.planner.get_stats()
        self.stats_label.config(text=f"Всего задач: {total} | Выполнено: {done}")

    def _get_selected_index(self) -> Optional[int]:
        """Возвращает индекс выделенной строки или выводит предупреждение."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "Нет выбора", "Сначала выберите задачу в таблице."
            )
            return None
        return int(selected[0])

    # --- Действия с задачами ---

    def submit_task(self) -> None:
        """Добавляет новую задачу или сохраняет изменения редактируемой."""
        try:
            task = Task(
                title=self.title_var.get(),
                start_time=self.start_var.get(),
                end_time=self.end_var.get(),
                priority=self.priority_var.get(),
            )
            if self.editing_index is None:
                self.planner.add_task(task)
                self.title_var.set("")
            else:
                self.planner.update_task(self.editing_index, task)
                self.cancel_edit()
            self._auto_save()
            self._refresh_table()
        except PlannerError as exc:
            messagebox.showerror("Ошибка ввода", str(exc))

    def start_edit(self) -> None:
        """Переносит данные выбранной задачи в верхнюю форму для правки."""
        index = self._get_selected_index()
        if index is None:
            return
        try:
            task = self.planner.get_task(index)
        except PlannerError as exc:
            messagebox.showerror("Ошибка", str(exc))
            return

        self.editing_index = index
        self.start_var.set(task.start_time)
        self.end_var.set(task.end_time)
        self.title_var.set(task.title)
        self.priority_var.set(task.priority)

        self.form_frame.config(text="Редактирование задачи")
        self.submit_btn.config(text="Сохранить")
        self.cancel_btn.grid()

    def cancel_edit(self) -> None:
        """Возвращает форму из режима редактирования в режим добавления."""
        self.editing_index = None
        self.form_frame.config(text="Новая задача")
        self.submit_btn.config(text="Добавить")
        self.cancel_btn.grid_remove()

        self.start_var.set("09:00")
        self.end_var.set("10:00")
        self.title_var.set("")
        self.priority_var.set(PRIORITIES[1])

    def toggle_task(self) -> None:
        """Меняет статус выбранной задачи."""
        index = self._get_selected_index()
        if index is None:
            return
        try:
            self.planner.toggle_task(index)
            self._auto_save()
            self._refresh_table()
        except PlannerError as exc:
            messagebox.showerror("Ошибка", str(exc))

    def delete_task(self) -> None:
        """Удаляет выбранную задачу."""
        index = self._get_selected_index()
        if index is None:
            return
        try:
            self.planner.delete_task(index)
            if self.editing_index is not None:
                self.cancel_edit()
            self._auto_save()
            self._refresh_table()
        except PlannerError as exc:
            messagebox.showerror("Ошибка", str(exc))

    def clear_tasks(self) -> None:
        """Очищает список задач после подтверждения."""
        if messagebox.askyesno("Очистка", "Удалить все задачи из плана?"):
            self.planner.clear()
            self.cancel_edit()
            self._auto_save()
            self._refresh_table()

    # --- Работа с файлами ---

    def open_file(self) -> None:
        """Загружает план дня из выбранного JSON-файла."""
        path = filedialog.askopenfilename(
            filetypes=[("JSON файлы", "*.json"), ("Все файлы", "*.*")]
        )
        if not path:
            return
        try:
            self.planner.load_from_file(path)
            self.current_file = Path(path)
            self.cancel_edit()
            self._update_title()
            self._refresh_table()
        except PlannerError as exc:
            messagebox.showerror("Ошибка открытия", str(exc))

    def save_file(self) -> None:
        """Принудительно сохраняет план дня в активный JSON-файл."""
        try:
            self.planner.save_to_file(str(self.current_file))
            messagebox.showinfo(
                "Сохранено", f"План сохранён в {self.current_file.name}."
            )
        except PlannerError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))

    def save_file_as(self) -> None:
        """Сохраняет план дня в новый JSON-файл и делает его активным."""
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile=self.current_file.name,
            filetypes=[("JSON файлы", "*.json")],
        )
        if not path:
            return
        try:
            self.planner.save_to_file(path)
            self.current_file = Path(path)
            self._update_title()
            messagebox.showinfo("Сохранено", "План дня успешно сохранён.")
        except PlannerError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc))

    # --- Настройка размеров окна и справка ---

    def set_window_size(self, width: int, height: int) -> None:
        """Устанавливает указанные ширину и высоту окна."""
        self.geometry(f"{width}x{height}")

    def set_custom_size(self) -> None:
        """Запрашивает размер окна вручную с проверкой границ."""
        max_w = self.winfo_screenwidth()
        max_h = self.winfo_screenheight()
        raw = simpledialog.askstring(
            "Размер окна",
            f"Введите размер ШИРИНАxВЫСОТА (например, 900x550).\n"
            f"Пределы: {MIN_WIDTH}-{max_w} и {MIN_HEIGHT}-{max_h}:",
            parent=self,
        )
        if not raw:
            return
        try:
            text = raw.lower().replace("х", "x").strip()
            width, height = map(int, text.split("x"))
            if not (MIN_WIDTH <= width <= max_w and MIN_HEIGHT <= height <= max_h):
                raise ValueError
            self.set_window_size(width, height)
        except ValueError:
            messagebox.showerror(
                "Некорректный размер",
                f"Введите два целых числа через 'x' в пределах "
                f"{MIN_WIDTH}-{max_w} и {MIN_HEIGHT}-{max_h}.",
            )

    def show_about(self) -> None:
        """Показывает информацию о программе."""
        messagebox.showinfo(
            "О программе",
            "Планировщик дня\n"
            "Лабораторная работа № 3 «Приложения с графическим интерфейсом»",
        )


def main() -> None:
    """Точка входа в приложение."""
    try:
        app = PlannerApp()
        app.mainloop()
    except Exception as exc:  # noqa: BLE001
        messagebox.showerror(
            "Критическая ошибка", f"Не удалось запустить программу:\n{exc}"
        )


if __name__ == "__main__":
    main()