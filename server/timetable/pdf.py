"""Печатная таблица расписания в PDF."""

from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def render_schedule(rows):
    fonts = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    path = next((font for font in fonts if font.exists()), None)
    if path is None:
        raise RuntimeError("Не найден шрифт с поддержкой кириллицы")
    pdfmetrics.registerFont(TTFont("Schedule", str(path)))
    style = ParagraphStyle("cell", fontName="Schedule", fontSize=9, leading=12)
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=30, rightMargin=30)
    data = [[Paragraph(value, style) for value in ("День", "Пара", "Группа", "Предмет", "Преподаватель", "Аудитория")]]
    data.extend([Paragraph(str(value), style) for value in row] for row in rows)
    table = Table(data, colWidths=[55, 45, 115, 160, 155, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
    ]))
    document.build([Paragraph("Расписание", ParagraphStyle("title", parent=style, fontSize=16, leading=21)), Spacer(1, 16), table])
    return buffer.getvalue()
