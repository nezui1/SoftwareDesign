from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from timetable.views import (
    GroupViewSet,
    LessonViewSet,
    RoomViewSet,
    ScheduleEntryViewSet,
    SlotViewSet,
    SubjectViewSet,
    TeacherViewSet,
    csrf,
    generate,
    login_view,
    logout_view,
    me,
    pdf_export,
)

router = DefaultRouter()
for prefix, viewset in [
    ("teachers", TeacherViewSet), ("groups", GroupViewSet),
    ("subjects", SubjectViewSet), ("rooms", RoomViewSet),
    ("slots", SlotViewSet), ("lessons", LessonViewSet),
    ("schedule", ScheduleEntryViewSet),
]:
    router.register(prefix, viewset, basename=prefix)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/csrf/", csrf),
    path("api/login/", login_view),
    path("api/logout/", logout_view),
    path("api/me/", me),
    path("api/generate/", generate),
    path("api/export/pdf/", pdf_export),
    path("api/", include(router.urls)),
]
