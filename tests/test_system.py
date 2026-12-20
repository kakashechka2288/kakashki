# -*- coding: utf-8 -*-
"""Модульные автотесты (pytest) для информационной системы поликлиники."""

import os
import pytest
from openpyxl import load_workbook

from models import (
    Appointment,
    Doctor,
    DoctorSchedule,
    NotificationService,
    Patient,
    PaymentGateway,
    Registrar,
    User,
)
from repository import PolyclinicRepository


def test_user_and_subclasses():
    user = User(1, "Дутлов М.")
    assert user.log_in() is True

    empty_user = User(0, "")
    assert empty_user.log_in() is False

    registrar = Registrar(2, "Чекменев Е.", desk_number=3)
    assert registrar.log_in() is True

    bad_registrar = Registrar(3, "Иванов И.", desk_number=0)
    assert bad_registrar.log_in() is False


def test_patient_search_doctor():
    d1 = Doctor(1, "Иванов И.И.", "Терапевт")
    d2 = Doctor(2, "Петрова А.С.", "Хирург")
    schedules = [
        DoctorSchedule(10, "2026-05-14 09:00", 101, d1),
        DoctorSchedule(11, "2026-05-14 10:00", 102, d2),
    ]
    patient = Patient(5, "Сидоров А.А.")
    assert len(patient.search_doctor(schedules, "Все специализации")) == 2
    filtered = patient.search_doctor(schedules, "Хирург")
    assert len(filtered) == 1
    assert filtered[0].doctor.full_name == "Петрова А.С."


def test_doctor_and_schedule_methods():
    doc = Doctor(1, "Смирнов К.В.", "Невролог")
    assert doc.get_info() == "Смирнов К.В. (Невролог)"

    sched = DoctorSchedule(101, "2026-05-14 12:00", 108, doc)
    sched.update_status("Занят")
    assert sched.status == "Занят"

    with pytest.raises(ValueError):
        sched.update_status("   ")


def test_appointment_confirm_and_cancel():
    doc = Doctor(1, "Волков Д.А.", "Кардиолог")
    sched = DoctorSchedule(105, "2026-05-14 16:40", 305, doc)
    notifier = NotificationService()
    gw = PaymentGateway()

    appt = Appointment(1001, "Тестовый Пациент", "Запланирован", 2000.0, sched)
    assert appt.confirm(gateway=gw, notifier=notifier) is True
    assert appt.status == "Подтвержден"
    assert sched.status == "Занят"
    assert len(notifier.sent_messages) == 1

    appt.cancel(notifier=notifier)
    assert appt.status == "Отменен"
    assert sched.status == "Свободен"
    assert len(notifier.sent_messages) == 2


def test_appointment_negative_price():
    doc = Doctor(1, "Волков Д.А.", "Кардиолог")
    sched = DoctorSchedule(105, "2026-05-14 16:40", 305, doc)
    appt = Appointment(1001, "Пациент", "Запланирован", -500.0, sched)
    with pytest.raises(ValueError):
        appt.confirm()


def test_repository_crud_and_search(tmp_path):
    db_file = tmp_path / "test_data.json"
    repo = PolyclinicRepository(str(db_file))
    initial_count = len(repo.get_all_appointments())
    assert initial_count == 5

    created = repo.create_appointment(
        patient_name="Новиков И.П.",
        specialty="Терапевт",
        date_time="2026-05-15 10:30",
        room=204,
        price=1300.0,
    )
    assert created.id == 1006
    assert len(repo.get_all_appointments()) == initial_count + 1

    found = repo.search_appointments(specialty="Терапевт", date_query="2026-05-15")
    assert len(found) == 1
    assert found[0].patient_name == "Новиков И.П."

    updated = repo.update_appointment_status(created.id, "Завершен")
    assert updated.status == "Завершен"

    cancelled = repo.cancel_appointment(created.id)
    assert cancelled.status == "Отменен"

    repo_reloaded = PolyclinicRepository(str(db_file))
    assert repo_reloaded.get_appointment_by_id(created.id).status == "Отменен"


def test_repository_validation_errors(tmp_path):
    repo = PolyclinicRepository(str(tmp_path / "val_data.json"))
    with pytest.raises(ValueError):
        repo.create_appointment("", "Терапевт", "2026-05-15 10:00", 101, 1000)
    with pytest.raises(ValueError):
        repo.create_appointment("Иванов", "", "2026-05-15 10:00", 101, 1000)
    with pytest.raises(ValueError):
        repo.create_appointment("Иванов", "Терапевт", "", 101, 1000)
    with pytest.raises(ValueError):
        repo.create_appointment("Иванов", "Терапевт", "2026-05-15 10:00", 0, 1000)
    with pytest.raises(ValueError):
        repo.create_appointment("Иванов", "Терапевт", "2026-05-15 10:00", 101, -10)
    with pytest.raises(KeyError):
        repo.get_appointment_by_id(999999)


def test_excel_report_export(tmp_path):
    repo = PolyclinicRepository(str(tmp_path / "rep_data.json"))
    xlsx_path = tmp_path / "report.xlsx"
    saved_path = repo.export_report_excel(str(xlsx_path))
    assert os.path.exists(saved_path)

    wb = load_workbook(saved_path)
    ws = wb["Отчёт поликлиники"]
    assert ws["A1"].value == "ID"
    assert ws["C1"].value == "Специализация"
    assert len(ws._charts) == 1
