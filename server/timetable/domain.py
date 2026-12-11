"""Проверка конфликтов и поиск расписания без зависимости от веб-слоя."""

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class LessonItem:
    id: int
    group_id: int
    teacher_id: int
    subject: str


@dataclass(frozen=True)
class SlotItem:
    id: int
    day: str
    period: int
    room_id: int


def conflicts(a: LessonItem, sa: SlotItem, b: LessonItem, sb: SlotItem) -> bool:
    if sa.id == sb.id:
        return True
    return (sa.day, sa.period) == (sb.day, sb.period) and (
        a.group_id == b.group_id or a.teacher_id == b.teacher_id or sa.room_id == sb.room_id
    )


def solve(lessons: Sequence[LessonItem], slots: Sequence[SlotItem]) -> list[tuple[LessonItem, SlotItem]]:
    """Найти полный допустимый вариант, перебирая назначения с ограничением размера."""
    if not lessons:
        raise ValueError("Добавьте хотя бы одно занятие")
    if not slots:
        raise ValueError("Добавьте хотя бы один слот")
    if len(lessons) > 80 or len(slots) > 200:
        raise ValueError("Слишком много данных для учебного генератора")
    if len(lessons) > len(slots):
        raise ValueError("Слотов меньше, чем занятий")
    chosen: list[tuple[LessonItem, SlotItem]] = []
    nodes = 0

    def search(index: int) -> bool:
        nonlocal nodes
        if index == len(lessons):
            return True
        lesson = lessons[index]
        for slot in slots:
            nodes += 1
            if nodes > 200_000:
                raise ValueError("Поиск превысил лимит; сократите число занятий или слотов")
            if any(conflicts(lesson, slot, other, assigned) for other, assigned in chosen):
                continue
            chosen.append((lesson, slot))
            if search(index + 1):
                return True
            chosen.pop()
        return False

    if not search(0):
        raise ValueError("Невозможно составить расписание без конфликтов")
    return chosen
