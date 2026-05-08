"""Build the diploma defense presentation by reusing the design of the
student's old .pptx as a template.

The old file lives at ``docs/diploma/template/old_presentation.pptx``.
We open it via ``python-pptx``, walk the existing slides, and replace
text content + pictures in place (positions/fonts of the original
shapes are preserved — only the data changes). The decorative blue
stripes / Energo University logo embedded in each slide are kept
untouched.

Output: ``docs/diploma/output/diploma_presentation.pptx``.

Usage::

    python -m docs.diploma.build_presentation
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.dml.color import RGBColor


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "diploma"
DIAGRAMS = DOCS / "diagrams"
SCREENSHOTS = DOCS / "screenshots"
ARTIFACTS = ROOT / "artifacts" / "reports"
TEMPLATE = DOCS / "template" / "old_presentation.pptx"
OUTPUT = DOCS / "output" / "diploma_presentation.pptx"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def replace_paragraph_text(paragraph, new_text: str) -> None:
    """Replace text of a paragraph but keep the formatting of its first run."""
    runs = list(paragraph.runs)
    if not runs:
        # no run yet — just append
        run = paragraph.add_run()
        run.text = new_text
        return
    # keep the first run's formatting, drop the rest
    runs[0].text = new_text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def set_text_lines(text_frame, lines: list[str]) -> None:
    """Replace the contents of a text_frame with the given paragraphs.

    Preserves the formatting of the first paragraph/run; clones it for
    each line.
    """
    paragraphs = list(text_frame.paragraphs)
    if not paragraphs:
        return
    first = paragraphs[0]

    # Remove all paragraphs except the first
    p_elem = first._p
    parent = p_elem.getparent()
    for p in paragraphs[1:]:
        parent.remove(p._p)

    # Set the first line into the first paragraph
    replace_paragraph_text(first, lines[0])

    # Add each subsequent line as a clone of the first paragraph
    last_p = first._p
    for line in lines[1:]:
        new_p = copy.deepcopy(first._p)
        # clear text of the cloned paragraph and put the new text in its first run
        for r in list(new_p.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}r")):
            new_p.remove(r)
        # Re-create a run by deep-copying first run from the original
        from lxml import etree
        ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        # Find original run from first paragraph (after replace_paragraph_text it has 1 run)
        orig_run = first._p.find(ns + "r")
        if orig_run is not None:
            run_clone = copy.deepcopy(orig_run)
            t_elem = run_clone.find(ns + "t")
            if t_elem is not None:
                t_elem.text = line
            new_p.append(run_clone)
        parent.insert(parent.index(last_p) + 1, new_p)
        last_p = new_p


def replace_picture(slide, shape, new_image_path: Path) -> None:
    """Delete the given picture shape and insert ``new_image_path`` at the
    same position/size. Returns the new picture shape."""
    left, top, width, height = shape.left, shape.top, shape.width, shape.height
    # remove old picture
    sp = shape._element
    sp.getparent().remove(sp)
    # add new picture
    return slide.shapes.add_picture(
        str(new_image_path), left, top, width=width, height=height
    )


def find_shape_by_name(slide, name: str):
    for shp in slide.shapes:
        if shp.name == name:
            return shp
    return None


def find_text_shapes(slide):
    """Return shapes that contain non-empty text, in document order."""
    out = []
    for shp in slide.shapes:
        if shp.has_text_frame and shp.text_frame.text.strip():
            out.append(shp)
    return out


def find_picture_shapes(slide):
    return [s for s in slide.shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]


def find_table_shape(slide):
    for shp in slide.shapes:
        if shp.has_table:
            return shp
    return None


def fmt(x, n=2):
    if x is None:
        return "—"
    try:
        return f"{float(x):.{n}f}"
    except Exception:
        return "—"


def load_summary():
    f = ARTIFACTS / "training_summary_DE.json"
    if not f.exists():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# slide editors — one per slide of the original deck
# --------------------------------------------------------------------------- #
def edit_slide_2_title(slide) -> None:
    """Slide 2 — university header + topic + author + supervisor."""
    shapes = list(slide.shapes)
    # shapes[0] = university header (keep as is — only fix small typos in old text)
    set_text_lines(
        shapes[0].text_frame,
        [
            "Министерство науки и высшего образования Республики Казахстан",
            "Некоммерческое АО «Energo University after Gumarbek Daukeyev»",
            "Институт автоматизации и информационных технологий",
            "Кафедра «Информационные системы»",
        ],
    )
    # shapes[1] = topic
    set_text_lines(
        shapes[1].text_frame,
        [
            "Дипломный проект на тему:",
            "«Разработка системы прогнозирования потребления "
            "электроэнергии с использованием искусственных "
            "нейронных сетей»",
        ],
    )
    # shapes[3] = author block
    set_text_lines(
        shapes[3].text_frame,
        [
            "Выполнил: ст. гр. ИС-23-2б",
            "Рамазанұлы Нұржан",
            "Образовательная программа: 6B06103",
        ],
    )
    # shapes[4] = supervisor
    set_text_lines(
        shapes[4].text_frame,
        [
            "Научный руководитель:",
            "ст. преподаватель Купарова А.Т.",
        ],
    )


def edit_slide_3_relevance(slide) -> None:
    """Slide 3 — relevance."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Актуальность проекта"])
    set_text_lines(
        shapes[1].text_frame,
        [
            "\tКраткосрочный почасовой прогноз нагрузки (STLF, 24 ч) "
            "используется операторами рынка электроэнергии для планирования "
            "генерации и снижения издержек балансирования.",
            "\tКлассические методы (ARIMA, Holt–Winters) плохо ловят "
            "нелинейные суточно-недельные паттерны и реакцию на погоду; "
            "современные нейросети (LSTM, GRU, Transformer) дают более "
            "точный прогноз.",
            "\tАктуальность работы — реализовать такую систему с честной "
            "валидацией, без утечек данных и с GUI для конечного пользователя.",
        ],
    )
    # Slightly reduce body font so 3 paragraphs fit comfortably
    for p in shapes[1].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(22)


def edit_slide_4_goal(slide) -> None:
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Цель проекта"])
    set_text_lines(
        shapes[1].text_frame,
        [
            "\tРазработать программную систему почасового прогнозирования "
            "потребления электроэнергии на горизонт 24 часа на основе "
            "глубоких нейронных сетей (LSTM, GRU, Transformer) с честной "
            "валидацией, сравнением с базовыми моделями и десктопным "
            "графическим интерфейсом для конечного пользователя.",
        ],
    )


def edit_slide_5_tasks(slide) -> None:
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Задачи"])
    # Note: the original text frame uses an auto-numbered list, so we do NOT
    # add manual "1.", "2." prefixes here.
    set_text_lines(
        shapes[1].text_frame,
        [
            "проанализировать существующие подходы к STLF",
            "подготовить данные ENTSO-E (Германия, 2019–2025)",
            "сформировать признаки: лаги, циклическое время, праздники, погода",
            "реализовать модели LSTM, GRU, Transformer и baseline",
            "обучить и оценить на честном сплите 70/15/15",
            "разработать GUI на PySide6 (7 страниц)",
            "подготовить пояснительную записку и презентацию",
        ],
    )
    # Tighten font so 7 items fit
    for p in shapes[1].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(22)


def edit_slide_6_overview(slide) -> None:
    """Slide 6 — three rounded boxes."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Обзор предметной области"])
    set_text_lines(
        shapes[1].text_frame,
        [
            "Потребление электроэнергии — это временной ряд,",
            "зависящий от множества факторов:",
            "• час суток (день / ночь)",
            "• день недели (рабочий / выходной)",
            "• сезонность (зима / лето)",
            "• температура и погодные условия",
            "• государственные праздники",
        ],
    )
    set_text_lines(
        shapes[2].text_frame,
        [
            "Зачем нужен прогноз?",
            "Точный прогноз позволяет:",
            "• планировать выработку",
            "• снижать риск перегрузок",
            "• уменьшать издержки балансирования",
            "• повышать стабильность ЕЭС",
        ],
    )
    set_text_lines(
        shapes[3].text_frame,
        [
            "Особенности задачи",
            "STLF сложно из-за:",
            "• нелинейных зависимостей",
            "• суточной и недельной сезонности",
            "• резких скачков нагрузки",
            "• влияния погоды и праздников",
        ],
    )


def edit_slide_7_tech(slide) -> None:
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Использованные технологии"])
    set_text_lines(
        shapes[1].text_frame,
        [
            "Язык и среда",
            "• Python 3.12",
            "• PyCharm / VS Code",
        ],
    )
    set_text_lines(
        shapes[2].text_frame,
        [
            "Данные и признаки",
            "• pandas, NumPy",
            "• python-holidays",
            "• Open-Meteo Archive API",
        ],
    )
    set_text_lines(
        shapes[3].text_frame,
        [
            "Модели",
            "• TensorFlow / Keras",
            "• scikit-learn (метрики, scaler)",
        ],
    )
    set_text_lines(
        shapes[4].text_frame,
        [
            "Интерфейс и графика",
            "• PySide6 (Qt)",
            "• matplotlib",
        ],
    )
    set_text_lines(
        shapes[5].text_frame,
        [
            "Артефакты и UML",
            "• joblib (.pkl), Keras (.keras)",
            "• Graphviz (UML, архитектура)",
        ],
    )


def edit_slide_8_project(slide) -> None:
    """Slide 8 — project part with module diagram."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Проектная часть"])
    set_text_lines(
        shapes[1].text_frame,
        [
            "Система состоит из модулей:",
            "• data — загрузка CSV, признаки, погода",
            "• models — LSTM, GRU, Transformer, baselines",
            "• training — splits, обучение, метрики",
            "• forecasting — predictor (one-shot 24 ч)",
            "• ui — 7 страниц на PySide6",
            "• core — пути и конфигурация",
        ],
    )
    for p in shapes[1].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(22)
    # Replace the main picture with our component diagram. The original
    # second picture was a small caption strip — we just delete it so the
    # main diagram has the slide to itself.
    pics = find_picture_shapes(slide)
    if len(pics) >= 1:
        replace_picture(slide, pics[0], DIAGRAMS / "component_diagram.png")
    if len(pics) >= 2:
        sp = pics[1]._element
        sp.getparent().remove(sp)


def edit_slide_9_architecture(slide) -> None:
    """Slide 9 — was ER-diagram, repurpose to overall architecture."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Архитектура системы"])
    pics = find_picture_shapes(slide)
    if pics:
        replace_picture(slide, pics[0], DIAGRAMS / "architecture.png")


def edit_slide_10_uml(slide) -> None:
    shapes = list(slide.shapes)
    # Keep title short so it doesn't overlap the Energo University logo.
    set_text_lines(shapes[0].text_frame, ["UML-диаграмма (Use Case)"])
    pics = find_picture_shapes(slide)
    if pics:
        replace_picture(slide, pics[0], DIAGRAMS / "use_case.png")


def edit_slide_11_compare(slide) -> None:
    """Slide 11 — comparative analysis. Replace table with our row set."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Сравнительный анализ архитектур"])
    # Caption: keep short so it doesn't overlap the table.
    set_text_lines(
        shapes[2].text_frame,
        [
            "\tСопоставлены LSTM, GRU и Transformer; ниже их сильные и слабые стороны.",
        ],
    )
    for p in shapes[2].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(20)
    table_shape = find_table_shape(slide)
    if table_shape is None:
        return
    table = table_shape.table
    rows = [
        ("Архитектура", "Преимущества", "Недостатки"),
        ("LSTM", "Хорошо ловит долгосрочные зависимости",
         "Дольше обучается, чем GRU"),
        ("GRU",  "Меньше параметров, обучается быстрее",
         "Чуть хуже ловит дальние связи"),
        ("Transformer", "Параллельные attention-связи",
         "Требует больше данных"),
        ("Baseline", "Простой, без обучения",
         "Не ловит погоду и праздники"),
    ]
    n_rows = min(len(rows), len(table.rows))
    n_cols = min(3, len(table.columns))
    for i in range(n_rows):
        for j in range(n_cols):
            cell = table.cell(i, j)
            tf = cell.text_frame
            if tf.paragraphs:
                p = tf.paragraphs[0]
                replace_paragraph_text(p, rows[i][j])


def edit_slide_12_interface(slide) -> None:
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Интерфейс приложения"])
    pics = find_picture_shapes(slide)
    if len(pics) >= 1:
        replace_picture(slide, pics[0], SCREENSHOTS / "page_2_forecast.png")
    if len(pics) >= 2:
        replace_picture(slide, pics[1], SCREENSHOTS / "page_3_analytics.png")


def edit_slide_13_results(slide) -> None:
    """Slide 13 — model results: training history image + textual metrics."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Результаты обучения модели"])
    pics = find_picture_shapes(slide)
    img = ARTIFACTS / "training_history_lstm_DE.png"
    if not img.exists():
        img = ARTIFACTS / "training_history_DE.png"
    if pics and img.exists():
        replace_picture(slide, pics[0], img)


def edit_slide_14_metrics(slide) -> None:
    """Slide 14 — was 'Выводы'. Repurpose to a metrics summary
    (test MAE/RMSE/MAPE/R²) so the conclusions can move to a new slide."""
    shapes = list(slide.shapes)
    set_text_lines(shapes[0].text_frame, ["Метрики на тестовой выборке"])

    summary = load_summary()
    if not summary:
        set_text_lines(
            shapes[2].text_frame,
            [
                "Файл artifacts/reports/training_summary_DE.json не найден —",
                "запустите python -m src.training.train_all "
                "--epochs 30 --models lstm,gru,transformer и пересоберите презентацию.",
            ],
        )
        return

    lines = []
    for m in summary.get("models", []):
        tm = m.get("test_metrics", {})
        lines.append(
            f"{m['name'].upper():<12}  "
            f"MAE={fmt(tm.get('mae'),0)}  "
            f"RMSE={fmt(tm.get('rmse'),0)}  "
            f"MAPE={fmt(tm.get('mape'),2)}%  "
            f"R²={fmt(tm.get('r2'),3)}"
        )

    lines.append("")
    lines.append("Базовые модели (baseline):")
    for b in summary.get("baselines", []):
        bm = b.get("metrics", {})
        lines.append(
            f"{b['name']:<22}  "
            f"MAE={fmt(bm.get('mae'),0)}  "
            f"MAPE={fmt(bm.get('mape'),2)}%  "
            f"R²={fmt(bm.get('r2'),3)}"
        )

    set_text_lines(shapes[2].text_frame, lines or ["—"])
    # Make font monospaced-friendly: smaller size for the table-ish text
    for p in shapes[2].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(16)
            r.font.name = "Consolas"


def add_conclusion_slide(prs) -> None:
    """Insert a 'Выводы' slide just before the final 'СПАСИБО' slide.

    We do this by deep-copying the original 'Выводы' slide structure (slide 14
    of the template) so the design (logo, blue stripes) is preserved.
    The copy is placed right after slide 14 and before the last slide.
    """
    template_slide = prs.slides[13]  # 0-indexed: slide 14 in the deck
    last_slide = prs.slides[-1]      # СПАСИБО

    # Copy XML of the template slide
    new_slide_xml = copy.deepcopy(template_slide._element)
    # Make a new slide using the same layout, then swap its xml
    new_slide = prs.slides.add_slide(template_slide.slide_layout)
    # Replace the new slide's spTree contents with the cloned ones
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    p_ns = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    new_sp_tree = new_slide._element.find(f"{p_ns}cSld/{p_ns}spTree")
    old_sp_tree = new_slide_xml.find(f"{p_ns}cSld/{p_ns}spTree")
    # Remove all children of new_sp_tree except <nvGrpSpPr>, <grpSpPr> (first 2)
    children = list(new_sp_tree)
    for c in children[2:]:
        new_sp_tree.remove(c)
    # Append cloned children (skip first 2 which are nvGrpSpPr/grpSpPr)
    cloned_children = list(old_sp_tree)
    for c in cloned_children[2:]:
        new_sp_tree.append(copy.deepcopy(c))

    # Now `new_slide` is at the end. Move it to be just before the last slide.
    sldIdLst = prs.slides._sldIdLst
    sldIds = list(sldIdLst)
    new_id = sldIds[-1]                         # the slide we just added
    last_orig = sldIds[-2]                      # СПАСИБО (now penultimate after add)
    sldIdLst.remove(new_id)
    sldIdLst.insert(list(sldIdLst).index(last_orig), new_id)

    # Find the slide we just inserted in prs.slides and edit its content
    inserted = prs.slides[-2]
    shapes = list(inserted.shapes)
    set_text_lines(shapes[0].text_frame, ["Выводы"])
    if len(shapes) >= 3:
        set_text_lines(
            shapes[2].text_frame,
            [
                "• Реализована система STLF на нейросетях LSTM / GRU / Transformer.",
                "• Использован честный chronological-сплит 70/15/15 без утечек данных.",
                "• Учтены циклические признаки времени, праздники и (опционально) погода.",
                "• Лучшая модель превосходит baseline по основным метрикам (MAE, MAPE, R²).",
                "• Разработан GUI на PySide6 (7 страниц), пригодный для конечного пользователя.",
                "• Подготовлены пояснительная записка и презентация к защите.",
            ],
        )


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def build() -> Path:
    if not TEMPLATE.exists():
        raise FileNotFoundError(
            f"Старая презентация-шаблон не найдена: {TEMPLATE}\n"
            f"Положите старый .pptx сюда и запустите снова."
        )

    prs = Presentation(str(TEMPLATE))

    editors = [
        None,                  # slide 1 — title (logo only) — keep
        edit_slide_2_title,
        edit_slide_3_relevance,
        edit_slide_4_goal,
        edit_slide_5_tasks,
        edit_slide_6_overview,
        edit_slide_7_tech,
        edit_slide_8_project,
        edit_slide_9_architecture,
        edit_slide_10_uml,
        edit_slide_11_compare,
        edit_slide_12_interface,
        edit_slide_13_results,
        edit_slide_14_metrics,
        None,                  # slide 15 — Спасибо за внимание — keep
    ]
    for i, ed in enumerate(editors):
        if ed is not None:
            try:
                ed(prs.slides[i])
            except Exception as exc:
                print(f"  ! slide {i+1}: {exc}")

    # Insert a Выводы slide just before the final 'СПАСИБО'
    try:
        add_conclusion_slide(prs)
    except Exception as exc:
        print(f"  ! conclusion slide: {exc}")

    prs.save(str(OUTPUT))
    size_kb = OUTPUT.stat().st_size / 1024
    print(f"OK: {OUTPUT}  ({size_kb:.1f} KB, {len(prs.slides)} slides)")
    return OUTPUT


if __name__ == "__main__":
    build()
