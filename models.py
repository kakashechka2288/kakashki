# -*- coding: utf-8 -*-
"""Модели предметной области информационной системы поликлиники."""

from typing import Dict, List, Optional

SPECIALTIES = [
    "Терапевт",
    "Хирург",
    "Невролог",
    "Офтальмолог",
    "Кардиолог",
    "Отоларинголог",
    "Эндокринолог",
]

APPOINTMENT_STATUSES = [
    "Запланирован",
    "Подтвержден",
    "Завершен",
    "Отменен",
]


class User(object):
    """Базовый класс пользователя системы."""

    def __init__(self, user_id, full_name):
        # type: (int, str) -> None
        self.id = int(user_id)
        self.full_name = str(full_name)

    def log_in(self):
        # type: () -> bool
        """Выполняет вход пользователя в систему."""
        return bool(self.id > 0 and self.full_name.strip())


class Patient(User):
    """Класс пациента (подтип User)."""

    def __init__(self, user_id, full_name, appointments=None):
        # type: (int, str, Optional[List[Appointment]]) -> None
        super(Patient, self).__init__(user_id, full_name)
        self.appointments = list(appointments) if appointments is not None else []

    def search_doctor(self, schedules, specialty=""):
        # type: (List[DoctorSchedule], str) -> List[DoctorSchedule]
        """Выполняет поиск слотов расписания по специализации врача."""
        if not specialty or specialty == "Все специализации":
            return list(schedules)
        return [s for s in schedules if s.doctor.specialty == specialty]


class Registrar(User):
    """Класс регистратора поликлиники (подтип User)."""

    def __init__(self, user_id, full_name, desk_number=1, processed_records=None):
        # type: (int, str, int, Optional[List[int]]) -> None
        super(Registrar, self).__init__(user_id, full_name)
        self.desk_number = int(desk_number)
        self.processed_records = list(processed_records) if processed_records is not None else []

    def log_in(self):
        # type: () -> bool
        """Авторизация регистратора на рабочем месте."""
        return super(Registrar, self).log_in() and self.desk_number > 0


class Doctor(object):
    """Класс врача поликлиники."""

    def __init__(self, doctor_id, full_name, specialty):
        # type: (int, str, str) -> None
        self.id = int(doctor_id)
        self.full_name = str(full_name)
        self.specialty = str(specialty)

    def get_info(self):
        # type: () -> str
        """Возвращает справочную информацию о враче."""
        return "{} ({})".format(self.full_name, self.specialty)

    def to_dict(self):
        # type: () -> Dict[str, object]
        return {
            "id": self.id,
            "full_name": self.full_name,
            "specialty": self.specialty,
        }

    @classmethod
    def from_dict(cls, data):
        # type: (Dict[str, object]) -> Doctor
        return cls(
            doctor_id=int(data["id"]),
            full_name=str(data["full_name"]),
            specialty=str(data["specialty"]),
        )


class DoctorSchedule(object):
    """Класс слота расписания приёма врача (композиция с Doctor)."""

    def __init__(self, schedule_id, date_time, room, doctor, status="Свободен"):
        # type: (int, str, int, Doctor, str) -> None
        self.id = int(schedule_id)
        self.date_time = str(date_time)
        self.room = int(room)
        self.doctor = doctor
        self.status = str(status)

    def update_status(self, new_status):
        # type: (str) -> None
        """Обновляет статус слота расписания."""
        if not str(new_status).strip():
            raise ValueError("Статус не может быть пустым")
        self.status = str(new_status).strip()

    def to_dict(self):
        # type: () -> Dict[str, object]
        return {
            "id": self.id,
            "date_time": self.date_time,
            "room": self.room,
            "doctor": self.doctor.to_dict(),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data):
        # type: (Dict[str, object]) -> DoctorSchedule
        return cls(
            schedule_id=int(data["id"]),
            date_time=str(data["date_time"]),
            room=int(data["room"]),
            doctor=Doctor.from_dict(data["doctor"]),
            status=str(data.get("status", "Свободен")),
        )


class PaymentGateway(object):
    """Платёжный шлюз для обработки оплаты платных медицинских услуг."""

    def __init__(self, url="https://pay.polyclinic.local/api/v1"):
        # type: (str) -> None
        self.url = str(url)

    def deduct_funds(self, amount):
        # type: (float) -> bool
        """Списывает средства за медицинскую услугу."""
        return float(amount) >= 0.0


class NotificationService(object):
    """Сервис оповещения пациентов."""

    def __init__(self):
        # type: () -> None
        self.sent_messages = []  # type: List[str]

    def send_email(self, recipient, message):
        # type: (str, str) -> None
        """Отправляет уведомление по электронной почте."""
        self.sent_messages.append("EMAIL -> {}: {}".format(recipient, message))

    def send_sms(self, recipient, message):
        # type: (str, str) -> None
        """Отправляет СМС-сообщение пациенту."""
        self.sent_messages.append("SMS -> {}: {}".format(recipient, message))


class Appointment(object):
    """Центральный класс записи на приём (талона)."""

    def __init__(self, appointment_id, patient_name, status, price, schedule):
        # type: (int, str, str, float, DoctorSchedule) -> None
        self.id = int(appointment_id)
        self.patient_name = str(patient_name)
        self.status = str(status)
        self.price = float(price)
        self.schedule = schedule

    def confirm(self, gateway=None, notifier=None):
        # type: (Optional[PaymentGateway], Optional[NotificationService]) -> bool
        """Подтверждает запись и проводит оплату."""
        if self.price < 0:
            raise ValueError("Стоимость услуги не может быть отрицательной")
        gw = gateway if gateway is not None else PaymentGateway()
        if not gw.deduct_funds(self.price):
            return False
        self.status = "Подтвержден"
        self.schedule.update_status("Занят")
        if notifier is not None:
            msg = "Талон #{}: врач {}, каб. {}, время {}.".format(
                self.id,
                self.schedule.doctor.get_info(),
                self.schedule.room,
                self.schedule.date_time,
            )
            notifier.send_sms(self.patient_name, msg)
        return True

    def cancel(self, notifier=None):
        # type: (Optional[NotificationService]) -> None
        """Отменяет запись на приём и освобождает слот расписания."""
        self.status = "Отменен"
        self.schedule.update_status("Свободен")
        if notifier is not None:
            notifier.send_sms(
                self.patient_name,
                "Запись по талону #{} отменена.".format(self.id),
            )

    def to_dict(self):
        # type: () -> Dict[str, object]
        return {
            "id": self.id,
            "patient_name": self.patient_name,
            "status": self.status,
            "price": self.price,
            "schedule": self.schedule.to_dict(),
        }

    @classmethod
    def from_dict(cls, data):
        # type: (Dict[str, object]) -> Appointment
        return cls(
            appointment_id=int(data["id"]),
            patient_name=str(data["patient_name"]),
            status=str(data["status"]),
            price=float(data["price"]),
            schedule=DoctorSchedule.from_dict(data["schedule"]),
        )
