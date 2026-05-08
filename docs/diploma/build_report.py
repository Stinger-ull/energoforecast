"""Builds the diploma explanatory note (.docx) for the project
'Разработка системы прогнозирования потребления электроэнергии
с использованием искусственных нейронных сетей'.

Run from repo root:
    python -m docs.diploma.build_report
or:
    python docs/diploma/build_report.py

Output: docs/diploma/output/diploma_report.docx
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "diploma"
DIAGRAMS = DOCS / "diagrams"
SCREENSHOTS = DOCS / "screenshots"
ARTIFACTS = ROOT / "artifacts"
OUTPUT = DOCS / "output" / "diploma_report.docx"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

UNIVERSITY = "Алматинский университет энергетики и связи имени Гумарбека Даукеева"
DEPARTMENT = "Кафедра «Информационные системы»"
SPECIALTY = "6B06103 — Информационные системы"
GROUP = "ИС-23-2б"
STUDENT = "Рамазанулы Нуржан"
SUPERVISOR_TITLE = "ст. преподаватель"
SUPERVISOR_NAME = "Купарова А.Т."
CITY_YEAR = "Алматы, 2026"
TOPIC = (
    "Разработка системы прогнозирования потребления электроэнергии "
    "с использованием искусственных нейронных сетей"
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _set_cell_borders(cell) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{edge}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "000000")
        tc_borders.append(b)
    tc_pr.append(tc_borders)


def _add_page_break(doc) -> None:
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)


def _add_toc_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = r'TOC \o "1-3" \h \z \u'
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "separate")
    note_run = OxmlElement("w:t")
    note_run.text = (
        "Оглавление обновляется автоматически: F9 в Word или ПКМ → Update Field."
    )
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    run._r.append(note_run)
    run._r.append(fld_char3)


def _setup_styles(doc) -> None:
    """Set up Times New Roman 14 / 1.5 line spacing per Kazakh diploma standard."""
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.space_before = Pt(0)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:cs"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "Times New Roman")

    for h, size, bold in (("Heading 1", 14, True),
                           ("Heading 2", 14, True),
                           ("Heading 3", 14, True)):
        st = styles[h]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        st.paragraph_format.first_line_indent = Cm(0)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        rPr = st.element.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.append(rFonts)
        rFonts.set(qn("w:ascii"), "Times New Roman")
        rFonts.set(qn("w:hAnsi"), "Times New Roman")
        rFonts.set(qn("w:cs"), "Times New Roman")

    # margins per ГОСТ-style: 30 left, 10 right, 20 top/bottom
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(1.5)
    # add page numbers in footer (bottom right)
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _add_page_number_field(p)


def add_h1(doc, text: str, page_break_before: bool = True):
    if page_break_before:
        _add_page_break(doc)
    p = doc.add_heading(text.upper(), level=1)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    return p


def add_h2(doc, text: str):
    p = doc.add_heading(text, level=2)
    p.paragraph_format.first_line_indent = Cm(0)
    return p


def add_h3(doc, text: str):
    p = doc.add_heading(text, level=3)
    p.paragraph_format.first_line_indent = Cm(0)
    return p


def add_p(doc, text: str, *, indent: bool = True, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph(text)
    p.alignment = align
    if not indent:
        p.paragraph_format.first_line_indent = Cm(0)
    return p


def add_paragraphs(doc, text_block: str) -> None:
    """Splits a multi-paragraph string by blank lines and adds each paragraph."""
    for raw in text_block.strip().split("\n\n"):
        stripped = raw.strip()
        if not stripped:
            continue
        add_p(doc, stripped)


def add_image(doc, path, *, width_cm: float = 16.0, caption: str = ""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    path = Path(path)
    if path.exists():
        p.add_run().add_picture(str(path), width=Cm(width_cm))
    else:
        p.add_run(f"[ИЗОБРАЖЕНИЕ НЕ НАЙДЕНО: {path.name}]")
    if caption:
        cp = doc.add_paragraph(caption)
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.first_line_indent = Cm(0)
        cp.runs[0].italic = True


def add_bullets(doc, items: list[str]) -> None:
    for it in items:
        p = doc.add_paragraph(it, style="List Bullet")
        p.paragraph_format.first_line_indent = Cm(0)


def add_numbered(doc, items: list[str]) -> None:
    for it in items:
        p = doc.add_paragraph(it, style="List Number")
        p.paragraph_format.first_line_indent = Cm(0)


def add_table(doc, header: list[str], rows: list[list[str]],
              *, caption: str = "", col_widths_cm: list[float] | None = None) -> None:
    if caption:
        cp = doc.add_paragraph(caption)
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.first_line_indent = Cm(0)
        cp.runs[0].italic = True
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(12)
        hdr[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_borders(hdr[i])
    for ri, row in enumerate(rows, start=1):
        cells = table.rows[ri].cells
        for ci, val in enumerate(row):
            cells[ci].text = str(val)
            for p in cells[ci].paragraphs:
                for run in p.runs:
                    run.font.size = Pt(12)
            cells[ci].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _set_cell_borders(cells[ci])
    if col_widths_cm:
        for i, w in enumerate(col_widths_cm):
            for row in table.rows:
                row.cells[i].width = Cm(w)


def add_code(doc, code: str, *, caption: str = "") -> None:
    if caption:
        cp = doc.add_paragraph(caption)
        cp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp.paragraph_format.first_line_indent = Cm(0)
        cp.runs[0].italic = True
    for line in code.split("\n"):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line if line else " ")
        run.font.name = "Courier New"
        run.font.size = Pt(10)
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.append(rFonts)
        rFonts.set(qn("w:ascii"), "Courier New")
        rFonts.set(qn("w:hAnsi"), "Courier New")
        rFonts.set(qn("w:cs"), "Courier New")


# --------------------------------------------------------------------------- #
# data — load training summary so metrics are real
# --------------------------------------------------------------------------- #
def load_summary() -> dict:
    p = ARTIFACTS / "reports" / "training_summary_DE.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"models": [], "baselines": []}


SUMMARY = load_summary()


def fmt(val: float, digits: int = 2) -> str:
    return f"{val:,.{digits}f}".replace(",", " ")


# --------------------------------------------------------------------------- #
# sections
# --------------------------------------------------------------------------- #
def title_page(doc) -> None:
    section = doc.sections[0]
    section.different_first_page_header_footer = False

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("МИНИСТЕРСТВО ОБРАЗОВАНИЯ И НАУКИ\nРЕСПУБЛИКИ КАЗАХСТАН")
    r.bold = True

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("\nНекоммерческое акционерное общество\n«АЛМАТИНСКИЙ УНИВЕРСИТЕТ ЭНЕРГЕТИКИ И СВЯЗИ\nимени Гумарбека Даукеева»")
    r.bold = True; r.font.size = Pt(13)

    p = doc.add_paragraph("\n"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph(f"Институт информационных технологий\n{DEPARTMENT}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph(f"Образовательная программа: {SPECIALTY}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run("«ДОПУЩЕН К ЗАЩИТЕ»").bold = True
    p = doc.add_paragraph("Заведующий кафедрой\n«Информационные системы»")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph("____________ ___________________")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph("«____» __________ 2026 г.")
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("ДИПЛОМНЫЙ ПРОЕКТ")
    r.bold = True; r.font.size = Pt(20)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run("Пояснительная записка")
    r.bold = True; r.font.size = Pt(14)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(f"На тему: «{TOPIC}»")
    r.bold = True

    p = doc.add_paragraph(f"Специальность: {SPECIALTY}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph(f"Выполнил(а):\t\t{STUDENT}, гр. {GROUP}")
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph(
        f"Научный руководитель:\t{SUPERVISOR_TITLE} {SUPERVISOR_NAME}"
    )
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph("Нормоконтролёр:\t\t____________________")
    p.paragraph_format.first_line_indent = Cm(0)
    p = doc.add_paragraph("Рецензент:\t\t____________________")
    p.paragraph_format.first_line_indent = Cm(0)

    for _ in range(5):
        doc.add_paragraph()

    p = doc.add_paragraph(CITY_YEAR)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.runs[0]; r.bold = True


def task_page(doc) -> None:
    add_h1(doc, "Задание на дипломный проект")

    add_p(doc, f"Студент: {STUDENT}, группа {GROUP}.", indent=False)
    add_p(doc, f"Образовательная программа: {SPECIALTY}.", indent=False)
    add_p(doc, f"Тема дипломного проекта: «{TOPIC}».", indent=False)
    add_p(doc, "Тема утверждена приказом по университету от «____» ___________ 2025 г.",
          indent=False)
    add_p(doc, "Срок сдачи студентом законченной работы: «____» ___________ 2026 г.",
          indent=False)
    add_p(doc,
          "Исходные данные к проекту: общедоступный набор почасовых данных "
          "о потреблении электроэнергии Германии, опубликованный ENTSO-E "
          "Transparency Platform за период 01.01.2019 — 30.09.2025; "
          "погодные данные сервиса Open-Meteo (температура, скорость ветра, "
          "облачность, осадки) для аналогичного периода и региона; "
          "общенациональный календарь праздников Германии (библиотека "
          "python-holidays).", indent=False)

    add_h2(doc, "Перечень вопросов, подлежащих разработке в дипломном проекте:")
    add_numbered(doc, [
        "Анализ предметной области и обзор существующих подходов к "
        "прогнозированию электропотребления.",
        "Сравнительный анализ статистических, классических машинно-обучаемых "
        "и нейросетевых моделей.",
        "Обоснование выбора нейросетевых архитектур (LSTM, GRU, "
        "Transformer-encoder) и инструментальных средств (Python, TensorFlow/"
        "Keras, PySide6).",
        "Формирование функциональных и нефункциональных требований "
        "к программной системе.",
        "Проектирование архитектуры приложения, разработка UML-диаграмм "
        "(прецедентов, классов, последовательности, деятельности, "
        "компонентов, развёртывания).",
        "Разработка модели хранения временного ряда и артефактов модели.",
        "Программная реализация модулей загрузки данных, признаковой "
        "инженерии, обучения, оценки и прогнозирования.",
        "Реализация графического интерфейса пользователя на PySide6 "
        "(7 функциональных страниц).",
        "Проведение экспериментов: обучение трёх архитектур и пяти базовых "
        "методов на едином хронологическом разбиении 70/15/15.",
        "Оценка качества прогноза по метрикам MAE, RMSE, MAPE, sMAPE, R²; "
        "анализ ошибок и сравнение моделей.",
        "Подготовка контрольных примеров (прогноз на 24 часа и rolling-"
        "прогноз на год) и тестирование GUI.",
        "Оформление пояснительной записки и приложений.",
    ])

    add_h2(doc, "Перечень графического материала:")
    add_bullets(doc, [
        "Диаграмма прецедентов — 1 лист.",
        "Диаграмма классов — 1 лист.",
        "Диаграммы последовательности (обучение, прогноз) — 2 листа.",
        "Диаграмма деятельности — 1 лист.",
        "Диаграмма компонентов и диаграмма развёртывания — 2 листа.",
        "Архитектурная схема системы — 1 лист.",
        "Графики обучения и сравнения моделей — 3–4 листа.",
        "Скриншоты пользовательского интерфейса — 4–5 листов.",
    ])

    add_h2(doc, "Рекомендуемая основная литература:")
    add_bullets(doc, [
        "Гудфеллоу Я., Бенджио И., Курвилль А. Глубокое обучение. — М.: ДМК Пресс, 2018.",
        "Hyndman R.J., Athanasopoulos G. Forecasting: Principles and Practice. 3rd ed. — OTexts, 2021.",
        "Chollet F. Deep Learning with Python. 2nd ed. — Manning, 2021.",
        "Vaswani A. et al. Attention Is All You Need // NeurIPS, 2017.",
    ])

    add_h2(doc, "Календарный график выполнения работ")
    add_table(doc,
              ["№", "Этап работы", "Срок"],
              [["1", "Анализ предметной области, постановка задачи", "октябрь 2025"],
               ["2", "Обзор существующих решений, выбор стека", "ноябрь 2025"],
               ["3", "Проектирование архитектуры и UML-моделей", "декабрь 2025"],
               ["4", "Программная реализация ядра пайплайна", "январь 2026"],
               ["5", "Реализация GUI и интеграция", "февраль 2026"],
               ["6", "Обучение моделей и эксперименты", "март 2026"],
               ["7", "Тестирование и оценка результатов", "апрель 2026"],
               ["8", "Оформление пояснительной записки", "май 2026"]],
              col_widths_cm=[1.0, 11.0, 4.0])

    doc.add_paragraph()
    add_p(doc, "Дата выдачи задания: «____» ___________ 2025 г.", indent=False)
    add_p(doc, "Руководитель работы: ____________________ "
               f"{SUPERVISOR_TITLE} {SUPERVISOR_NAME}", indent=False)
    add_p(doc, f"Студент:                  ____________________ {STUDENT}",
          indent=False)


def annotation(doc) -> None:
    add_h1(doc, "Аннотация")
    add_paragraphs(doc, """
В настоящем дипломном проекте разработана программная система краткосрочного прогнозирования потребления электроэнергии с использованием искусственных нейронных сетей. Система реализована на языке Python с применением фреймворка TensorFlow/Keras для построения и обучения моделей и графической библиотеки PySide6 (Qt for Python) для построения интерактивного пользовательского интерфейса. В качестве источника фактических данных использован открытый дата-сет ENTSO-E Transparency Platform за период с 1 января 2019 года по 30 сентября 2025 года, содержащий 59 160 почасовых наблюдений электропотребления Германии.

В рамках проекта спроектированы и обучены три архитектуры рекуррентных и трансформерных нейронных сетей — LSTM, GRU и Transformer-encoder — на едином хронологическом разбиении выборок (70 % обучение, 15 % валидация, 15 % тест). Дополнительно реализованы и оценены пять базовых моделей: наивный прогноз, сезонные наивные модели с периодами 24 и 168 часов, скользящее среднее и среднее по часу недели. Проведено корректное (без утечек данных) масштабирование признаков, выполнена признаковая инженерия с включением календарных циклических признаков, признаков выходных дней, признаков национальных праздников и опционально — погодных данных Open-Meteo.

Качество моделей оценено по метрикам MAE, RMSE, MAPE, sMAPE и коэффициенту детерминации R² на тестовой выборке, состоящей из исторических наблюдений, не использовавшихся в обучении. Реализован графический интерфейс из семи функциональных страниц («Обзор», «Данные», «Аналитика», «Прогноз», «Модель», «Отчёты», «Архитектура»), позволяющий аналитику взаимодействовать с системой без программирования: загружать данные, просматривать статистику и сезонность, обучать и сравнивать модели, получать прогнозы на горизонты от 24 часов до года, выгружать таблицы и диаграммы.

Объём пояснительной записки — _____ страниц без учёта приложений; работа содержит ___ рисунков, ___ таблиц, ___ источников литературы; в приложениях приведены техническое задание и листинги основных программных модулей.
""")

    add_h2(doc, "Аннотация (қазақ тілінде)")
    add_paragraphs(doc, """
Дипломдық жобада жасанды нейрондық желілерді пайдалана отырып электр энергиясын тұтынуды қысқа мерзімді болжау үшін бағдарламалық жүйе әзірленді. Жүйе Python тілінде, модельдерді құру және оқыту үшін TensorFlow/Keras кітапханасының және интерактивті графикалық интерфейс үшін PySide6 (Qt for Python) кітапханасының көмегімен жүзеге асырылды. Деректер көзі ретінде ENTSO-E Transparency Platform-ның 2019 жылдың 1 қаңтары мен 2025 жылдың 30 қыркүйегі аралығындағы Германияның сағаттық тұтыну деректері пайдаланылды.

Жобада LSTM, GRU және Transformer-encoder үш нейрондық желі архитектурасы бір хронологиялық бөлуде (70/15/15) оқытылды. Сонымен қатар бес базалық модель (naive_last, seasonal_naive_24h, seasonal_naive_168h, moving_avg_24h, hour_of_week_mean) бағаланды. Сапа MAE, RMSE, MAPE, sMAPE және R² метрикалары бойынша өлшенді. Жеті бетті қамтитын графикалық интерфейс әзірленді.
""")

    add_h2(doc, "Annotation (in English)")
    add_paragraphs(doc, """
This thesis presents a software system for short-term forecasting of electricity consumption using artificial neural networks. The system is implemented in Python with TensorFlow/Keras as the deep-learning back end and PySide6 (Qt for Python) as the GUI framework. The training data are 59 160 hourly load observations from the ENTSO-E Transparency Platform covering Germany for the period 2019-01-01 — 2025-09-30.

Three deep architectures (LSTM, GRU and a Transformer-encoder) and five baselines (naive_last, seasonal_naive_24h, seasonal_naive_168h, moving_avg_24h and hour_of_week_mean) are trained on a single chronological 70/15/15 split, with strict separation of train/validation/test data and a fitted-on-train-only MinMax scaler to avoid data leakage. Feature engineering includes cyclical calendar features, weekend flags, German public-holiday flags and optional Open-Meteo weather features. Forecasting accuracy is reported in terms of MAE, RMSE, MAPE, sMAPE and R² on the held-out test set. A seven-page Qt GUI provides the analyst with interactive data exploration, training, comparison and forecasting capabilities.
""")


def abbreviations(doc) -> None:
    add_h1(doc, "Перечень сокращений и терминов")
    add_table(doc,
              ["Сокращение / термин", "Определение"],
              [
                  ["ИНС", "Искусственная нейронная сеть."],
                  ["RNN", "Recurrent Neural Network — рекуррентная нейронная сеть."],
                  ["LSTM", "Long Short-Term Memory — рекуррентная архитектура "
                          "с долгой краткосрочной памятью."],
                  ["GRU", "Gated Recurrent Unit — упрощённая разновидность LSTM."],
                  ["Transformer", "Архитектура нейронной сети, основанная на "
                                   "механизме самовнимания."],
                  ["MAE", "Mean Absolute Error — средняя абсолютная ошибка."],
                  ["RMSE", "Root Mean Squared Error — корень среднеквадратической ошибки."],
                  ["MAPE", "Mean Absolute Percentage Error — средняя абсолютная "
                           "ошибка в процентах."],
                  ["sMAPE", "Symmetric MAPE — симметричная MAPE."],
                  ["R²", "Коэффициент детерминации (доля объяснённой дисперсии)."],
                  ["ENTSO-E", "European Network of Transmission System Operators "
                              "for Electricity — европейское объединение операторов "
                              "магистральных электрических сетей."],
                  ["API", "Application Programming Interface — программный интерфейс "
                           "взаимодействия."],
                  ["ETL", "Extract-Transform-Load — извлечение, преобразование, "
                           "загрузка данных."],
                  ["GUI", "Graphical User Interface — графический интерфейс пользователя."],
                  ["Qt", "Кроссплатформенный фреймворк построения GUI; "
                          "Python-привязка — PySide6."],
                  ["UML", "Unified Modeling Language — унифицированный язык "
                          "моделирования."],
                  ["CSV", "Comma-Separated Values — формат таблиц с разделителями."],
                  ["JSON", "JavaScript Object Notation — формат сериализации данных."],
                  ["Walk-forward валидация",
                   "Способ оценки временных рядов, при котором валидация и тест "
                   "следуют по времени за обучающей выборкой."],
                  ["Стационарный ряд",
                   "Случайный процесс, статистические характеристики которого не "
                   "зависят от времени."],
                  ["Сезонность",
                   "Периодическая составляющая временного ряда (суточная, недельная, "
                   "годовая)."],
                  ["Утечка данных",
                   "Использование при обучении информации, недоступной в момент "
                   "прогноза, что приводит к завышению метрик."],
                  ["Гиперпараметр",
                   "Параметр модели, не настраиваемый градиентным спуском (число "
                   "слоёв, ширина, скорость обучения и др.)."],
                  ["Эпоха",
                   "Полный проход по обучающей выборке во время тренировки модели."],
                  ["MinMax-нормализация",
                   "Линейное масштабирование признака к интервалу [0;1]."],
                  ["Скользящее окно",
                   "Способ формирования обучающих примеров временного ряда: на "
                   "вход подаётся последовательность из seq_len точек, на выходе — "
                   "horizon будущих точек."],
              ])


def contents_page(doc) -> None:
    add_h1(doc, "Содержание")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    _add_toc_field(p)


# --------------------------------------------------------------------------- #
# Introduction, chapters, conclusion, references, appendices
# --------------------------------------------------------------------------- #
from docs.diploma.content_sections import (  # noqa: E402
    INTRODUCTION_TEXT,
    CH1_SECTIONS,
    CH2_SECTIONS,
    CH3_SECTIONS,
    CH4_SECTIONS,
    CONCLUSION_TEXT,
    REFERENCES,
)


def _embed_image_if_exists(doc, path: Path, width_cm: float, caption: str) -> None:
    if path.exists():
        add_image(doc, str(path), width_cm=width_cm, caption=caption)


def introduction(doc) -> None:
    add_h1(doc, "Введение")
    add_paragraphs(doc, INTRODUCTION_TEXT)


def chapter_1(doc) -> None:
    add_h1(doc, "1 Аналитическая часть")
    for title, text in CH1_SECTIONS.items():
        add_h2(doc, title)
        add_paragraphs(doc, text.strip())


def chapter_2(doc) -> None:
    add_h1(doc, "2 Проектная часть")
    for title, text in CH2_SECTIONS.items():
        add_h2(doc, title)
        add_paragraphs(doc, text.strip())
    # Insert UML diagrams after section 2.5
    add_h3(doc, "Графический материал к разделу 2")
    diagrams = [
        ("use_case.png",            "Рисунок 2.1 — Диаграмма прецедентов"),
        ("class_diagram.png",       "Рисунок 2.2 — Диаграмма классов"),
        ("sequence_training.png",   "Рисунок 2.3 — Диаграмма последовательности «Обучение модели»"),
        ("sequence_forecast.png",   "Рисунок 2.4 — Диаграмма последовательности «Прогнозирование»"),
        ("activity_diagram.png",    "Рисунок 2.5 — Диаграмма деятельности"),
        ("component_diagram.png",   "Рисунок 2.6 — Диаграмма компонентов"),
        ("deployment_diagram.png",  "Рисунок 2.7 — Диаграмма развёртывания"),
        ("architecture.png",        "Рисунок 2.8 — Архитектурная схема системы"),
        ("data_model.png",          "Рисунок 2.9 — Поток данных и модель артефактов"),
    ]
    for fname, cap in diagrams:
        _embed_image_if_exists(doc, DIAGRAMS / fname, 14.0, cap)


def chapter_3(doc) -> None:
    add_h1(doc, "3 Программная реализация")
    titles = list(CH3_SECTIONS.keys())
    texts  = list(CH3_SECTIONS.values())

    # Find the GUI section (typically titled "3.9 Графический интерфейс
    # пользователя" or similar — match by index 8 if present).
    gui_idx = None
    for i, t in enumerate(titles):
        if "интерфейс" in t.lower() or "gui" in t.lower():
            gui_idx = i
            break

    for i, (t, text) in enumerate(zip(titles, texts)):
        add_h2(doc, t)
        add_paragraphs(doc, text.strip())
        if i == gui_idx:
            screens = [
                ("page_1_overview.png",     "Рисунок 3.1 — Страница «Обзор»"),
                ("page_2_forecast.png",     "Рисунок 3.2 — Страница «Прогноз»"),
                ("page_3_analytics.png",    "Рисунок 3.3 — Страница «Аналитика»"),
                ("page_4_data.png",         "Рисунок 3.4 — Страница «Данные»"),
                ("page_5_model.png",        "Рисунок 3.5 — Страница «Модель»"),
                ("page_6_reports.png",      "Рисунок 3.6 — Страница «Отчёты»"),
                ("page_7_architecture.png", "Рисунок 3.7 — Страница «Архитектура»"),
            ]
            for fname, cap in screens:
                _embed_image_if_exists(doc, SCREENSHOTS / fname, 15.5, cap)


def chapter_4(doc) -> None:
    add_h1(doc, "4 Тестирование и оценка результатов")

    titles = list(CH4_SECTIONS.keys())
    texts  = list(CH4_SECTIONS.values())

    # 4.1
    add_h2(doc, titles[0]); add_paragraphs(doc, texts[0].strip())

    # 4.2
    add_h2(doc, titles[1]); add_paragraphs(doc, texts[1].strip())

    # 4.3 — embed nn results table from real summary (if any) + text
    add_h2(doc, titles[2]); add_paragraphs(doc, texts[2].strip())
    nn_models = SUMMARY.get("models", []) or []
    if nn_models:
        rows = []
        for m in nn_models:
            t = m.get("test", {})
            rows.append([
                m.get("name", "-"),
                fmt(t.get("MAE", 0)),
                fmt(t.get("RMSE", 0)),
                fmt(t.get("MAPE", 0)),
                fmt(t.get("sMAPE", 0)),
                fmt(t.get("R2", 0), 3),
            ])
        add_table(doc,
                  ["Модель", "MAE, МВт", "RMSE, МВт", "MAPE, %", "sMAPE, %", "R²"],
                  rows,
                  caption="Таблица 4.1 — Результаты обучения нейросетевых моделей "
                          "(тестовая выборка)",
                  col_widths_cm=[3.5, 2.5, 2.5, 2.0, 2.0, 1.5])
    # embed training history images if exist
    for arch in ("lstm", "gru", "transformer"):
        p = ARTIFACTS / "reports" / f"training_history_{arch}_DE.png"
        _embed_image_if_exists(doc, p, 14.0,
                               f"Рисунок 4.{1 + ('lstm','gru','transformer').index(arch)} — "
                               f"Кривые обучения модели {arch.upper()}")

    # 4.4 — baseline table from real summary
    add_h2(doc, titles[3]); add_paragraphs(doc, texts[3].strip())
    baselines = SUMMARY.get("baselines", []) or []
    if baselines:
        rows = []
        for b in baselines:
            t = b.get("metrics", {}) or b.get("test", {})
            rows.append([
                b.get("name", "-"),
                fmt(t.get("MAE", 0)),
                fmt(t.get("RMSE", 0)),
                fmt(t.get("MAPE", 0)),
                fmt(t.get("sMAPE", 0)),
                fmt(t.get("R2", 0), 3),
            ])
        add_table(doc,
                  ["Базовая модель", "MAE, МВт", "RMSE, МВт", "MAPE, %", "sMAPE, %", "R²"],
                  rows,
                  caption="Таблица 4.2 — Результаты базовых моделей (тестовая выборка)",
                  col_widths_cm=[4.5, 2.5, 2.5, 2.0, 2.0, 1.5])

    # 4.5..4.8 — text only
    for i in (4, 5, 6, 7):
        add_h2(doc, titles[i]); add_paragraphs(doc, texts[i].strip())


def conclusion(doc) -> None:
    add_h1(doc, "Заключение")
    add_paragraphs(doc, CONCLUSION_TEXT)


def references(doc) -> None:
    add_h1(doc, "Список использованных источников")
    for i, ref in enumerate(REFERENCES, 1):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.75)
        p.add_run(f"{i}. {ref}")


def appendix_a(doc) -> None:
    _add_page_break(doc)
    add_h1(doc, "Приложение А (обязательное) Техническое задание")
    add_paragraphs(doc, """
Настоящее техническое задание (далее — ТЗ) определяет требования к разработке программной системы краткосрочного прогнозирования потребления электроэнергии с использованием искусственных нейронных сетей.

А.1 Полное наименование системы: «Программная система прогнозирования потребления электроэнергии с использованием искусственных нейронных сетей».

А.2 Сокращённое наименование: EnergoForecast.

А.3 Заказчик: Кафедра «Информационные системы» НАО АУЭС имени Гумарбека Даукеева.

А.4 Исполнитель: студент группы ИС-23-2б Рамазанулы Нуржан.

А.5 Срок выполнения: октябрь 2025 — май 2026 г.

А.6 Цель работы: разработка программной системы, обеспечивающей загрузку почасовых данных потребления электроэнергии, обучение моделей нейронных сетей трёх архитектур (LSTM, GRU, Transformer-encoder), формирование краткосрочных прогнозов на горизонте до 8 760 часов и взаимодействие с пользователем через графический интерфейс.

А.7 Назначение системы: система предназначена для использования аналитиками энергетических компаний и научными работниками в качестве инструмента для исследования временных рядов электропотребления, оценки и сравнения нейросетевых моделей прогнозирования, формирования краткосрочных прогнозов нагрузки.
""".strip())

    add_h2(doc, "А.8 Функциональные требования")
    add_numbered(doc, [
        "Загрузка почасовых данных потребления из CSV-файлов.",
        "Отображение статистических характеристик загруженного ряда.",
        "Визуализация суточного, недельного и годового профилей потребления.",
        "Обучение моделей LSTM, GRU и Transformer-encoder с настраиваемыми гиперпараметрами.",
        "Оценка пяти базовых моделей.",
        "Формирование 24-часового прогноза.",
        "Формирование rolling-прогноза на произвольный горизонт.",
        "Сравнительная оценка моделей по метрикам MAE, RMSE, MAPE, sMAPE, R².",
        "Экспорт отчётов в формате JSON и графиков в формате PNG.",
        "Просмотр архитектуры обученных моделей.",
        "Графический интерфейс из 7 функциональных страниц.",
    ])

    add_h2(doc, "А.9 Нефункциональные требования")
    add_numbered(doc, [
        "Кроссплатформенность: Windows 10/11, macOS 12+, Ubuntu 22.04+.",
        "Время инференса 24-часового прогноза — не более 2 секунд на CPU.",
        "Время обучения одной модели (30 эпох) — не более 40 минут на CPU.",
        "Объём входных данных — до 200 000 наблюдений при 8 ГБ RAM.",
        "Модульная архитектура с разделением на 6 пакетов.",
        "Возможность добавления новой архитектуры модели без изменения других модулей.",
        "Воспроизводимость экспериментов: фиксированные зависимости в requirements.txt.",
        "Отсутствие утечки данных: scaler обучается только на обучающей выборке.",
        "Отсутствие передачи пользовательских данных во внешние сервисы без согласия.",
        "Документированный код с docstring для всех публичных функций.",
    ])

    add_h2(doc, "А.10 Состав и содержание работ")
    add_table(doc,
              ["№", "Наименование этапа", "Срок"],
              [["1", "Анализ предметной области и постановка задачи", "10.2025"],
               ["2", "Обзор существующих решений и выбор стека", "11.2025"],
               ["3", "Проектирование архитектуры и UML-моделей", "12.2025"],
               ["4", "Программная реализация ядра пайплайна", "01.2026"],
               ["5", "Реализация GUI и интеграция", "02.2026"],
               ["6", "Обучение моделей и эксперименты", "03.2026"],
               ["7", "Тестирование и оценка результатов", "04.2026"],
               ["8", "Оформление пояснительной записки", "05.2026"]],
              col_widths_cm=[1.0, 11.0, 4.0])

    add_h2(doc, "А.11 Порядок контроля и приёмки")
    add_paragraphs(doc, """
Контроль выполнения работ осуществляется научным руководителем в форме периодических консультаций (не реже одного раза в две недели). Промежуточная аттестация — на заседании кафедры «Информационные системы» в марте 2026 г. Окончательная приёмка — публичная защита дипломного проекта перед Государственной экзаменационной комиссией в июне 2026 г.

Состав сдаваемых материалов: исходный код в репозитории GitHub, обученные модели и метаданные, пояснительная записка в формате DOCX/PDF, графический материал (UML-диаграммы, скриншоты, графики обучения).
""".strip())


def appendix_b(doc) -> None:
    _add_page_break(doc)
    add_h1(doc, "Приложение Б (обязательное) Листинг основных программных модулей")
    add_paragraphs(doc,
        "В приложении приведён исходный код ключевых модулей программной системы. "
        "Полный исходный код доступен в репозитории проекта на GitHub: "
        "https://github.com/Stinger-ull/energoforecast")

    files_for_appendix = [
        ("app.py", "app.py — точка входа приложения"),
        ("src/core/path.py", "src/core/path.py — пути по умолчанию"),
        ("src/data/loader.py", "src/data/loader.py — загрузка CSV"),
        ("src/data/features.py", "src/data/features.py — признаковая инженерия"),
        ("src/data/weather.py", "src/data/weather.py — клиент Open-Meteo"),
        ("src/models/lstm.py", "src/models/lstm.py — фабрика LSTM-модели"),
        ("src/models/gru.py", "src/models/gru.py — фабрика GRU-модели"),
        ("src/models/transformer.py", "src/models/transformer.py — фабрика Transformer-модели"),
        ("src/models/baselines.py", "src/models/baselines.py — базовые модели"),
        ("src/models/registry.py", "src/models/registry.py — реестр моделей"),
        ("src/training/splits.py", "src/training/splits.py — хронологическое разбиение"),
        ("src/training/metrics.py", "src/training/metrics.py — метрики качества"),
        ("src/training/trainer.py", "src/training/trainer.py — класс Trainer"),
        ("src/training/baselines_eval.py", "src/training/baselines_eval.py — оценка базовых моделей"),
        ("src/training/train_all.py", "src/training/train_all.py — оркестратор обучения"),
        ("src/forecasting/predictor.py", "src/forecasting/predictor.py — инференс"),
        ("src/ui/main_window.py", "src/ui/main_window.py — главное окно"),
        ("src/ui/theme.py", "src/ui/theme.py — стили"),
    ]
    for rel, caption in files_for_appendix:
        path = ROOT / rel
        if not path.exists():
            continue
        add_h3(doc, caption)
        text = path.read_text(encoding="utf-8")
        # Trim very long files: keep header docstring + signatures by limiting lines
        lines = text.splitlines()
        if len(lines) > 250:
            text = "\n".join(lines[:250]) + "\n\n# ... (продолжение опущено) ..."
        add_code(doc, text, caption=None)


# --------------------------------------------------------------------------- #
# Main assembly
# --------------------------------------------------------------------------- #
def build() -> Path:
    doc = Document()
    _setup_styles(doc)

    title_page(doc)
    _add_page_break(doc)

    task_page(doc)
    _add_page_break(doc)

    annotation(doc)
    _add_page_break(doc)

    abbreviations(doc)
    _add_page_break(doc)

    contents_page(doc)
    _add_page_break(doc)

    introduction(doc)
    _add_page_break(doc)

    chapter_1(doc)
    _add_page_break(doc)

    chapter_2(doc)
    _add_page_break(doc)

    chapter_3(doc)
    _add_page_break(doc)

    chapter_4(doc)
    _add_page_break(doc)

    conclusion(doc)
    _add_page_break(doc)

    references(doc)

    appendix_a(doc)
    appendix_b(doc)

    # add page numbers in footer (right aligned)
    for section in doc.sections:
        footer = section.footer
        p = footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        _add_page_number_field(p)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    out = build()
    print(f"OK: {out}  ({out.stat().st_size/1024:.1f} KB)")
