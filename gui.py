# -*- coding: utf-8 -*-
"""Графический интерфейс пользователя (GUI) для ИС поликлиники на базе tkinter."""

import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from models import APPOINTMENT_STATUSES, SPECIALTIES
from repository import PolyclinicRepository


class PolyclinicApp(tk.Tk):
    """Главное окно-навигатор информационной системы поликлиники."""

    def __init__(self, repo):
        # type: (PolyclinicRepository) -> None
        super(PolyclinicApp, self).__init__()
        self.repo = repo
        self.title("Информационная система «Поликлиника»")
        self.geometry("920x620")
        self.configure(bg="#f4f6f9")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 11), padding=8)
        style.configure("Header.TLabel", font=("Segoe UI", 16, "bold"), background="#f4f6f9", foreground="#1e293b")
        style.configure("Field.TLabel", font=("Segoe UI", 11), background="#f4f6f9", foreground="#0f172a")
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        self.container = tk.Frame(self, bg="#f4f6f9")
        self.container.pack(fill="both", expand=True, padx=20, pady=20)
        self.show_main_menu()

    def clear_container(self):
        # type: () -> None
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_main_menu(self):
        # type: () -> None
        """Отображает главное меню системы."""
        self.clear_container()
        ttk.Label(self.container, text="Выберите действие", style="Header.TLabel").pack(anchor="w", pady=(0, 15))

        menu_items = [
            ("Запись на приём", self.show_booking_view),
            ("Просмотр расписания врачей", self.show_schedule_view),
            ("Найти врача / запись", self.show_search_view),
            ("Изменить статус приёма", self.show_update_status_view),
            ("Отмена записи", self.show_cancel_view),
            ("Сформировать отчёт", self.show_report_view),
        ]
        for label, command in menu_items:
            btn = ttk.Button(self.container, text=label, command=command)
            btn.pack(fill="x", pady=6)

    def show_booking_view(self):
        # type: () -> None
        """Окно оформления новой записи на приём (с выпадающим списком специализаций)."""
        self.clear_container()
        ttk.Label(self.container, text="Запись на приём", style="Header.TLabel").pack(anchor="w", pady=(0, 15))

        form = tk.Frame(self.container, bg="#f4f6f9")
        form.pack(fill="x", pady=5)

        ttk.Label(form, text="ФИО пациента:", style="Field.TLabel").grid(row=0, column=0, sticky="w", pady=6)
        patient_var = tk.StringVar()
        ttk.Entry(form, textvariable=patient_var, width=40, font=("Segoe UI", 11)).grid(row=0, column=1, sticky="w", padx=10)

        ttk.Label(form, text="Специализация врача:", style="Field.TLabel").grid(row=1, column=0, sticky="w", pady=6)
        spec_var = tk.StringVar(value=SPECIALTIES[0])
        spec_combo = ttk.Combobox(
            form,
            textvariable=spec_var,
            values=SPECIALTIES,
            state="readonly",
            width=38,
            font=("Segoe UI", 11),
        )
        spec_combo.grid(row=1, column=1, sticky="w", padx=10)

        ttk.Label(form, text="Дата и время (ГГГГ-ММ-ДД ЧЧ:ММ):", style="Field.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        dt_var = tk.StringVar(value="2026-05-15 10:00")
        ttk.Entry(form, textvariable=dt_var, width=40, font=("Segoe UI", 11)).grid(row=2, column=1, sticky="w", padx=10)

        ttk.Label(form, text="Номер кабинета:", style="Field.TLabel").grid(row=3, column=0, sticky="w", pady=6)
        room_var = tk.StringVar(value="204")
        ttk.Entry(form, textvariable=room_var, width=40, font=("Segoe UI", 11)).grid(row=3, column=1, sticky="w", padx=10)

        ttk.Label(form, text="Стоимость услуги (руб.):", style="Field.TLabel").grid(row=4, column=0, sticky="w", pady=6)
        price_var = tk.StringVar(value="1500")
        ttk.Entry(form, textvariable=price_var, width=40, font=("Segoe UI", 11)).grid(row=4, column=1, sticky="w", padx=10)

        def on_submit():
            try:
                room = int(room_var.get())
                price = float(price_var.get())
                appt = self.repo.create_appointment(
                    patient_name=patient_var.get(),
                    specialty=spec_var.get(),
                    date_time=dt_var.get(),
                    room=room,
                    price=price,
                )
                msg = (
                    "Запись оформлена!\n"
                    "Номер талона: {}\n"
                    "Врач: {}\n"
                    "Кабинет: {}"
                ).format(appt.id, appt.schedule.doctor.get_info(), appt.schedule.room)
                messagebox.showinfo("Успешно", msg)
                self.show_main_menu()
            except ValueError as exc:
                messagebox.showerror("Ошибка ввода", str(exc))

        ttk.Button(self.container, text="Записаться", command=on_submit).pack(fill="x", pady=(18, 6))
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    def _build_appointments_table(self, parent):
        columns = ("id", "patient", "doctor", "specialty", "room", "price", "datetime", "status")
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=12)
        headings = {
            "id": ("ID", 55),
            "patient": ("Пациент", 145),
            "doctor": ("Врач", 130),
            "specialty": ("Специализация", 120),
            "room": ("Каб.", 55),
            "price": ("Цена", 75),
            "datetime": ("Дата и время", 135),
            "status": ("Статус", 105),
        }
        for col, (title, width) in headings.items():
            tree.heading(col, text=title)
            tree.column(col, width=width, anchor="center" if col in ("id", "room", "price") else "w")
        tree.pack(fill="both", expand=True, pady=10)
        return tree

    def _populate_tree(self, tree, items):
        for row in tree.get_children():
            tree.delete(row)
        for a in items:
            tree.insert(
                "",
                "end",
                values=(
                    a.id,
                    a.patient_name,
                    a.schedule.doctor.full_name,
                    a.schedule.doctor.specialty,
                    a.schedule.room,
                    "{:.1f}".format(a.price),
                    a.schedule.date_time,
                    a.status,
                ),
            )

    def show_schedule_view(self):
        """Окно просмотра актуального расписания приёмов."""
        self.clear_container()
        ttk.Label(self.container, text="Расписание приёма врачей", style="Header.TLabel").pack(anchor="w", pady=(0, 8))
        tree = self._build_appointments_table(self.container)
        self._populate_tree(tree, self.repo.get_all_appointments())
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    def show_search_view(self):
        """Окно поиска врача / записи по выпадающему списку специализаций и дате."""
        self.clear_container()
        filter_bar = tk.Frame(self.container, bg="#f4f6f9")
        filter_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_bar, text="Специализация:", style="Field.TLabel").pack(side="left")
        spec_options = ["Все специализации"] + SPECIALTIES
        spec_var = tk.StringVar(value=spec_options[0])
        spec_combo = ttk.Combobox(
            filter_bar,
            textvariable=spec_var,
            values=spec_options,
            state="readonly",
            width=22,
            font=("Segoe UI", 10),
        )
        spec_combo.pack(side="left", padx=8)

        ttk.Label(filter_bar, text="Дата:", style="Field.TLabel").pack(side="left", padx=(8, 0))
        date_var = tk.StringVar()
        ttk.Entry(filter_bar, textvariable=date_var, width=18, font=("Segoe UI", 10)).pack(side="left", padx=8)

        tree = self._build_appointments_table(self.container)

        def on_search():
            found = self.repo.search_appointments(specialty=spec_var.get(), date_query=date_var.get())
            self._populate_tree(tree, found)

        ttk.Button(filter_bar, text="Искать", command=on_search).pack(side="left", padx=6)
        on_search()
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    def show_update_status_view(self):
        """Окно изменения статуса приёма по ID талона из выпадающего списка."""
        self.clear_container()
        ttk.Label(self.container, text="Изменить статус приёма", style="Header.TLabel").pack(anchor="w", pady=(0, 12))

        appointments = self.repo.get_all_appointments()
        if not appointments:
            ttk.Label(self.container, text="Список записей пуст.", style="Field.TLabel").pack(anchor="w", pady=10)
            ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x")
            return

        form = tk.Frame(self.container, bg="#f4f6f9")
        form.pack(fill="x", pady=6)

        ids = [str(a.id) for a in appointments]
        ttk.Label(form, text="ID талона:", style="Field.TLabel").grid(row=0, column=0, sticky="w", pady=6)
        id_var = tk.StringVar(value=ids[0])
        id_combo = ttk.Combobox(form, textvariable=id_var, values=ids, state="readonly", width=25, font=("Segoe UI", 11))
        id_combo.grid(row=0, column=1, sticky="w", padx=10)

        info_var = tk.StringVar()
        ttk.Label(form, textvariable=info_var, style="Field.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=6)

        ttk.Label(form, text="Новый статус:", style="Field.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        status_var = tk.StringVar(value=APPOINTMENT_STATUSES[1])
        status_combo = ttk.Combobox(
            form,
            textvariable=status_var,
            values=APPOINTMENT_STATUSES,
            state="readonly",
            width=25,
            font=("Segoe UI", 11),
        )
        status_combo.grid(row=2, column=1, sticky="w", padx=10)

        def refresh_info(_event=None):
            appt = self.repo.get_appointment_by_id(int(id_var.get()))
            info_var.set(
                "Пациент: {} | Врач: {} | Время: {} | Текущий статус: {}".format(
                    appt.patient_name,
                    appt.schedule.doctor.get_info(),
                    appt.schedule.date_time,
                    appt.status,
                )
            )
            status_var.set(appt.status)

        id_combo.bind("<<ComboboxSelected>>", refresh_info)
        refresh_info()

        def on_update():
            appt = self.repo.update_appointment_status(int(id_var.get()), status_var.get())
            messagebox.showinfo("Обновлено", "Статус талона #{} изменён на «{}».".format(appt.id, appt.status))
            refresh_info()

        ttk.Button(self.container, text="Обновить", command=on_update).pack(fill="x", pady=(16, 6))
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    def show_cancel_view(self):
        """Окно отмены записи по ID талона из выпадающего списка."""
        self.clear_container()
        ttk.Label(self.container, text="Отмена записи на приём", style="Header.TLabel").pack(anchor="w", pady=(0, 12))

        active = [a for a in self.repo.get_all_appointments() if a.status != "Отменен"]
        if not active:
            ttk.Label(self.container, text="Активных записей для отмены нет.", style="Field.TLabel").pack(anchor="w", pady=10)
            ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x")
            return

        form = tk.Frame(self.container, bg="#f4f6f9")
        form.pack(fill="x", pady=6)

        ids = [str(a.id) for a in active]
        ttk.Label(form, text="Выберите ID талона:", style="Field.TLabel").grid(row=0, column=0, sticky="w", pady=6)
        id_var = tk.StringVar(value=ids[0])
        id_combo = ttk.Combobox(form, textvariable=id_var, values=ids, state="readonly", width=25, font=("Segoe UI", 11))
        id_combo.grid(row=0, column=1, sticky="w", padx=10)

        details_var = tk.StringVar()
        ttk.Label(form, textvariable=details_var, style="Field.TLabel").grid(row=1, column=0, columnspan=2, sticky="w", pady=6)

        def refresh_details(_event=None):
            appt = self.repo.get_appointment_by_id(int(id_var.get()))
            details_var.set(
                "Пациент: {} | Специализация: {} | Каб. {} | Стоимость: {:.1f} руб.".format(
                    appt.patient_name,
                    appt.schedule.doctor.specialty,
                    appt.schedule.room,
                    appt.price,
                )
            )

        id_combo.bind("<<ComboboxSelected>>", refresh_details)
        refresh_details()

        def on_cancel():
            appt_id = int(id_var.get())
            if messagebox.askyesno("Подтверждение", "Отменить запись по талону #{}?".format(appt_id)):
                self.repo.cancel_appointment(appt_id)
                messagebox.showinfo("Отменено", "Запись по талону #{} успешно отменена.".format(appt_id))
                self.show_main_menu()

        ttk.Button(self.container, text="Отменить запись", command=on_cancel).pack(fill="x", pady=(16, 6))
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    def show_report_view(self):
        """Окно предпросмотра отчёта с круговой диаграммой и экспортом в Excel."""
        self.clear_container()
        ttk.Label(self.container, text="Предпросмотр отчёта по приёмам", style="Header.TLabel").pack(anchor="w", pady=(0, 8))

        rows, counts = self.repo.get_report_summary()
        cols = ("id", "doctor", "specialty", "count", "price", "revenue", "status")
        tree = ttk.Treeview(self.container, columns=cols, show="headings", height=6)
        headers = {
            "id": ("ID", 65),
            "doctor": ("Врач", 140),
            "specialty": ("Специализация", 130),
            "count": ("Талонов", 80),
            "price": ("Цена", 80),
            "revenue": ("Выручка", 100),
            "status": ("Статус", 110),
        }
        for c, (t, w) in headers.items():
            tree.heading(c, text=t)
            tree.column(c, width=w, anchor="center" if c in ("id", "count", "price", "revenue") else "w")
        tree.pack(fill="x", pady=4)

        for r in rows:
            tree.insert(
                "",
                "end",
                values=(r["report_id"], r["doctor"], r["specialty"], r["count"], r["price"], r["revenue"], r["status"]),
            )

        canvas = tk.Canvas(self.container, width=520, height=190, bg="#f4f6f9", highlightthickness=0)
        canvas.pack(pady=4)
        self._draw_pie_chart(canvas, counts)

        def on_export():
            path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx")],
                initialfile="report.xlsx",
            )
            if path:
                saved = self.repo.export_report_excel(path)
                messagebox.showinfo("Готово", "Отчёт успешно сохранён:\n{}".format(saved))

        ttk.Button(self.container, text="Сохранить отчёт", command=on_export).pack(fill="x", pady=4)
        ttk.Button(self.container, text="Назад", command=self.show_main_menu).pack(fill="x", pady=4)

    @staticmethod
    def _draw_pie_chart(canvas, counts):
        total = sum(counts.values())
        if total == 0:
            canvas.create_text(260, 95, text="Нет данных для диаграммы", font=("Segoe UI", 11))
            return

        palette = ["#60a5fa", "#34d399", "#fbbf24", "#f87171", "#a78bfa", "#38bdf8", "#fb923c"]
        start_angle = 0.0
        cx, cy, r = 140, 95, 75
        legend_y = 25

        for idx, (spec, val) in enumerate(counts.items()):
            extent = (val / float(total)) * 360.0
            color = palette[idx % len(palette)]
            if extent >= 359.9:
                canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline="white")
            else:
                canvas.create_arc(
                    cx - r, cy - r, cx + r, cy + r,
                    start=start_angle, extent=extent, fill=color, outline="white",
                )
            mid_rad = math.radians(start_angle + extent / 2.0)
            lx = cx + (r * 0.6) * math.cos(mid_rad)
            ly = cy - (r * 0.6) * math.sin(mid_rad)
            pct = (val / float(total)) * 100.0
            canvas.create_text(lx, ly, text="{:.1f}%".format(pct), font=("Segoe UI", 8, "bold"), fill="#0f172a")

            canvas.create_rectangle(255, legend_y - 6, 269, legend_y + 8, fill=color, outline="")
            canvas.create_text(276, legend_y + 1, text="{} ({})".format(spec, val), anchor="w", font=("Segoe UI", 9))
            legend_y += 22
            start_angle += extent
