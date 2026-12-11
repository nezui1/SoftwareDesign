"""Точечная правка ссылок на иллюстрации и тест-кейсов в отчётах №6-8."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


ROOT = Path(__file__).resolve().parent


def find(doc, start):
    return next(p for p in doc.paragraphs if p.text.startswith(start))


def append(doc, start, text):
    paragraph = find(doc, start)
    if text not in paragraph.text:
        paragraph.add_run(text)


def table_caption(doc, table, text):
    if any(p.text == text for p in doc.paragraphs):
        return
    paragraph = doc.add_paragraph(text)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.style = find(doc, "Рисунок 1").style
    table._tbl.addprevious(paragraph._p)


def edit6():
    path = ROOT / "Лабораторная работа №6.docx"
    doc = Document(path)
    append(doc, "В каталоге scheduler_lab", " Исходные данные показаны на рисунке 1, результат работы прототипа - на рисунке 2.")
    append(doc, "Проверочный пример содержит", " Отказ при нехватке слотов показан на рисунке 3.")
    append(doc, "По лабораторной №3", " Разбивка примерных трудозатрат приведена в таблице 1.")
    paragraph = find(doc, "Оценка 3-5 часов")
    paragraph.text = "Оценка 3-5 часов близка к плану 4 часа, но не является записью фактически отработанного времени: журнал часов не вёлся. По одному прототипу нельзя пересчитать трудоёмкость всего проекта."
    table_caption(doc, doc.tables[0], "Таблица 1 - Оценка трудозатрат на прототип")
    doc.save(path)


CASES = [
    ("C1", "Два занятия одной группы и преподавателя, два периода", "Занятия назначены на разные периоды."),
    ("C2", "Разные группы и преподаватели, две аудитории на одну пару", "Оба занятия идут в первую пару параллельно."),
    ("C3", "Одно занятие, список слотов пуст", "ValueError: нет свободного слота."),
    ("C4", "Одно и то же занятие передано дважды", "ValueError: занятия должны быть уникальными."),
    ("W1", "GET главной страницы /", "HTTP 200; в HTML есть форма и кнопка генерации."),
    ("W2", "POST /api/schedule: два занятия одной группы, два периода", "HTTP 200; два назначения в разных периодах."),
    ("W3", "POST /api/schedule: занятие без слотов", "HTTP 400; сообщение об отсутствии слота."),
    ("W4", "POST /api/schedule без поля slots", "HTTP 400; JSON с полем error."),
    ("W5", "GET несуществующей страницы /missing", "HTTP 404."),
    ("W6", "POST по несуществующему адресу /missing", "HTTP 404."),
    ("W7", "POST /api/schedule с некорректным JSON", "HTTP 400; JSON с полем error."),
]


def edit7():
    path = ROOT / "Лабораторная работа №7.docx"
    doc = Document(path)
    table_caption(doc, doc.tables[0], "Таблица 1 - Уровни автоматического тестирования")
    append(doc, "Тесты из test_core.py", " Общее разделение проверок дано в таблице 1. Подробные тест-кейсы C1-C4 и W1-W7 приведены в таблице 2.")
    if not any(p.text.startswith("Таблица 2 - Тест-кейсы") for p in doc.paragraphs):
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        for cell, label in zip(table.rows[0].cells, ("№", "Входные данные или действие", "Ожидаемый результат")):
            cell.text = label
        for row in CASES:
            for cell, value in zip(table.add_row().cells, row):
                cell.text = value
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(9)
        anchor = find(doc, "Тесты из test_core.py")
        anchor._p.addnext(table._tbl)
        table_caption(doc, table, "Таблица 2 - Тест-кейсы ядра (C) и HTTP API (W)")
    append(doc, "pytest формирует junit.xml", " Пример JUnit XML показан на рисунке 1, отчёт покрытия - на рисунке 2, а метрики - на рисунке 3.")
    append(doc, "Проверка ветки lab7", " Успешный запуск verify и build в GitHub Actions показан на рисунке 4.")
    doc.save(path)


def edit8():
    path = ROOT / "Лабораторная работа №8 YouGile.docx"
    doc = Document(path)
    append(doc, "В базе выделены", " Интерфейс с составленным расписанием показан на рисунке 1.")
    append(doc, "На локальной базе PostgreSQL", " Управление учебной нагрузкой показано на рисунке 2, форма изменения назначения - на рисунке 3.")
    append(doc, "При ручной правке", " Пример сообщения о дубликате приведён на рисунке 4.")
    append(doc, "Выгрузка PDF строится", " Пример выгруженного документа показан на рисунке 5.")
    append(doc, "В лабораторной №3 план составил", " План и оценка по блокам сопоставлены в таблице 1.")
    append(doc, "В исходном плане перечислено", " Состояние доски показано на рисунке 6, плановая динамика задач - на рисунке 7.")
    append(doc, "Диаграмма показывает", " Показатели коммитов по неделям приведены в таблице 2 и на рисунке 8.")
    table_caption(doc, doc.tables[0], "Таблица 1 - План и ретроспективная оценка трудозатрат")
    table_caption(doc, doc.tables[1], "Таблица 2 - Активность Git по неделям")
    doc.save(path)


if __name__ == "__main__":
    edit6()
    edit7()
    edit8()
