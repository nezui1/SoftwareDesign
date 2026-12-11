"""Собрать отчёт по лабораторной №8 из проверяемых данных и скриншотов."""

import json
from shutil import copy2
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "screenshots"
SNAPSHOT = json.loads((ROOT / "lab8-release-snapshot.json").read_text(encoding="utf-8-sig"))


def make_charts():
    plt.rcParams["font.family"] = "DejaVu Sans"
    activity = SNAPSHOT["weekly_git_activity"]
    weeks = list(activity)
    counts = [activity[week]["commits"] for week in weeks]
    figure, axis = plt.subplots(figsize=(8, 3.2))
    bars = axis.bar(weeks, counts, color="#555555", width=0.55)
    axis.bar_label(bars)
    axis.set_ylabel("Коммиты")
    axis.set_ylim(0, max(counts) + 2)
    axis.spines[["right", "top"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(SHOTS / "lab8-git-weeks.png", dpi=180)
    plt.close(figure)

    stages = ["Старт", "Модель", "Справочники", "Генерация", "Интерфейс", "Проверка"]
    remaining = [14, 12, 8, 4, 1, 0]
    figure, axis = plt.subplots(figsize=(8, 3.2))
    axis.plot(stages, remaining, color="#333333", marker="o", linewidth=2)
    for x, y in enumerate(remaining):
        axis.annotate(str(y), (x, y), xytext=(0, 7), textcoords="offset points", ha="center")
    axis.set_ylabel("Оставшиеся задачи")
    axis.set_ylim(0, 15)
    axis.spines[["right", "top"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(SHOTS / "lab8-plan-burndown.png", dpi=180)
    plt.close(figure)


def paragraph(document, text, bold=False):
    item = document.add_paragraph()
    run = item.add_run(text)
    run.bold = bold
    return item


def figure(document, filename, caption, width=15.0):
    item = document.add_paragraph()
    item.alignment = WD_ALIGN_PARAGRAPH.CENTER
    item.paragraph_format.keep_with_next = True
    item.add_run().add_picture(str(SHOTS / filename), width=Cm(width))
    label = document.add_paragraph(caption)
    label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label.style = "Caption"
    label.paragraph_format.space_after = Pt(11)


def table(document, headers, rows):
    result = document.add_table(rows=1, cols=len(headers))
    result.style = "Table Grid"
    result.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, value in zip(result.rows[0].cells, headers):
        cell.text = value
    for values in rows:
        cells = result.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = str(value)
    document.add_paragraph()


def main():
    make_charts()
    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(1.7)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    document.styles["Caption"].font.name = "Times New Roman"
    document.styles["Caption"].font.size = Pt(10)
    document.styles["Caption"].font.color.rgb = RGBColor(0, 0, 0)
    for level in (1, 2):
        heading = document.styles[f"Heading {level}"]
        heading.font.name = "Times New Roman"
        heading.font.color.rgb = RGBColor(0, 0, 0)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Лабораторная работа №8").bold = True
    subtitle = document.add_paragraph("Отчёт о релизе генератора учебного расписания")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph(document, "Состояние на 11 декабря 2026 года. Ветка lab8.")

    document.add_heading("1. Результат реализации", level=1)
    paragraph(document, "В исходном плане лабораторной №3 был предусмотрен web-сервис для составления учебного расписания. В ветке lab8 добавлено приложение: сервер на Django REST Framework, интерфейс на React и TypeScript, хранение в PostgreSQL. Прежний прототип в scheduler_lab оставлен для сравнения этапов разработки.")
    paragraph(document, "В базе выделены преподаватели, группы, дисциплины, аудитории, доступные временные слоты, учебная нагрузка и назначения в расписании. Редактор создаёт и меняет эти записи, запускает генерацию и исправляет отдельные назначения. Пользователь без прав редактора просматривает расписание, применяет фильтры и выгружает PDF.")
    paragraph(document, "Генератор проверяет занятость группы, преподавателя и аудитории. Если первый выбор слота мешает разместить следующие занятия, поиск возвращается к предыдущему выбору. У поиска есть лимит размера входных данных и числа проверок, чтобы сервер не зависал на больших наборах.")
    figure(document, "lab8-schedule.png", "Рисунок 1 - Составленное расписание в недельной сетке", 15.5)
    paragraph(document, "На локальной базе PostgreSQL проверен пример с тремя видами занятий и шестью назначениями. В базе находятся 3 преподавателя, 2 группы, 3 дисциплины, 3 аудитории и 60 доступных слотов. Данные не исчезают после обновления страницы.")
    figure(document, "lab8-data.png", "Рисунок 2 - Управление учебной нагрузкой", 15.0)
    figure(document, "lab8-manual.png", "Рисунок 3 - Форма изменения отдельного назначения", 15.0)
    paragraph(document, "При ручной правке сервер повторно проверяет конфликты. Нельзя поставить группу или преподавателя в две аудитории одновременно, повторно занять слот либо назначить больше пар, чем указано в нагрузке. Неверный номер пары и дубли справочников отклоняются до сохранения.")
    figure(document, "lab8-validation-message.png", "Рисунок 4 - Сообщение при попытке добавить дубликат преподавателя", 12.0)
    paragraph(document, "Выгрузка PDF строится из текущего расписания. В неё попадают выбранные фильтры по группе и преподавателю. Файл содержит таблицу с днём, номером пары, группой, дисциплиной, преподавателем и аудиторией.")
    figure(document, "lab8-pdf.png", "Рисунок 5 - PDF-выгрузка расписания", 15.0)

    document.add_heading("2. Время выполнения задач", level=1)
    paragraph(document, "В лабораторной №3 план составил 81,3 часа функциональных задач и 27 часов этапных работ, всего 108,3 часа. Учёт фактически затраченного времени не вёлся. Созданная 11 декабря 2026 года доска YouGile фиксирует перечень задач на текущую дату, но не восстанавливает затраты времени за предыдущие недели. Поэтому фактическое отклонение вычислить нельзя. Ниже дан ретроспективный диапазон трудозатрат по объёму выполненной работы; он не заменяет табель времени.")
    table(document, ["Блок работ", "План, ч", "Оценка, ч"], [
        ("Модель, проект и база", "9,5", "8-12"),
        ("Доступ и справочники", "23,7", "18-25"),
        ("Ограничения, поиск и конфликты", "22,0", "15-22"),
        ("Просмотр, правка и PDF", "19,2", "12-18"),
        ("Интеграционные проверки", "7,0", "7-10"),
        ("Этапные работы", "27,0", "12-20"),
        ("Итого", "108,3", "72-107"),
    ])
    paragraph(document, "Диапазон оценки ниже плана из-за повторного использования ядра и проверок из лабораторных №5-7, готовых библиотек и ограниченного учебного объёма данных. Одновременно добавились миграции, разграничение прав и проверки на PostgreSQL. Точная причина и величина отклонения могут быть определены только по журналу часов.")

    document.add_heading("3. Задачи и показатели репозитория", level=1)
    paragraph(document, "В исходном плане перечислено 14 функциональных задач. На доске YouGile «КПО 2026 - SoftwareDesign» 11 декабря 2026 года созданы 14 соответствующих карточек, две карточки дополнительных работ и две карточки исправлений. Дополнительные работы: CSV-экспорт прототипа и проверка входных данных. Исправления: порядок дней при генерации и сообщения о повторных записях. Карточки добавлены ретроспективно и не подтверждают даты выполнения работ или затраченные часы.")
    figure(document, "lab8-yougile-board.png", "Рисунок 6 - Доска задач YouGile на 11 декабря 2026 года", 15.0)
    figure(document, "lab8-plan-burndown.png", "Рисунок 7 - Плановое уменьшение остатка 14 задач по этапам лабораторной №3; не данные YouGile", 14.0)
    paragraph(document, "Диаграмма показывает плановую последовательность: модель, справочники, генерация, пользовательские функции и проверка. Фактическую скорость закрытия задач по неделям из YouGile построить нельзя без истории карточек. Коммит Git не равен одной закрытой задаче.")
    activity = SNAPSHOT["weekly_git_activity"]
    table(document, ["Неделя", "Коммиты", "Добавлено строк", "Удалено строк"], [
        (week, values["commits"], values["added_lines"], values["deleted_lines"])
        for week, values in activity.items()
    ])
    figure(document, "lab8-git-weeks.png", "Рисунок 8 - Активность коммитов по неделям из истории Git", 14.0)
    paragraph(document, "Строки, добавленные в Git, включают конфигурацию, миграции, документацию и lock-файл зависимостей. Поэтому их нельзя считать только вручную написанным исходным кодом.")
    size = SNAPSHOT["project_size"]
    paragraph(document, f"Объём отслеживаемых исходных файлов на снимке: {size['source_files']} файлов и {size['source_lines']} строк. Тесты: {size['test_files']} файла и {size['test_lines']} строк. Измерение выполнено скриптом scheduler_lab/scripts/release_snapshot.py для ветки lab8. На локальном запуске прошли 18 тестов старого ядра и 7 проверок нового приложения; сборка интерфейса и статический анализ завершились успешно.")

    document.add_heading("4. Вывод", level=1)
    paragraph(document, "Реализован учебный релиз системы с постоянным хранением в PostgreSQL, доступом по ролям, вводом исходных данных, генерацией, проверкой конфликтов, ручной правкой, фильтрами и PDF. Приложение проверено через API и браузер. Доска YouGile содержит 18 карточек по учебному проекту. Производственное развёртывание, реальные часы работы и история закрытия карточек по неделям не подтверждены.")
    document.save(ROOT / "Лабораторная работа №8 YouGile.docx")
    from edit_lab_reports_678 import edit8

    edit8()
    copy2(ROOT / "Лабораторная работа №8 YouGile.docx", ROOT / "Лабораторная работа №8.docx")


if __name__ == "__main__":
    main()
