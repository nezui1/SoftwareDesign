"""Проверка данных перед составлением расписания."""

DAYS = {"Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"}


def validate_payload(payload: object) -> dict[str, list[dict]]:
    if not isinstance(payload, dict):
        raise TypeError("Неверный формат запроса")

    lessons = payload.get("lessons")
    slots = payload.get("slots")
    if not isinstance(lessons, list) or not lessons:
        raise ValueError("Добавьте хотя бы одно занятие")
    if not isinstance(slots, list) or not slots:
        raise ValueError("Добавьте хотя бы один слот")

    clean_lessons = []
    seen_lessons = set()
    for number, item in enumerate(lessons, 1):
        if not isinstance(item, dict) or set(item) != {"group", "teacher", "subject"}:
            raise ValueError(f"Занятие {number}: нужны группа, преподаватель и предмет")
        values = [item[key] for key in ("group", "teacher", "subject")]
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError(f"Занятие {number}: заполните все поля")
        group, teacher, subject = (value.strip() for value in values)
        key = (group, teacher, subject)
        if key in seen_lessons:
            raise ValueError(f"Занятие {number}: повтор занятия")
        seen_lessons.add(key)
        clean_lessons.append({"group": group, "teacher": teacher, "subject": subject})

    clean_slots = []
    seen_slots = set()
    for number, item in enumerate(slots, 1):
        if not isinstance(item, dict) or set(item) != {"day", "period", "room"}:
            raise ValueError(f"Слот {number}: нужны день, номер пары и аудитория")
        day, period, room = item["day"], item["period"], item["room"]
        if not isinstance(day, str) or day.strip() not in DAYS:
            raise ValueError(f"Слот {number}: день должен быть от Пн до Вс")
        if type(period) is not int or not 1 <= period <= 8:
            raise ValueError(f"Слот {number}: номер пары должен быть от 1 до 8")
        if not isinstance(room, str) or not room.strip():
            raise ValueError(f"Слот {number}: укажите аудиторию")
        key = (day.strip(), period, room.strip())
        if key in seen_slots:
            raise ValueError(f"Слот {number}: повтор слота")
        seen_slots.add(key)
        clean_slots.append({"day": key[0], "period": period, "room": key[2]})

    return {"lessons": clean_lessons, "slots": clean_slots}
