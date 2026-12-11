"""Проверки реальных сценариев API и ограничений расписания."""

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from .domain import LessonItem, SlotItem, solve
from .models import Lesson, Room, ScheduleEntry, StudyGroup, Subject, Teacher, TimeSlot


def test_search_can_backtrack_when_first_slot_blocks_later_lesson():
    first = LessonItem(1, 1, 1, "Математика")
    second = LessonItem(2, 1, 2, "Физика")
    slots = [SlotItem(1, "Пн", 1, 101), SlotItem(2, "Пн", 2, 101)]
    assert len(solve([first, second], slots)) == 2


def test_search_rejects_impossible_conflict():
    lessons = [LessonItem(1, 1, 1, "М"), LessonItem(2, 1, 2, "Ф")]
    with pytest.raises(ValueError, match="Невозможно"):
        solve(lessons, [SlotItem(1, "Пн", 1, 101), SlotItem(2, "Пн", 1, 102)])


@pytest.fixture
def records(db):
    group = StudyGroup.objects.create(name="А-101")
    teacher = Teacher.objects.create(name="Иванов")
    subject = Subject.objects.create(name="Математика")
    room = Room.objects.create(name="101", capacity=30)
    slot = TimeSlot.objects.create(day="Пн", period=1, room=room)
    lesson = Lesson.objects.create(group=group, teacher=teacher, subject=subject, quantity=1)
    return lesson, slot


@pytest.fixture
def editor(db):
    user = get_user_model().objects.create_user("editor", password="test-password", is_staff=True)
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.fixture
def viewer(db):
    user = get_user_model().objects.create_user("viewer", password="test-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


@pytest.mark.django_db
def test_editor_generates_persistent_schedule(editor, records):
    response = editor.post("/api/generate/")
    assert response.status_code == 200
    assert response.data["created"] == 1
    assert ScheduleEntry.objects.count() == 1
    assert len(editor.get("/api/schedule/").data) == 1


@pytest.mark.django_db
def test_viewer_can_read_but_cannot_modify(viewer, records):
    assert viewer.get("/api/lessons/").status_code == 200
    assert viewer.post("/api/generate/").status_code == 403
    assert viewer.post("/api/teachers/", {"name": "Петров"}).status_code == 403


@pytest.mark.django_db
def test_manual_edit_rejects_group_conflict(editor, records):
    lesson, slot = records
    assert editor.post("/api/schedule/", {"lesson": lesson.id, "slot": slot.id}).status_code == 201
    other_teacher = Teacher.objects.create(name="Петров")
    other_subject = Subject.objects.create(name="Физика")
    other_lesson = Lesson.objects.create(group=lesson.group, teacher=other_teacher, subject=other_subject)
    other_room = Room.objects.create(name="102")
    simultaneous_slot = TimeSlot.objects.create(day="Пн", period=1, room=other_room)
    response = editor.post("/api/schedule/", {"lesson": other_lesson.id, "slot": simultaneous_slot.id})
    assert response.status_code == 400
    assert ScheduleEntry.objects.count() == 1


@pytest.mark.django_db
def test_pdf_export_has_pdf_signature(viewer, records):
    response = viewer.get("/api/export/pdf/")
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


@pytest.mark.django_db
def test_slot_period_validation(editor, records):
    room = records[1].room
    response = editor.post("/api/slots/", {"day": "Пн", "period": 9, "room": room.id})
    assert response.status_code == 400
