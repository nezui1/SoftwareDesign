from django.contrib import admin

from .models import Lesson, Room, ScheduleEntry, StudyGroup, Subject, Teacher, TimeSlot

for model in (Teacher, StudyGroup, Subject, Room, TimeSlot, Lesson, ScheduleEntry):
    admin.site.register(model)
