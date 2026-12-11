from django.core.exceptions import ValidationError
from django.db import models

DAYS = [(value, label) for value, label in [
    ("Пн", "Понедельник"), ("Вт", "Вторник"), ("Ср", "Среда"),
    ("Чт", "Четверг"), ("Пт", "Пятница"), ("Сб", "Суббота"),
    ("Вс", "Воскресенье"),
]]


class NamedModel(models.Model):
    name = models.CharField("название", max_length=100, unique=True)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name


class Teacher(NamedModel):
    class Meta(NamedModel.Meta):
        verbose_name = "преподаватель"


class StudyGroup(NamedModel):
    class Meta(NamedModel.Meta):
        verbose_name = "группа"


class Subject(NamedModel):
    class Meta(NamedModel.Meta):
        verbose_name = "дисциплина"


class Room(NamedModel):
    capacity = models.PositiveIntegerField(default=30)

    class Meta(NamedModel.Meta):
        verbose_name = "аудитория"

    def clean(self):
        if self.capacity < 1:
            raise ValidationError({"capacity": "Вместимость должна быть больше нуля"})


class TimeSlot(models.Model):
    day = models.CharField(max_length=2, choices=DAYS)
    period = models.PositiveSmallIntegerField()
    room = models.ForeignKey(Room, on_delete=models.PROTECT)

    class Meta:
        ordering = ["day", "period", "room__name"]
        constraints = [models.UniqueConstraint(fields=["day", "period", "room"], name="unique_time_room")]

    def clean(self):
        if not 1 <= self.period <= 8:
            raise ValidationError({"period": "Номер пары должен быть от 1 до 8"})

    def __str__(self):
        return f"{self.day}, {self.period}-я пара, {self.room}"


class Lesson(models.Model):
    group = models.ForeignKey(StudyGroup, on_delete=models.PROTECT)
    teacher = models.ForeignKey(Teacher, on_delete=models.PROTECT)
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["group__name", "subject__name", "id"]
        constraints = [models.UniqueConstraint(fields=["group", "teacher", "subject"], name="unique_lesson")]

    def clean(self):
        if not 1 <= self.quantity <= 10:
            raise ValidationError({"quantity": "Число занятий должно быть от 1 до 10"})

    def __str__(self):
        return f"{self.group}: {self.subject} ({self.teacher})"


class ScheduleEntry(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    slot = models.OneToOneField(TimeSlot, on_delete=models.PROTECT)

    class Meta:
        ordering = ["slot__day", "slot__period", "slot__room__name"]

    def clean(self):
        if not self.lesson_id or not self.slot_id:
            return
        other = ScheduleEntry.objects.select_related("lesson", "slot").exclude(pk=self.pk)
        for entry in other.filter(slot__day=self.slot.day, slot__period=self.slot.period):
            if entry.lesson.group_id == self.lesson.group_id:
                raise ValidationError("Группа уже занята в это время")
            if entry.lesson.teacher_id == self.lesson.teacher_id:
                raise ValidationError("Преподаватель уже занят в это время")
        if other.filter(lesson=self.lesson).count() >= self.lesson.quantity:
            raise ValidationError("Для занятия уже назначено требуемое число пар")

    def __str__(self):
        return f"{self.lesson} - {self.slot}"
