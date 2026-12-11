"""Создать демонстрационные справочники и пользователя-редактора."""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from timetable.models import Lesson, Room, StudyGroup, Subject, Teacher, TimeSlot


class Command(BaseCommand):
    help = "Создать демонстрационные данные без удаления существующих"

    def handle(self, *args, **options):
        password = os.environ.get("SCHEDULER_EDITOR_PASSWORD")
        if not password:
            raise CommandError("Укажите SCHEDULER_EDITOR_PASSWORD")
        user, _ = get_user_model().objects.get_or_create(username="maxim")
        user.is_staff = True
        user.set_password(password)
        user.save()
        groups = [StudyGroup.objects.get_or_create(name=value)[0] for value in ("А-101", "Б-202")]
        teachers = [Teacher.objects.get_or_create(name=value)[0] for value in ("Иванов", "Петров", "Сидоров")]
        subjects = [Subject.objects.get_or_create(name=value)[0] for value in ("Математика", "Физика", "Информатика")]
        rooms = [Room.objects.get_or_create(name=value, defaults={"capacity": 30})[0] for value in ("101", "102", "103")]
        for day in ("Пн", "Вт", "Ср", "Чт", "Пт"):
            for period in range(1, 5):
                for room in rooms:
                    TimeSlot.objects.get_or_create(day=day, period=period, room=room)
        for group, teacher, subject, quantity in [
            (groups[0], teachers[0], subjects[0], 2),
            (groups[0], teachers[1], subjects[1], 2),
            (groups[1], teachers[2], subjects[2], 2),
        ]:
            Lesson.objects.get_or_create(group=group, teacher=teacher, subject=subject, defaults={"quantity": quantity})
        self.stdout.write(self.style.SUCCESS("Демонстрационные данные созданы"))
