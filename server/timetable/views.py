"""REST API, авторизация и экспорт расписания."""

import json

from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .domain import LessonItem, SlotItem, solve
from .models import Lesson, Room, ScheduleEntry, StudyGroup, Subject, Teacher, TimeSlot
from .pdf import render_schedule
from .serializers import (
    GroupSerializer,
    LessonSerializer,
    RoomSerializer,
    ScheduleSerializer,
    SlotSerializer,
    SubjectSerializer,
    TeacherSerializer,
)


class EditorOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.method in permissions.SAFE_METHODS or request.user.is_staff
        )


class EditorOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_staff


class BaseViewSet(viewsets.ModelViewSet):
    permission_classes = [EditorOrReadOnly]


class TeacherViewSet(BaseViewSet):
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer


class GroupViewSet(BaseViewSet):
    queryset = StudyGroup.objects.all()
    serializer_class = GroupSerializer


class SubjectViewSet(BaseViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer


class RoomViewSet(BaseViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer


class SlotViewSet(BaseViewSet):
    queryset = TimeSlot.objects.select_related("room")
    serializer_class = SlotSerializer


class LessonViewSet(BaseViewSet):
    queryset = Lesson.objects.select_related("group", "teacher", "subject")
    serializer_class = LessonSerializer


class ScheduleEntryViewSet(BaseViewSet):
    serializer_class = ScheduleSerializer

    def get_queryset(self):
        queryset = ScheduleEntry.objects.select_related("lesson", "slot")
        for field in ("group", "teacher"):
            value = self.request.query_params.get(field)
            if value:
                queryset = queryset.filter(**{f"lesson__{field}_id": value})
        return queryset


@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({"ok": True})


@csrf_protect
def login_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Требуется POST"}, status=405)
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Неверный JSON"}, status=400)
    user = authenticate(request, username=data.get("username"), password=data.get("password"))
    if user is None:
        return JsonResponse({"error": "Неверный логин или пароль"}, status=401)
    login(request, user)
    return JsonResponse({"username": user.username, "is_editor": user.is_staff})


@csrf_protect
def logout_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Требуется POST"}, status=405)
    logout(request)
    return JsonResponse({"ok": True})


@api_view(["GET"])
def me(request):
    return Response({"username": request.user.username, "is_editor": request.user.is_staff})


@api_view(["POST"])
@permission_classes([EditorOnly])
def generate(request):
    lessons = list(Lesson.objects.select_related("subject"))
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    slots = sorted(TimeSlot.objects.all(), key=lambda item: (days.index(item.day), item.period, item.room_id))
    items = [
        LessonItem(item.id, item.group_id, item.teacher_id, item.subject.name)
        for item in lessons for _ in range(item.quantity)
    ]
    options = [SlotItem(item.id, item.day, item.period, item.room_id) for item in slots]
    try:
        result = solve(items, options)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    with transaction.atomic():
        ScheduleEntry.objects.all().delete()
        ScheduleEntry.objects.bulk_create([
            ScheduleEntry(lesson_id=lesson.id, slot_id=slot.id) for lesson, slot in result
        ])
    return Response({"created": len(result)})


@api_view(["GET"])
def pdf_export(request):
    entries = ScheduleEntry.objects.select_related(
        "lesson__group", "lesson__teacher", "lesson__subject", "slot__room"
    )
    for field in ("group", "teacher"):
        value = request.query_params.get(field)
        if value:
            entries = entries.filter(**{f"lesson__{field}_id": value})
    rows = [
        (
            entry.slot.day, entry.slot.period, entry.lesson.group.name,
            entry.lesson.subject.name, entry.lesson.teacher.name, entry.slot.room.name,
        )
        for entry in entries
    ]
    content = render_schedule(rows)
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="schedule.pdf"'
    return response
