from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Lesson, Room, ScheduleEntry, StudyGroup, Subject, Teacher, TimeSlot


class CleanModelSerializer(serializers.ModelSerializer):
    def get_fields(self):
        fields = super().get_fields()
        if "name" in fields:
            for validator in fields["name"].validators:
                if isinstance(validator, UniqueValidator):
                    validator.message = "Такое название уже существует"
        return fields

    def validate(self, attrs):
        instance = self.instance or self.Meta.model()
        for key, value in attrs.items():
            setattr(instance, key, value)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages) from exc
        return attrs

    def create(self, validated_data):
        try:
            return super().create(validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError("Такая запись уже существует") from exc

    def update(self, instance, validated_data):
        try:
            return super().update(instance, validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError("Такая запись уже существует") from exc


class TeacherSerializer(CleanModelSerializer):
    class Meta:
        model = Teacher
        fields = ["id", "name"]


class GroupSerializer(CleanModelSerializer):
    class Meta:
        model = StudyGroup
        fields = ["id", "name"]


class SubjectSerializer(CleanModelSerializer):
    class Meta:
        model = Subject
        fields = ["id", "name"]


class RoomSerializer(CleanModelSerializer):
    class Meta:
        model = Room
        fields = ["id", "name", "capacity"]


class SlotSerializer(CleanModelSerializer):
    class Meta:
        model = TimeSlot
        fields = ["id", "day", "period", "room"]


class LessonSerializer(CleanModelSerializer):
    class Meta:
        model = Lesson
        fields = ["id", "group", "teacher", "subject", "quantity"]


class ScheduleSerializer(CleanModelSerializer):
    class Meta:
        model = ScheduleEntry
        fields = ["id", "lesson", "slot"]
