# -*- coding: utf-8 -*-
"""Слой хранения данных в JSON, бизнес-логика и экспорт отчётов в Excel."""

import json
import os
from collections import defaultdict
from typing import Dict, List, Tuple

from openpyxl import Workbook
from openpyxl.chart import PieChart, Reference
from openpyxl.styles import Font

from models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    NotificationService,
    PaymentGateway,
)


class PolyclinicRepository(object):
    """Репозиторий для управления записями поликлиники и формирования отчётов."""

    def __init__(self, storage_path="data.json"):
        # type: (str) -> None
        self.storage_path = storage_path
        self.gateway = PaymentGateway()
        self.notifier = NotificationService()
        self.doctors = []  # type: List[Doctor]
        self.appointments = []  # type: List[Appointment]
        self._load_or_init()

    def _default_doctors(self):
        # type: () -> List[Doctor]
        return [
            Doctor(1, "Иванов И.И.", "Терапевт"),
            Doctor(2, "Петрова А.С.", "Хирург"),
            Doctor(3, "Смирнов К.В.", "Невролог"),
            Doctor(4, "Козлова М.Д.", "Офтальмолог"),
            Doctor(5, "Волков Д.А.", "Кардиолог"),
            Doctor(6, "Соколова Е.П.", "Отоларинголог"),
            Doctor(7, "Морозов А.Н.", "Эндокринолог"),
        ]

    def _default_appointments(self, doctors):
        # type: (List[Doctor]) -> List[Appointment]
        s1 = DoctorSchedule(101, "2026-05-14 09:30", 204, doctors[0], "Занят")
        s2 = DoctorSchedule(102, "2026-05-14 11:00", 312, doctors[1], "Занят")
        s3 = DoctorSchedule(103, "2026-05-14 13:15", 108, doctors[2], "Занят")
        s4 = DoctorSchedule(104, "2026-05-14 15:00", 215, doctors[3], "Занят")
        s5 = DoctorSchedule(105, "2026-05-14 16:40", 305, doctors[4], "Занят")
        return [
            Appointment(1001, "Алексеев П.С.", "Подтвержден", 1200.0, s1),
            Appointment(1002, "Белова О.Н.", "Подтвержден", 1800.0, s2),
            Appointment(1003, "Григорьев В.М.", "Подтвержден", 1650.0, s3),
            Appointment(1004, "Дмитриева К.А.", "Подтвержден", 1500.0, s4),
            Appointment(1005, "Егоров С.И.", "Подтвержден", 2100.0, s5),
        ]

    def _load_or_init(self):
        # type: () -> None
        if os.path.exists(self.storage_path):
            with open(self.storage_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.doctors = [Doctor.from_dict(d) for d in raw.get("doctors", [])]
            self.appointments = [Appointment.from_dict(a) for a in raw.get("appointments", [])]
            if not self.doctors:
                self.doctors = self._default_doctors()
        else:
            self.doctors = self._default_doctors()
            self.appointments = self._default_appointments(self.doctors)
            self.save()

    def save(self):
        # type: () -> None
        """Сохраняет текущее состояние базы в JSON-файл."""
        payload = {
            "doctors": [d.to_dict() for d in self.doctors],
            "appointments": [a.to_dict() for a in self.appointments],
        }
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def get_all_appointments(self):
        # type: () -> List[Appointment]
        """Возвращает список всех записей на приём."""
        return list(self.appointments)

    def get_appointment_by_id(self, appointment_id):
        # type: (int) -> Appointment
        """Находит запись по её уникальному ID."""
        for appt in self.appointments:
            if appt.id == appointment_id:
                return appt
        raise KeyError("Талон с ID {} не найден".format(appointment_id))

    def create_appointment(self, patient_name, specialty, date_time, room, price):
        # type: (str, str, str, int, float) -> Appointment
        """Создаёт и подтверждает новую запись на приём."""
        if not patient_name.strip():
            raise ValueError("Укажите ФИО пациента")
        if not specialty.strip():
            raise ValueError("Выберите специализацию врача")
        if not date_time.strip():
            raise ValueError("Укажите дату и время приёма")
        if room <= 0:
            raise ValueError("Номер кабинета должен быть положительным числом")
        if price < 0:
            raise ValueError("Стоимость услуги не может быть отрицательной")

        doctor = next((d for d in self.doctors if d.specialty == specialty), None)
        if doctor is None:
            new_doc_id = max([d.id for d in self.doctors] or [0]) + 1
            doctor = Doctor(new_doc_id, "Дежурный врач ({})".format(specialty), specialty)
            self.doctors.append(doctor)

        new_sched_id = max([a.schedule.id for a in self.appointments] or [100]) + 1
        new_appt_id = max([a.id for a in self.appointments] or [1000]) + 1

        schedule = DoctorSchedule(
            schedule_id=new_sched_id,
            date_time=date_time.strip(),
            room=room,
            doctor=doctor,
        )
        appt = Appointment(
            appointment_id=new_appt_id,
            patient_name=patient_name.strip(),
            status="Запланирован",
            price=float(price),
            schedule=schedule,
        )
        appt.confirm(gateway=self.gateway, notifier=self.notifier)
        self.appointments.append(appt)
        self.save()
        return appt

    def search_appointments(self, specialty="", date_query=""):
        # type: (str, str) -> List[Appointment]
        """Фильтрует записи по специализации врача (из списка) и дате приёма."""
        result = self.appointments
        if specialty and specialty != "Все специализации":
            result = [a for a in result if a.schedule.doctor.specialty == specialty]
        if date_query.strip():
            q = date_query.strip().lower()
            result = [a for a in result if q in a.schedule.date_time.lower()]
        return list(result)

    def update_appointment_status(self, appointment_id, new_status):
        # type: (int, str) -> Appointment
        """Обновляет статус выбранного по ID талона."""
        appt = self.get_appointment_by_id(appointment_id)
        if not new_status.strip():
            raise ValueError("Выберите новый статус")
        appt.status = new_status.strip()
        if appt.status == "Отменен":
            appt.schedule.update_status("Свободен")
        else:
            appt.schedule.update_status("Занят")
        self.save()
        return appt

    def cancel_appointment(self, appointment_id):
        # type: (int) -> Appointment
        """Отменяет запись на приём по ID талона."""
        appt = self.get_appointment_by_id(appointment_id)
        appt.cancel(notifier=self.notifier)
        self.save()
        return appt

    def get_report_summary(self):
        # type: () -> Tuple[List[Dict[str, object]], Dict[str, int]]
        """Формирует сводные данные для отчёта и круговой диаграммы."""
        active = [a for a in self.appointments if a.status != "Отменен"]
        grouped = {}  # type: Dict[str, Dict[str, object]]
        counts_by_spec = defaultdict(int)  # type: Dict[str, int]

        for idx, appt in enumerate(active, start=1):
            spec = appt.schedule.doctor.specialty
            counts_by_spec[spec] += 1
            if spec not in grouped:
                grouped[spec] = {
                    "report_id": 9000 + idx,
                    "doctor": appt.schedule.doctor.full_name,
                    "specialty": spec,
                    "count": 0,
                    "price": appt.price,
                    "revenue": 0.0,
                    "status": appt.status,
                }
            grouped[spec]["count"] = int(grouped[spec]["count"]) + 1
            grouped[spec]["revenue"] = float(grouped[spec]["revenue"]) + appt.price

        return list(grouped.values()), dict(counts_by_spec)

    def export_report_excel(self, output_path="report.xlsx"):
        # type: (str) -> str
        """Экспортирует данные о приёмах в Excel с круговой диаграммой."""
        rows, _ = self.get_report_summary()
        wb = Workbook()
        ws = wb.active
        ws.title = "Отчёт поликлиники"

        headers = ["ID", "Врач", "Специализация", "Талонов", "Цена", "Выручка", "Статус"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        total_tickets = 0
        total_revenue = 0.0
        for row in rows:
            ws.append([
                row["report_id"],
                row["doctor"],
                row["specialty"],
                row["count"],
                row["price"],
                row["revenue"],
                row["status"],
            ])
            total_tickets += int(row["count"])
            total_revenue += float(row["revenue"])

        ws.append([])
        total_row_idx = ws.max_row + 1
        ws.cell(row=total_row_idx, column=1, value="Итого").font = Font(bold=True)
        ws.cell(row=total_row_idx, column=4, value=total_tickets).font = Font(bold=True)
        ws.cell(row=total_row_idx, column=6, value=total_revenue).font = Font(bold=True)

        if rows:
            pie = PieChart()
            pie.title = "Распределение приёмов по специализациям"
            labels = Reference(ws, min_col=3, min_row=2, max_row=len(rows) + 1)
            data = Reference(ws, min_col=4, min_row=1, max_row=len(rows) + 1)
            pie.add_data(data, titles_from_data=True)
            pie.set_categories(labels)
            ws.add_chart(pie, "I2")

        wb.save(output_path)
        return os.path.abspath(output_path)
