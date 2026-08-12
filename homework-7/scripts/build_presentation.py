"""Builds docs/presentation.pptx / .pdf (English) and docs/presentation-ua.pptx /
.pdf (Ukrainian) from two parallel slide lists sharing one renderer, so all
four files never drift apart visually. Modern SaaS/investor-pitch visual
style (dark background, single accent color, flat geometric shapes) — no
theming beyond that, per the assignment's "presentation summarizing your
capstone" requirement for the Droids Final Project microservices extension (Homework 7).

Run: .venv/bin/python scripts/build_presentation.py
"""

from __future__ import annotations

from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"

# Flat, modern palette: near-black slate background, one electric-blue accent,
# a secondary violet for the rule-engine/"new agent" callouts, white/gray text.
BG = (10, 14, 23)
SURFACE = (18, 23, 36)
ACCENT = (91, 141, 239)
ACCENT_2 = (139, 92, 246)
GOOD = (52, 211, 153)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
LINE = (51, 65, 85)

# Each slide: title, optional kicker (small uppercase label above title),
# body = list of ("bullet"|"note"|"stat", text) tuples, or a "diagram" slide
# rendered by `add_diagram`/`draw_diagram` from the matching DIAGRAM_TEXT dict.
SLIDES_EN = [
    {
        "kind": "title",
        "kicker": "DROIDS FINAL PROJECT — MICROSERVICES EXTENSION",
        "title": "A Dynamic Pipeline Platform",
        "subtitle": "From a file-based batch job to a configurable, API-driven microservices system",
        "note": "Transaction Processing Pipeline — reengineered for speed, flexibility, and scale",
        "footer": "Pavlo Svyntsytskyi",
    },
    {
        "kind": "content",
        "kicker": "THE STARTING POINT",
        "title": "What we inherited",
        "body": [
            ("bullet", "A working pipeline — validation, fraud scoring, compliance — but wired together as files on disk"),
            ("bullet", "Every change to business logic meant a code change, a redeploy, a restart"),
            ("bullet", "One process, one language, one deployment unit — hard to scale, harder to extend"),
            ("note", "Solid foundations. The wrong shape for what comes next."),
        ],
    },
    {
        "kind": "content",
        "kicker": "THE PIVOT",
        "title": "What we're shipping",
        "body": [
            ("bullet", "Every pipeline stage is now an independent, horizontally-scalable microservice"),
            ("bullet", "A REST API gateway — transactions in, verdicts out, zero file I/O in the critical path"),
            ("bullet", "A configurable rule engine that changes business logic without touching code"),
            ("bullet", "One command deploys and demonstrates the entire system, end to end"),
        ],
    },
    {"kind": "diagram", "kicker": "HOW IT WORKS", "title": "Request flow, end to end"},
    {
        "kind": "content",
        "kicker": "NEW AGENT",
        "title": "A rule engine that ships as data",
        "accent": "accent2",
        "body": [
            ("bullet", "Business rules live in JSON, not Python — `config/rules.json`"),
            ("bullet", "Condition → action, evaluated against live pipeline context on every request"),
            ("bullet", "The rule engine runs as its own microservice, on equal footing with every other stage"),
            ("note", "Example: \"amount ≥ $50,000 → flag for secondary review\" — added by editing a file."),
        ],
    },
    {
        "kind": "content",
        "kicker": "DYNAMIC BY DESIGN",
        "title": "Reconfigure without redeploying",
        "accent": "accent2",
        "body": [
            ("bullet", "PUT /pipeline-spec hot-swaps the step order at runtime — no restart, no downtime"),
            ("bullet", "Reorder stages, disable a check, point a step at a new service — all through one JSON document"),
            ("bullet", "The gateway holds zero business logic — it only knows how to route and merge"),
            ("stat", "Proven live: disabling \"compliance\" via PUT /pipeline-spec moved outcome counts from 4 approved / 2 review / 2 rejected to 6 / 0 / 2 — instantly, no restart"),
        ],
    },
    {
        "kind": "content",
        "kicker": "API GATEWAY",
        "title": "One surface, four services",
        "body": [
            ("bullet", "POST /transactions — submit one transaction, get a verdict back"),
            ("bullet", "POST /pipeline/run — process a full batch through the current spec"),
            ("bullet", "GET /pipeline-spec / PUT /pipeline-spec — inspect and hot-swap configuration"),
            ("bullet", "GET /transactions/{id}, GET /summary — query results, same data the dashboard reads"),
        ],
    },
    {
        "kind": "content",
        "kicker": "PROOF, NOT PROMISES",
        "title": "Shipped and verified",
        "body": [
            ("stat", "130 automated tests · 100% coverage across pipeline, services, and gateway"),
            ("bullet", "Every microservice call tested network-free with httpx.MockTransport"),
            ("bullet", "demo.sh boots all five processes, runs a full batch, and tears down cleanly — one command"),
            ("bullet", "Coverage gate still blocks any push under 80%, unchanged from the original baseline"),
        ],
    },
    {
        "kind": "content",
        "kicker": "HOW WE BUILT IT",
        "title": "Right model for the job",
        "body": [
            ("bullet", "Architecture & specification — reasoning-heavy work, delegated to a frontier-tier model"),
            ("bullet", "Mechanical test scaffolding — delegated to a lightweight model, then reviewed"),
            ("bullet", "Core gateway & service implementation — hand-written for consistency with the existing codebase"),
            ("note", "Matching model tier to task complexity — not one model doing everything by default."),
        ],
    },
    {
        "kind": "final",
        "kicker": "WHAT'S NEXT",
        "title": "Built to scale.",
        "subtitle": "Built to change.",
        "note": "Full architecture, API reference, and setup: README.md · specification.md · HOWTORUN.md",
        "footer": "Pavlo Svyntsytskyi",
    },
]

SLIDES_UA = [
    {
        "kind": "title",
        "kicker": "DROIDS FINAL PROJECT — РОЗШИРЕННЯ МІКРОСЕРВІСІВ",
        "title": "Динамічна платформа конвеєра",
        "subtitle": "Від пакетної обробки файлів до конфігурованої, API-орієнтованої мікросервісної системи",
        "note": "Конвеєр обробки транзакцій — переосмислений заради швидкості, гнучкості та масштабованості",
        "footer": "Павло Свинцицький",
    },
    {
        "kind": "content",
        "kicker": "ВІДПРАВНА ТОЧКА",
        "title": "Що ми отримали у спадок",
        "body": [
            ("bullet", "Робочий конвеєр — валідація, фрод-скоринг, комплаєнс — але зшитий файлами на диску"),
            ("bullet", "Будь-яка зміна бізнес-логіки означала зміну коду, редеплой, перезапуск"),
            ("bullet", "Один процес, одна мова, один юніт деплою — важко масштабувати, ще важче розширювати"),
            ("note", "Міцний фундамент. Неправильна форма для того, що далі."),
        ],
    },
    {
        "kind": "content",
        "kicker": "ПОВОРОТ",
        "title": "Що ми постачаємо",
        "body": [
            ("bullet", "Кожен етап конвеєра — незалежний, горизонтально масштабований мікросервіс"),
            ("bullet", "REST API гейтвей — транзакції на вхід, вердикти на вихід, без файлового I/O у критичному шляху"),
            ("bullet", "Конфігурований двигун правил, що змінює бізнес-логіку без зміни коду"),
            ("bullet", "Одна команда розгортає і демонструє всю систему, від і до"),
        ],
    },
    {"kind": "diagram", "kicker": "ЯК ЦЕ ПРАЦЮЄ", "title": "Шлях запиту, від і до"},
    {
        "kind": "content",
        "kicker": "НОВИЙ АГЕНТ",
        "title": "Двигун правил, що постачається як дані",
        "accent": "accent2",
        "body": [
            ("bullet", "Бізнес-правила живуть у JSON, не в Python — `config/rules.json`"),
            ("bullet", "Умова → дія, обчислюється проти живого контексту конвеєра на кожен запит"),
            ("bullet", "Двигун правил працює як окремий мікросервіс, на рівних з будь-яким іншим етапом"),
            ("note", "Приклад: «сума ≥ $50,000 → позначити для додаткової перевірки» — додається редагуванням файлу."),
        ],
    },
    {
        "kind": "content",
        "kicker": "ДИНАМІЧНО ЗА ДИЗАЙНОМ",
        "title": "Переконфігуруй без редеплою",
        "accent": "accent2",
        "body": [
            ("bullet", "PUT /pipeline-spec гаряче замінює порядок етапів у реальному часі — без перезапуску, без даунтайму"),
            ("bullet", "Змінюй порядок етапів, вимикай перевірку, перенаправляй крок на інший сервіс — усе через один JSON-документ"),
            ("bullet", "Гейтвей не містить жодної бізнес-логіки — лише маршрутизація та злиття даних"),
            ("stat", "Доведено на практиці: вимкнення кроку \"compliance\" через PUT /pipeline-spec змінило результат з 4 approved / 2 review / 2 rejected на 6 / 0 / 2 — миттєво, без перезапуску"),
        ],
    },
    {
        "kind": "content",
        "kicker": "API ГЕЙТВЕЙ",
        "title": "Один інтерфейс, чотири сервіси",
        "body": [
            ("bullet", "POST /transactions — надішли одну транзакцію, отримай вердикт"),
            ("bullet", "POST /pipeline/run — обробити повний батч через поточну специфікацію"),
            ("bullet", "GET /pipeline-spec / PUT /pipeline-spec — перевірити та гаряче замінити конфігурацію"),
            ("bullet", "GET /transactions/{id}, GET /summary — запит результатів, ті самі дані, що читає дашборд"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ДОКАЗИ, НЕ ОБІЦЯНКИ",
        "title": "Постачено та перевірено",
        "body": [
            ("stat", "130 автоматизованих тестів · 100% покриття pipeline, services та gateway"),
            ("bullet", "Кожен викликмікросервісу протестований без мережі через httpx.MockTransport"),
            ("bullet", "demo.sh піднімає всі п'ять процесів, прогонає повний батч і коректно завершується — одна команда"),
            ("bullet", "Coverage gate досі блокує push нижче 80% — без змін від оригінального baseline"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ЯК МИ ЦЕ ЗБУДУВАЛИ",
        "title": "Правильна модель для завдання",
        "body": [
            ("bullet", "Архітектура та специфікація — робота, що вимагає міркувань, делегована моделі топ-рівня"),
            ("bullet", "Механічний каркас тестів — делеговано легкій моделі, потім перевірено вручну"),
            ("bullet", "Основна реалізація gateway та сервісів — написана вручну для узгодженості з існуючим кодом"),
            ("note", "Модель обирається під складність задачі — а не одна модель робить усе за замовчуванням."),
        ],
    },
    {
        "kind": "final",
        "kicker": "ЩО ДАЛІ",
        "title": "Створено для масштабу.",
        "subtitle": "Створено для змін.",
        "note": "Повна архітектура, API-довідник і налаштування: README.md · specification.md · HOWTORUN.md",
        "footer": "Павло Свинцицький",
    },
]

# Text shown inside the architecture-diagram slide. File/endpoint paths are
# left untranslated (they're literal identifiers, not prose); everything else
# is localized. `services` is (name, port, is_accent) — is_accent marks the
# rule-engine box so it renders in the violet "new agent" accent color.
DIAGRAM_TEXT_EN = {
    "client_title": "CLIENT",
    "client_sub": "POST /transactions",
    "gateway_title": "GATEWAY",
    "gateway_sub": ":8080 · routing only",
    "services": [
        ("VALIDATOR", ":8001", False),
        ("FRAUD DETECTOR", ":8002", False),
        ("COMPLIANCE", ":8003", False),
        ("RULE ENGINE", ":8004", True),
    ],
    "service_sub": "POST /process",
    "config_label": "config/pipeline-spec.json",
    "results_title": "shared/results/",
    "results_sub": "same shape as HW6",
}

DIAGRAM_TEXT_UA = {
    "client_title": "КЛІЄНТ",
    "client_sub": "POST /transactions",
    "gateway_title": "ГЕЙТВЕЙ",
    "gateway_sub": ":8080 · лише маршрутизація",
    "services": [
        ("ВАЛІДАТОР", ":8001", False),
        ("ФРОД-ДЕТЕКТОР", ":8002", False),
        ("КОМПЛАЄНС", ":8003", False),
        ("ДВИГУН ПРАВИЛ", ":8004", True),
    ],
    "service_sub": "POST /process",
    "config_label": "config/pipeline-spec.json",
    "results_title": "shared/results/",
    "results_sub": "той самий формат, що й HW6",
}


def build_pptx(slides: list[dict], diagram_text: dict, filename: str) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.enum.shapes import MSO_SHAPE

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def rgb(color):
        return RGBColor(*color)

    def add_bg(slide, color=BG):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = rgb(color)
        bg.line.fill.background()
        bg.shadow.inherit = False
        return bg

    def add_accent_bar(slide, color=ACCENT):
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.12), prs.slide_height)
        bar.fill.solid()
        bar.fill.fore_color.rgb = rgb(color)
        bar.line.fill.background()
        bar.shadow.inherit = False

    def add_text(slide, left, top, width, height, text, size, color, bold=False, align=PP_ALIGN.LEFT, font="Arial"):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
        run.font.name = font
        return box

    def add_kicker(slide, text, color=ACCENT):
        add_text(slide, Inches(0.9), Inches(0.55), Inches(10), Inches(0.4), text, 13, color, bold=True)

    def add_shape(slide, shape_type, left, top, width, height, color, line_color=None, line_pt=0):
        sh = slide.shapes.add_shape(shape_type, left, top, width, height)
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(color)
        if line_color:
            sh.line.color.rgb = rgb(line_color)
            sh.line.width = Pt(line_pt or 1)
        else:
            sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def add_connector(slide, x1, y1, x2, y2, color=LINE):
        conn = slide.shapes.add_connector(1, x1, y1, x2, y2)
        conn.line.color.rgb = rgb(color)
        conn.line.width = Pt(1.5)
        return conn

    def add_diagram(slide):
        t = diagram_text
        # source doc box (left)
        src_w, src_h = Inches(1.7), Inches(0.9)
        src_x, src_y = Inches(0.8), Inches(3.3)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, src_x, src_y, src_w, src_h, SURFACE, LINE, 1)
        add_text(slide, src_x + Inches(0.1), src_y + Inches(0.15), src_w - Inches(0.2), Inches(0.3), t["client_title"], 12, GRAY, bold=True)
        add_text(slide, src_x + Inches(0.1), src_y + Inches(0.45), src_w - Inches(0.2), Inches(0.4), t["client_sub"], 13, WHITE)

        # gateway box (center)
        gw_w, gw_h = Inches(2.3), Inches(1.3)
        gw_x, gw_y = Inches(3.3), Inches(2.95)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, gw_x, gw_y, gw_w, gw_h, ACCENT, None)
        add_text(slide, gw_x + Inches(0.15), gw_y + Inches(0.2), gw_w - Inches(0.3), Inches(0.4), t["gateway_title"], 16, WHITE, bold=True)
        add_text(slide, gw_x + Inches(0.15), gw_y + Inches(0.65), gw_w - Inches(0.3), Inches(0.5), t["gateway_sub"], 12, (223, 230, 245))

        add_connector(slide, src_x + src_w, src_y + src_h / 2, gw_x, gw_y + gw_h / 2, ACCENT)

        # four service boxes (right, stacked)
        svc_w, svc_h, gap = Inches(3.0), Inches(0.82), Inches(0.18)
        svc_x = Inches(8.3)
        start_y = Inches(1.55)
        for i, (name, port, is_accent) in enumerate(t["services"]):
            y = start_y + i * (svc_h + gap)
            color = ACCENT_2 if is_accent else SURFACE
            line_color = None if is_accent else LINE
            add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, svc_x, y, svc_w, svc_h, color, line_color, 1)
            add_text(slide, svc_x + Inches(0.15), y + Inches(0.1), svc_w - Inches(1.1), Inches(0.35), name, 14, WHITE, bold=True)
            add_text(slide, svc_x + Inches(0.15), y + Inches(0.46), svc_w - Inches(1.1), Inches(0.3), t["service_sub"], 11, GRAY)
            add_text(slide, svc_x + svc_w - Inches(0.95), y + Inches(0.24), Inches(0.85), Inches(0.35), port, 12, ACCENT if color == SURFACE else (223, 230, 245), align=PP_ALIGN.RIGHT)
            mid_gw_y = gw_y + gw_h / 2
            add_connector(slide, gw_x + gw_w, mid_gw_y, svc_x, y + svc_h / 2, color if color != SURFACE else LINE)

        # config spec note under the gateway
        cfg_w, cfg_h = Inches(2.3), Inches(0.55)
        cfg_x, cfg_y = gw_x, gw_y + gw_h + Inches(0.35)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, cfg_x, cfg_y, cfg_w, cfg_h, SURFACE, ACCENT_2, 1)
        add_text(slide, cfg_x + Inches(0.15), cfg_y + Inches(0.08), cfg_w - Inches(0.3), Inches(0.4), t["config_label"], 11, ACCENT_2, bold=True)
        add_connector(slide, gw_x + gw_w / 2, gw_y + gw_h, cfg_x + cfg_w / 2, cfg_y, ACCENT_2)

        # results note
        res_w, res_h = Inches(1.9), Inches(0.7)
        res_x, res_y = src_x, gw_y - Inches(1.05)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, res_x, res_y, res_w, res_h, SURFACE, GOOD, 1)
        add_text(slide, res_x + Inches(0.1), res_y + Inches(0.1), res_w - Inches(0.2), Inches(0.3), t["results_title"], 12, GOOD, bold=True)
        add_text(slide, res_x + Inches(0.1), res_y + Inches(0.4), res_w - Inches(0.2), Inches(0.3), t["results_sub"], 10, GRAY)
        add_connector(slide, gw_x, gw_y + gw_h * 0.25, res_x + res_w, res_y + res_h / 2, GOOD)

    for slide_data in slides:
        slide = prs.slides.add_slide(blank)
        add_bg(slide)
        add_accent_bar(slide, ACCENT_2 if slide_data.get("accent") == "accent2" else ACCENT)
        kind = slide_data["kind"]

        if kind == "title":
            add_text(slide, Inches(0.9), Inches(2.3), Inches(11), Inches(0.5), slide_data["kicker"], 14, ACCENT, bold=True)
            add_text(slide, Inches(0.9), Inches(2.8), Inches(11.3), Inches(1.4), slide_data["title"], 46, WHITE, bold=True)
            add_text(slide, Inches(0.9), Inches(3.75), Inches(11.3), Inches(0.9), slide_data["subtitle"], 22, GRAY)
            add_text(slide, Inches(0.9), Inches(5.4), Inches(11.3), Inches(0.5), slide_data["note"], 14, GRAY)
            add_text(slide, Inches(0.9), Inches(6.6), Inches(11.3), Inches(0.5), slide_data["footer"], 13, WHITE, bold=True)

        elif kind == "final":
            add_text(slide, Inches(0.9), Inches(2.4), Inches(11), Inches(0.5), slide_data["kicker"], 14, ACCENT, bold=True)
            add_text(slide, Inches(0.9), Inches(2.9), Inches(11.3), Inches(1.1), slide_data["title"], 44, WHITE, bold=True)
            add_text(slide, Inches(0.9), Inches(3.75), Inches(11.3), Inches(1.1), slide_data["subtitle"], 44, ACCENT, bold=True)
            add_text(slide, Inches(0.9), Inches(5.3), Inches(11.3), Inches(0.6), slide_data["note"], 15, GRAY)
            add_text(slide, Inches(0.9), Inches(6.6), Inches(11.3), Inches(0.5), slide_data["footer"], 13, WHITE, bold=True)

        elif kind == "diagram":
            add_kicker(slide, slide_data["kicker"])
            add_text(slide, Inches(0.9), Inches(0.95), Inches(11), Inches(0.7), slide_data["title"], 30, WHITE, bold=True)
            add_diagram(slide)

        else:  # content
            add_kicker(slide, slide_data["kicker"], ACCENT_2 if slide_data.get("accent") == "accent2" else ACCENT)
            add_text(slide, Inches(0.9), Inches(0.95), Inches(11), Inches(0.7), slide_data["title"], 30, WHITE, bold=True)
            box = slide.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11), Inches(4.2))
            tf = box.text_frame
            tf.word_wrap = True
            for i, (row_kind, text) in enumerate(slide_data["body"]):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.space_after = Pt(16 if row_kind in ("bullet", "stat") else 8)
                run = p.add_run()
                if row_kind == "bullet":
                    run.text = "―  " + text
                    run.font.size = Pt(19)
                    run.font.bold = False
                    run.font.color.rgb = rgb(WHITE)
                elif row_kind == "stat":
                    run.text = text
                    run.font.size = Pt(24)
                    run.font.bold = True
                    run.font.color.rgb = rgb(GOOD)
                else:
                    run.text = text
                    run.font.size = Pt(15)
                    run.font.bold = False
                    run.font.color.rgb = rgb(GRAY)
                run.font.name = "Arial"

    out_path = DOCS_DIR / filename
    prs.save(out_path)
    return out_path


def build_pdf(slides: list[dict], diagram_text: dict, filename: str) -> Path:
    import re

    from fpdf import FPDF

    emoji_pattern = re.compile("[\U0001F000-\U0001FFFF☀-➿︎️‍]+")

    def clean(text: str) -> str:
        return re.sub(r"\s+", " ", emoji_pattern.sub("", text)).strip()

    pdf = FPDF(orientation="L", unit="mm", format=(107, 190))  # 16:9-ish slide
    # A real embedded TTF Arial (not the core Helvetica) covers Cyrillic, so
    # this renders both the English and Ukrainian slide lists correctly.
    pdf.add_font("Arial", "", "/System/Library/Fonts/Supplemental/Arial.ttf")
    pdf.add_font("Arial", "B", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    pdf.set_auto_page_break(False)

    PAGE_W, PAGE_H = 190, 107

    def bg(color=BG):
        pdf.set_fill_color(*color)
        pdf.rect(0, 0, PAGE_W, PAGE_H, style="F")

    def accent_bar(color=ACCENT):
        pdf.set_fill_color(*color)
        pdf.rect(0, 0, 2.2, PAGE_H, style="F")

    def kicker(text, color=ACCENT, y=9):
        pdf.set_xy(9, y)
        pdf.set_font("Arial", "B", 10)
        pdf.set_text_color(*color)
        pdf.cell(0, 5, clean(text))

    def title(text, size=20, y=15, color=WHITE):
        pdf.set_xy(9, y)
        pdf.set_font("Arial", "B", size)
        pdf.set_text_color(*color)
        pdf.multi_cell(172, size * 0.42, clean(text), align="L")

    def rrect(x, y, w, h, color, line_color=None, radius=2.2):
        pdf.set_fill_color(*color)
        if line_color:
            pdf.set_draw_color(*line_color)
            pdf.set_line_width(0.35)
            pdf.rect(x, y, w, h, style="FD", round_corners=True, corner_radius=radius)
        else:
            pdf.rect(x, y, w, h, style="F", round_corners=True, corner_radius=radius)

    def line(x1, y1, x2, y2, color=LINE, width=0.4):
        pdf.set_draw_color(*color)
        pdf.set_line_width(width)
        pdf.line(x1, y1, x2, y2)

    def label(x, y, w, text, size=8, color=GRAY, bold=False, align="L"):
        pdf.set_xy(x, y)
        pdf.set_font("Arial", "B" if bold else "", size)
        pdf.set_text_color(*color)
        pdf.cell(w, size * 0.42 + 1, clean(text), align=align)

    def draw_diagram():
        t = diagram_text
        # client box
        cx, cy, cw, ch = 9, 62, 30, 16
        rrect(cx, cy, cw, ch, SURFACE, LINE)
        label(cx + 2, cy + 3, cw - 4, t["client_title"], 8, GRAY, bold=True)
        label(cx + 2, cy + 8, cw - 4, t["client_sub"], 7.5, WHITE)

        # gateway box
        gx, gy, gw_, gh = 55, 58, 40, 22
        rrect(gx, gy, gw_, gh, ACCENT)
        label(gx + 3, gy + 4, gw_ - 6, t["gateway_title"], 11, WHITE, bold=True)
        label(gx + 3, gy + 12, gw_ - 6, t["gateway_sub"], 7.5, (223, 230, 245))
        line(cx + cw, cy + ch / 2, gx, gy + gh / 2, ACCENT, 0.6)

        # service boxes
        sx, sw, sh, gap = 143, 42, 12.5, 3.2
        start_y = 15
        for i, (name, port, is_accent) in enumerate(t["services"]):
            y = start_y + i * (sh + gap)
            rrect(sx, y, sw, sh, ACCENT_2 if is_accent else SURFACE, None if is_accent else LINE)
            label(sx + 2, y + 1.5, sw - 12, name, 8.5, WHITE, bold=True)
            label(sx + 2, y + 7, sw - 4, t["service_sub"], 7, GRAY if not is_accent else (223, 230, 245))
            label(sx + sw - 11, y + 1.5, 10, port, 7.5, ACCENT if not is_accent else WHITE, bold=True, align="R")
            line(gx + gw_, gy + gh / 2, sx, y + sh / 2, ACCENT_2 if is_accent else LINE, 0.4)

        # config spec note
        cfx, cfy, cfw, cfh = gx, gy + gh + 5, gw_, 10
        rrect(cfx, cfy, cfw, cfh, SURFACE, ACCENT_2)
        label(cfx + 2, cfy + 3, cfw - 4, t["config_label"], 7, ACCENT_2, bold=True)
        line(gx + gw_ / 2, gy + gh, cfx + cfw / 2, cfy, ACCENT_2, 0.5)

        # results note
        rx, ry, rw, rh = cx, gy - 18, 30, 13
        rrect(rx, ry, rw, rh, SURFACE, GOOD)
        label(rx + 2, ry + 2, rw - 4, t["results_title"], 7.5, GOOD, bold=True)
        label(rx + 2, ry + 7, rw - 4, t["results_sub"], 6.5, GRAY)
        line(gx, gy + gh * 0.25, rx + rw, ry + rh / 2, GOOD, 0.4)

    def body_lines(rows, start_y=32):
        y = start_y
        for kind, text in rows:
            text = clean(text)
            pdf.set_xy(11, y)
            if kind == "bullet":
                pdf.set_font("Arial", "", 11.5)
                pdf.set_text_color(*WHITE)
                content = "―  " + text
                line_h = 6.2
                n_lines = len(pdf.multi_cell(170, line_h, content, dry_run=True, output="LINES", align="L"))
                pdf.multi_cell(170, line_h, content, align="L")
                y += n_lines * line_h + 2.5
            elif kind == "stat":
                pdf.set_font("Arial", "B", 15)
                pdf.set_text_color(*GOOD)
                n_lines = len(pdf.multi_cell(170, 7, text, dry_run=True, output="LINES", align="L"))
                pdf.multi_cell(170, 7, text, align="L")
                y += n_lines * 7 + 3
            else:
                pdf.set_font("Arial", "", 9)
                pdf.set_text_color(*GRAY)
                line_h = 5
                n_lines = len(pdf.multi_cell(170, line_h, text, dry_run=True, output="LINES", align="L"))
                pdf.multi_cell(170, line_h, text, align="L")
                y += n_lines * line_h + 1.5

    for slide_data in slides:
        pdf.add_page()
        kind = slide_data["kind"]
        bg()
        accent_bar(ACCENT_2 if slide_data.get("accent") == "accent2" else ACCENT)

        if kind == "title":
            kicker(slide_data["kicker"], y=32)
            pdf.set_xy(9, 39)
            pdf.set_font("Arial", "B", 30)
            pdf.set_text_color(*WHITE)
            title_line_h = 12
            n_title_lines = len(pdf.multi_cell(172, title_line_h, clean(slide_data["title"]), dry_run=True, output="LINES", align="L"))
            pdf.multi_cell(172, title_line_h, clean(slide_data["title"]), align="L")
            subtitle_y = 39 + n_title_lines * title_line_h + 6
            pdf.set_xy(9, subtitle_y)
            pdf.set_font("Arial", "", 13)
            pdf.set_text_color(*GRAY)
            subtitle_line_h = 6.5
            n_subtitle_lines = len(pdf.multi_cell(172, subtitle_line_h, clean(slide_data["subtitle"]), dry_run=True, output="LINES", align="L"))
            pdf.multi_cell(172, subtitle_line_h, clean(slide_data["subtitle"]), align="L")
            note_y = min(subtitle_y + n_subtitle_lines * subtitle_line_h + 6, 84)
            label(9, note_y, 172, slide_data["note"], 8.5, GRAY)
            label(9, max(note_y + 12, 92), 172, slide_data["footer"], 9, WHITE, bold=True)

        elif kind == "final":
            kicker(slide_data["kicker"], y=30)
            pdf.set_xy(9, 37)
            pdf.set_font("Arial", "B", 26)
            pdf.set_text_color(*WHITE)
            pdf.cell(0, 11, clean(slide_data["title"]))
            pdf.set_xy(9, 50)
            pdf.set_font("Arial", "B", 26)
            pdf.set_text_color(*ACCENT)
            pdf.cell(0, 11, clean(slide_data["subtitle"]))
            label(9, 68, 172, slide_data["note"], 9, GRAY)
            label(9, 92, 172, slide_data["footer"], 9, WHITE, bold=True)

        elif kind == "diagram":
            kicker(slide_data["kicker"])
            title(slide_data["title"], size=17)
            draw_diagram()

        else:
            kicker(slide_data["kicker"], ACCENT_2 if slide_data.get("accent") == "accent2" else ACCENT)
            title(slide_data["title"])
            body_lines(slide_data["body"])

    out_path = DOCS_DIR / filename
    pdf.output(str(out_path))
    return out_path


if __name__ == "__main__":
    paths = [
        build_pptx(SLIDES_EN, DIAGRAM_TEXT_EN, "presentation.pptx"),
        build_pdf(SLIDES_EN, DIAGRAM_TEXT_EN, "presentation.pdf"),
        build_pptx(SLIDES_UA, DIAGRAM_TEXT_UA, "presentation-ua.pptx"),
        build_pdf(SLIDES_UA, DIAGRAM_TEXT_UA, "presentation-ua.pdf"),
    ]
    for p in paths:
        print(f"Wrote {p}")
