"""Builds docs/presentation.pptx and docs/presentation.pdf from one shared slide
list, so the two formats never drift apart. Cars ("Тачки") themed, in Ukrainian,
per the assignment's "presentation summarizing your capstone" requirement.

Run: .venv/bin/python scripts/build_presentation.py
"""

from __future__ import annotations

from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"

RACING_RED = (196, 30, 30)
RACING_RED_HEX = "C41E1E"
INK = (20, 20, 20)
INK_HEX = "141414"
MUTED = (90, 90, 90)
MUTED_HEX = "5A5A5A"
PAPER_HEX = "FFFFFF"
CHECKER_LIGHT = (245, 245, 245)
CHECKER_DARK = (25, 25, 25)
ASPHALT = (58, 58, 58)
LANE_LINE = (250, 210, 60)
SKY = (214, 235, 250)
HILL_FAR = (176, 214, 170)
HILL_NEAR = (146, 199, 138)

# A small cast of original, generic cartoon cars (rounded body, round eyes,
# smiling grille) — deliberately NOT a reproduction of any specific
# copyrighted character design (e.g. Lightning McQueen's #95/lightning-bolt
# livery) — just a friendly, road-movie-flavored mascot in the spirit of the
# theme. Cycles across slides so it reads as a little convoy driving through
# the deck.
CAR_PALETTE = [RACING_RED, (43, 108, 176), (219, 165, 32), (43, 140, 84)]


def _lighten(color, amount):
    return tuple(min(255, int(c + (255 - c) * amount)) for c in color)


def _darken(color, amount):
    return tuple(max(0, int(c * (1 - amount))) for c in color)

# Each slide: title, optional kicker (small label above title), body = list of
# ("bullet"|"note", text) tuples. `emoji` is appended to the title only in the
# .pptx build (PowerPoint/Keynote/Slides do font-fallback for emoji; a static
# PDF built with core fonts cannot render them reliably, so the PDF gets a
# drawn checkered-flag icon instead — same slide, theme-appropriate substitute).
SLIDES = [
    {
        "kind": "title",
        "kicker": "HOMEWORK 6 — ФІНАЛЬНИЙ КАПСТОУН",
        "title": "KACHOW!",
        "emoji": " 🏎️💨",
        "subtitle": "Конвеєр обробки банківських транзакцій",
        "note": "Тема презентації: Тачки (Cars) — перегони проти шахрайства",
        "footer": "Автор: Павло Свинцицький",
    },
    {
        "kind": "content",
        "kicker": "СТАРТ",
        "title": "Blazing Kachow!",
        "emoji": " 🏁",
        "body": [
            ("note", "Лайтнінг Маквін каже «Kachow!» — і за мить виграє перегони."),
            ("note", "Наш конвеєр каже «Kachow!» — і за секунди перевіряє, оцінює ризик"),
            ("note", "і пропускає (або зупиняє) банківську транзакцію."),
            ("bullet", "Три етапи. Один файловий протокол. Повний аудит-трейл."),
        ],
    },
    {
        "kind": "content",
        "kicker": "МІСІЯ",
        "title": "Що ми будуємо",
        "emoji": " 🎯",
        "body": [
            ("bullet", "Файловий, багатоетапний конвеєр: валідація → оцінка шахрайства → комплаєнс"),
            ("bullet", "Кожна транзакція отримує вердикт: approved / requires_review / rejected"),
            ("bullet", "Жодна транзакція не зникає без причини — усе йде в shared/results/"),
            ("bullet", "Гроші — тільки Decimal. Валюти — тільки ISO 4217. PII — не в логах."),
        ],
    },
    {
        "kind": "track",
        "kicker": "АРХІТЕКТУРА",
        "title": "Трек перегонів",
        "emoji": " 🏁",
        "stops": [
            ("СТАРТ", "Validator", "обов'язкові поля, Decimal-сума, ISO 4217"),
            ("РАДАР", "Fraud Detector", "high-value / нічний час / крос-бордер → ризик 0–100"),
            ("ТЕХОГЛЯД", "Compliance", "заборонені країни, маршрутизація на review"),
            ("ФІНІШ", "shared/results/", "вердикт + причина + сумарний звіт"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ЕТАПИ КОНВЕЄРА",
        "title": "Хто робить що",
        "emoji": " 🔧",
        "body": [
            ("bullet", "🏁 Validator — стартова перевірка перед виїздом на трек"),
            ("bullet", "📡 Fraud Detector — радар швидкості (сума, час, кордон)"),
            ("bullet", "🔧 Compliance — техогляд перед фінішем"),
            ("bullet", "🏆 Orchestrator — суддя, веде транзакцію через усі етапи"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ДЕМО",
        "title": "Панель приладів",
        "emoji": " 📊",
        "body": [
            ("bullet", "FastAPI dashboard читає live з shared/results/"),
            ("bullet", "Три прапори: ✅ Approved, ⚠️ Review, ⛔ Rejected"),
            ("bullet", "Кнопка «Run Pipeline» запускає новий заїзд одним кліком"),
            ("note", "Скриншот: docs/screenshots/frontend.png"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ЯКІСТЬ",
        "title": "Пітлейн-контроль",
        "emoji": " 🛠️",
        "body": [
            ("bullet", "65 тестів, 100% покриття (планка — 80%)"),
            ("bullet", "Coverage-gate hook блокує push нижче 80%"),
            ("note", "Код не виїде з піт-лейну, поки не пройде техогляд (тести)"),
            ("note", "Скриншоти: test-coverage.png, hook-trigger.png"),
        ],
    },
    {
        "kind": "content",
        "kicker": "ІНТЕГРАЦІЇ",
        "title": "Радіозв'язок з боксами",
        "emoji": " 📻",
        "body": [
            ("bullet", "Власний FastMCP-сервер: статус і список транзакцій"),
            ("bullet", "Ресурс pipeline://summary — останній звіт про заїзд"),
            ("bullet", "context7 під час розробки: FastAPI та FastMCP"),
            ("note", "Деталі: research-notes.md, mcp/server.py, .mcp.json"),
        ],
    },
    {
        "kind": "content",
        "kicker": "УРОКИ",
        "title": "Що ми зрозуміли на фініші",
        "emoji": " 🏆",
        "body": [
            ("bullet", "Decimal замість float — без сюрпризів у сумах"),
            ("bullet", "Файловий протокол = кожен етап тестується окремо"),
            ("bullet", "Coverage-gate hook — механік, що зупиняє до аварії"),
            ("bullet", "Спершу specification.md, потім заїзд (код)"),
        ],
    },
    {
        "kind": "final",
        "kicker": "ФІНІШ",
        "title": "Гонка закінчена",
        "emoji": " 🏁🏆",
        "subtitle": "KACHOW!",
        "note": "Дякую за увагу! Деталі — у README.md, HOWTORUN.md, specification.md",
        "footer": "Автор: Павло Свинцицький",
    },
]


def build_pptx() -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def add_bg(slide, color=RGBColor(0xFF, 0xFF, 0xFF)):
        bg = slide.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = color
        bg.line.fill.background()
        bg.shadow.inherit = False
        return bg

    def add_checker_strip(slide, top):
        n = 24
        size = Emu(int(prs.slide_width / n))
        for i in range(n):
            sq = slide.shapes.add_shape(1, size * i, top, size, Inches(0.18))
            sq.fill.solid()
            sq.fill.fore_color.rgb = RGBColor(0x19, 0x19, 0x19) if i % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF)
            sq.line.color.rgb = RGBColor(0x19, 0x19, 0x19)
            sq.line.width = Pt(0.25)
            sq.shadow.inherit = False

    def add_text(slide, left, top, width, height, text, size, color, bold=False, align=PP_ALIGN.LEFT):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = "Arial"
        return box

    def add_kicker(slide, text):
        add_text(slide, Inches(0.7), Inches(0.4), Inches(8), Inches(0.4), text, 14, RGBColor(*RACING_RED), bold=True)

    def add_shape(slide, shape_type, left, top, width, height, color, line=False):
        sh = slide.shapes.add_shape(shape_type, left, top, width, height)
        sh.fill.solid()
        sh.fill.fore_color.rgb = RGBColor(*color)
        if line:
            sh.line.color.rgb = RGBColor(20, 20, 20)
            sh.line.width = Pt(1)
        else:
            sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def add_hills(slide, horizon, band_height):
        from pptx.enum.shapes import MSO_SHAPE

        # pale sky strip first (background), then wide flat ovals whose top
        # half peeks above the horizon as "hills" — the bottom half (and the
        # seam) is hidden once the road is drawn on top by the caller.
        add_shape(slide, MSO_SHAPE.RECTANGLE, 0, horizon - band_height, prs.slide_width, band_height, SKY)
        # (center_x fraction, color, width, peek height above horizon)
        hill_specs = [
            (0.16, HILL_FAR, Inches(2.6), int(band_height * 0.75)),
            (0.55, HILL_NEAR, Inches(3.4), int(band_height)),
            (0.88, HILL_FAR, Inches(2.2), int(band_height * 0.6)),
        ]
        for frac, color, width, peek in hill_specs:
            cx = Emu(int(prs.slide_width * frac))
            add_shape(slide, MSO_SHAPE.OVAL, cx - width // 2, horizon - peek, width, peek * 2, color)

    def add_road(slide, top, height):
        from pptx.enum.shapes import MSO_SHAPE

        add_shape(slide, MSO_SHAPE.RECTANGLE, 0, top, prs.slide_width, height, ASPHALT)
        n_dashes = 14
        dash_w = Emu(int(prs.slide_width / (n_dashes * 2)))
        dash_h = Emu(int(height * 0.12))
        dash_top = top + Emu(int((height - dash_h) / 2))
        for i in range(n_dashes):
            add_shape(slide, MSO_SHAPE.RECTANGLE, dash_w * (2 * i) + dash_w // 2, dash_top, dash_w, dash_h, LANE_LINE)

    def add_car(slide, left, top, size, color):
        from pptx.enum.shapes import MSO_SHAPE

        w, h = size, int(size * 0.62)
        wheel_d = int(h * 0.5)

        # speed lines trailing behind (car "drives" rightward)
        for i, ln in enumerate((0.55, 0.75, 0.95)):
            ly = top + int(h * (0.35 + i * 0.14))
            add_shape(slide, MSO_SHAPE.RECTANGLE, left - Emu(int(w * ln)), ly, Emu(int(w * (0.32 - i * 0.08))), Emu(int(h * 0.05)), (210, 210, 205))

        # wheels first so the body slightly overlaps them (peeking-out look)
        add_shape(slide, MSO_SHAPE.OVAL, left + int(w * 0.10), top + h - int(wheel_d * 0.6), wheel_d, wheel_d, (25, 25, 25))
        add_shape(slide, MSO_SHAPE.OVAL, left + w - int(w * 0.10) - wheel_d, top + h - int(wheel_d * 0.6), wheel_d, wheel_d, (25, 25, 25))
        hub_d = int(wheel_d * 0.4)
        for wx in (left + int(w * 0.10), left + w - int(w * 0.10) - wheel_d):
            add_shape(slide, MSO_SHAPE.OVAL, wx + (wheel_d - hub_d) // 2, top + h - int(wheel_d * 0.6) + (wheel_d - hub_d) // 2, hub_d, hub_d, (140, 140, 140))

        # body, with a lighter "windshield tint" band and a darker underbody shadow for cheap shading
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, left, top, w, h, color, line=True)
        tint = _lighten(color, 0.35)
        add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, left + int(w * 0.06), top + int(h * 0.06), int(w * 0.88), int(h * 0.34), tint)
        shadow = _darken(color, 0.25)
        add_shape(slide, MSO_SHAPE.RECTANGLE, left + int(w * 0.06), top + int(h * 0.84), int(w * 0.88), int(h * 0.12), shadow)

        # blush cheeks
        blush_d = int(h * 0.16)
        for bx in (left + int(w * 0.10), left + w - int(w * 0.10) - blush_d):
            add_shape(slide, MSO_SHAPE.OVAL, bx, top + int(h * 0.52), blush_d, blush_d, (255, 150, 150))

        # eyes: bigger, whiter, with a dark pupil + a small glint for sparkle
        eye_d = int(h * 0.38)
        eye_y = top + int(h * 0.12)
        for ex in (left + int(w * 0.22), left + w - int(w * 0.22) - eye_d):
            add_shape(slide, MSO_SHAPE.OVAL, ex, eye_y, eye_d, eye_d, (255, 255, 255))
            pupil_d = int(eye_d * 0.46)
            add_shape(slide, MSO_SHAPE.OVAL, ex + (eye_d - pupil_d) // 2, eye_y + int(eye_d * 0.30), pupil_d, pupil_d, (25, 25, 25))
            glint_d = int(pupil_d * 0.35)
            add_shape(slide, MSO_SHAPE.OVAL, ex + (eye_d - pupil_d) // 2 + int(pupil_d * 0.08), eye_y + int(eye_d * 0.30) + int(pupil_d * 0.08), glint_d, glint_d, (255, 255, 255))

        # smiling grille
        grille_w, grille_h = int(w * 0.42), int(h * 0.14)
        add_shape(
            slide, MSO_SHAPE.ROUNDED_RECTANGLE,
            left + (w - grille_w) // 2, top + int(h * 0.68), grille_w, grille_h, (25, 25, 25),
        )

    for slide_index, slide_data in enumerate(SLIDES):
        slide = prs.slides.add_slide(blank)
        add_bg(slide)
        road_top = prs.slide_height - Inches(1.05)
        add_hills(slide, road_top, Inches(0.4))
        add_road(slide, road_top, Inches(0.87))
        car_x = Inches(0.9) + Emu(int((prs.slide_width - Inches(2.6)) * ((slide_index * 3) % 5) / 4))
        add_car(slide, car_x, road_top + Inches(0.05), Inches(1.0), CAR_PALETTE[slide_index % len(CAR_PALETTE)])
        add_checker_strip(slide, prs.slide_height - Inches(0.18))
        kind = slide_data["kind"]

        if kind == "title":
            add_checker_strip(slide, Inches(0))
            add_text(slide, Inches(0.9), Inches(2.0), Inches(11.5), Inches(0.5), slide_data["kicker"], 16, RGBColor(*MUTED), bold=True)
            add_text(slide, Inches(0.9), Inches(2.5), Inches(11.5), Inches(1.6), slide_data["title"] + slide_data["emoji"], 60, RGBColor(*RACING_RED), bold=True)
            add_text(slide, Inches(0.9), Inches(4.0), Inches(11.5), Inches(0.9), slide_data["subtitle"], 30, RGBColor(*INK), bold=True)
            add_text(slide, Inches(0.9), Inches(4.9), Inches(11.5), Inches(0.6), slide_data["note"], 16, RGBColor(*MUTED))
            add_text(slide, Inches(0.9), Inches(5.3), Inches(11.5), Inches(0.5), slide_data["footer"], 14, RGBColor(*INK), bold=True)

        elif kind == "final":
            add_checker_strip(slide, Inches(0))
            add_text(slide, Inches(0.9), Inches(2.0), Inches(11.5), Inches(0.5), slide_data["kicker"], 16, RGBColor(*MUTED), bold=True)
            add_text(slide, Inches(0.9), Inches(2.5), Inches(11.5), Inches(1.2), slide_data["title"], 48, RGBColor(*INK), bold=True)
            add_text(slide, Inches(0.9), Inches(3.7), Inches(11.5), Inches(1.2), slide_data["subtitle"] + slide_data["emoji"], 56, RGBColor(*RACING_RED), bold=True)
            add_text(slide, Inches(0.9), Inches(5.1), Inches(11.5), Inches(0.6), slide_data["note"], 16, RGBColor(*MUTED))
            add_text(slide, Inches(0.9), Inches(5.5), Inches(11.5), Inches(0.5), slide_data["footer"], 14, RGBColor(*INK), bold=True)

        elif kind == "track":
            add_kicker(slide, slide_data["kicker"])
            add_text(slide, Inches(0.7), Inches(0.85), Inches(11.5), Inches(0.9), slide_data["title"] + slide_data["emoji"], 34, RGBColor(*INK), bold=True)
            stops = slide_data["stops"]
            n = len(stops)
            margin = Inches(0.7)
            gap = Inches(0.35)
            usable = prs.slide_width - 2 * margin - gap * (n - 1)
            card_w = Emu(int(usable / n))
            card_top = Inches(2.3)
            card_h = Inches(3.6)
            for i, (label, name, desc) in enumerate(stops):
                left = margin + i * (card_w + gap)
                card = slide.shapes.add_shape(1, left, card_top, card_w, card_h)
                card.fill.solid()
                card.fill.fore_color.rgb = RGBColor(0xFA, 0xFA, 0xF8)
                card.line.color.rgb = RGBColor(*RACING_RED)
                card.line.width = Pt(2)
                card.shadow.inherit = False
                add_text(slide, left + Inches(0.15), card_top + Inches(0.2), card_w - Inches(0.3), Inches(0.4), label, 13, RGBColor(*RACING_RED), bold=True)
                add_text(slide, left + Inches(0.15), card_top + Inches(0.65), card_w - Inches(0.3), Inches(0.9), name, 20, RGBColor(*INK), bold=True)
                add_text(slide, left + Inches(0.15), card_top + Inches(1.6), card_w - Inches(0.3), Inches(1.8), desc, 14, RGBColor(*MUTED))
                if i < n - 1:
                    arrow_left = left + card_w + Emu(int(gap * 0.15))
                    add_text(slide, arrow_left, card_top + card_h / 2 - Inches(0.3), gap, Inches(0.6), "→", 28, RGBColor(*RACING_RED), bold=True, align=PP_ALIGN.CENTER)

        else:  # content
            add_kicker(slide, slide_data["kicker"])
            add_text(slide, Inches(0.7), Inches(0.85), Inches(11.5), Inches(0.9), slide_data["title"] + slide_data["emoji"], 34, RGBColor(*INK), bold=True)
            # One text frame with one paragraph per row: PowerPoint's own
            # paragraph flow handles wrapping and spacing, so a bullet that
            # wraps to 2 lines can never overlap the row after it (unlike
            # separately-positioned textboxes at fixed y-offsets).
            box = slide.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(11.3), Inches(3.7))
            tf = box.text_frame
            tf.word_wrap = True
            for i, (row_kind, text) in enumerate(slide_data["body"]):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.space_after = Pt(10 if row_kind == "bullet" else 6)
                prefix = "•  " if row_kind == "bullet" else "   "
                run = p.add_run()
                run.text = prefix + text
                run.font.size = Pt(20 if row_kind == "bullet" else 15)
                run.font.bold = row_kind == "bullet"
                run.font.color.rgb = RGBColor(*INK) if row_kind == "bullet" else RGBColor(*MUTED)
                run.font.name = "Arial"

    out_path = DOCS_DIR / "presentation.pptx"
    prs.save(out_path)
    return out_path


def build_pdf() -> Path:
    import re

    from fpdf import FPDF

    # Core Helvetica has no emoji glyphs; strip them for the PDF only (the
    # .pptx keeps them since PowerPoint/Keynote/Slides do font fallback).
    emoji_pattern = re.compile(
        "[\U0001F000-\U0001FFFF☀-➿︎️‍]+"
    )

    def clean(text: str) -> str:
        return re.sub(r"\s+", " ", emoji_pattern.sub("", text)).strip()

    # fpdf2 takes a tuple `format` in portrait order and applies `orientation`
    # on top of it, so (107, 190) + landscape -> an actual 190x107mm page.
    pdf = FPDF(orientation="L", unit="mm", format=(107, 190))  # 16:9-ish slide
    # Core Helvetica has no Cyrillic glyphs; Arial (system TTF) covers Latin +
    # Cyrillic, so slide text renders correctly regardless of language.
    pdf.add_font("Arial", "", "/System/Library/Fonts/Supplemental/Arial.ttf")
    pdf.add_font("Arial", "B", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    # Each slide is one manually-paginated page; the default bottom-margin
    # auto-page-break would otherwise silently push low-positioned footer
    # text (e.g. y=92 on a 107mm-tall page) onto a spurious extra page.
    pdf.set_auto_page_break(False)

    def checker_strip(y, size=4.5):
        n = int(190 / size) + 1
        for i in range(n):
            pdf.set_fill_color(*(CHECKER_DARK if i % 2 == 0 else (255, 255, 255)))
            pdf.rect(i * size, y, size, size * 0.5, style="F")

    def draw_hills(horizon, band_h):
        pdf.set_fill_color(*SKY)
        pdf.rect(0, horizon - band_h, 190, band_h, style="F")
        # wide flat ellipses whose top half peeks above the horizon; the
        # bottom half is hidden once the road is drawn on top afterwards.
        for cx_frac, color, width, peek in (
            (0.16, HILL_FAR, 46, band_h * 0.75),
            (0.55, HILL_NEAR, 60, band_h),
            (0.88, HILL_FAR, 40, band_h * 0.6),
        ):
            cx = 190 * cx_frac
            pdf.set_fill_color(*color)
            pdf.ellipse(cx - width / 2, horizon - peek, width, peek * 2, style="F")

    def draw_road(y, h):
        pdf.set_fill_color(*ASPHALT)
        pdf.rect(0, y, 190, h, style="F")
        dash_w, gap = 6, 5
        dash_h = h * 0.14
        dash_y = y + (h - dash_h) / 2
        x = 3
        pdf.set_fill_color(*LANE_LINE)
        while x < 190:
            pdf.rect(x, dash_y, dash_w, dash_h, style="F")
            x += dash_w + gap

    def draw_car(x, y, w, color):
        h = w * 0.62
        wheel_d = h * 0.5

        # speed lines trailing behind (car "drives" rightward)
        pdf.set_fill_color(210, 210, 205)
        for i, ln in enumerate((0.55, 0.75, 0.95)):
            ly = y + h * (0.35 + i * 0.14)
            pdf.rect(x - w * ln, ly, w * (0.32 - i * 0.08), h * 0.05, style="F")

        pdf.set_fill_color(25, 25, 25)
        pdf.ellipse(x + w * 0.10, y + h - wheel_d * 0.6, wheel_d, wheel_d, style="F")
        pdf.ellipse(x + w - w * 0.10 - wheel_d, y + h - wheel_d * 0.6, wheel_d, wheel_d, style="F")
        hub_d = wheel_d * 0.4
        pdf.set_fill_color(140, 140, 140)
        for wx in (x + w * 0.10, x + w - w * 0.10 - wheel_d):
            pdf.ellipse(wx + (wheel_d - hub_d) / 2, y + h - wheel_d * 0.6 + (wheel_d - hub_d) / 2, hub_d, hub_d, style="F")

        pdf.set_fill_color(*color)
        pdf.set_draw_color(20, 20, 20)
        pdf.set_line_width(0.4)
        pdf.rect(x, y, w, h, style="FD", round_corners=True, corner_radius=h * 0.22)
        # windshield tint + underbody shadow for cheap pseudo-3D shading
        pdf.set_fill_color(*_lighten(color, 0.35))
        pdf.rect(x + w * 0.06, y + h * 0.06, w * 0.88, h * 0.34, style="F", round_corners=True, corner_radius=h * 0.08)
        pdf.set_fill_color(*_darken(color, 0.25))
        pdf.rect(x + w * 0.06, y + h * 0.84, w * 0.88, h * 0.12, style="F")

        # blush cheeks
        blush_d = h * 0.16
        pdf.set_fill_color(255, 150, 150)
        for bx in (x + w * 0.10, x + w - w * 0.10 - blush_d):
            pdf.ellipse(bx, y + h * 0.52, blush_d, blush_d, style="F")

        # eyes: bigger, with a glint for sparkle
        eye_d = h * 0.38
        eye_y = y + h * 0.12
        for ex in (x + w * 0.22, x + w - w * 0.22 - eye_d):
            pdf.set_fill_color(255, 255, 255)
            pdf.ellipse(ex, eye_y, eye_d, eye_d, style="F")
            pupil_d = eye_d * 0.46
            pdf.set_fill_color(25, 25, 25)
            pdf.ellipse(ex + (eye_d - pupil_d) / 2, eye_y + eye_d * 0.30, pupil_d, pupil_d, style="F")
            glint_d = pupil_d * 0.35
            pdf.set_fill_color(255, 255, 255)
            pdf.ellipse(ex + (eye_d - pupil_d) / 2 + pupil_d * 0.08, eye_y + eye_d * 0.30 + pupil_d * 0.08, glint_d, glint_d, style="F")

        grille_w, grille_h = w * 0.42, h * 0.14
        pdf.set_fill_color(25, 25, 25)
        pdf.rect(x + (w - grille_w) / 2, y + h * 0.68, grille_w, grille_h, style="F")

    def kicker(text):
        pdf.set_xy(10, 8)
        pdf.set_font("Arial", "B", 11)
        pdf.set_text_color(*RACING_RED)
        pdf.cell(0, 6, text)

    def title(text, size=26):
        pdf.set_xy(10, 15)
        pdf.set_font("Arial", "B", size)
        pdf.set_text_color(*INK)
        pdf.multi_cell(170, size * 0.42, text)

    def body_lines(rows, start_y=38):
        y = start_y
        for kind, text in rows:
            text = clean(text)
            pdf.set_xy(12, y)
            if kind == "bullet":
                pdf.set_font("Arial", "B", 13)
                pdf.set_text_color(*INK)
                content = "-  " + text
                line_h = 6.5
                # Measure wrapped line count first so the next row never
                # overlaps a bullet that wraps to 2+ lines.
                n_lines = len(pdf.multi_cell(172, line_h, content, dry_run=True, output="LINES"))
                pdf.multi_cell(172, line_h, content)
                y += n_lines * line_h + 1.5
            else:
                pdf.set_font("Arial", "", 10.5)
                pdf.set_text_color(*MUTED)
                line_h = 5.5
                n_lines = len(pdf.multi_cell(172, line_h, text, dry_run=True, output="LINES"))
                pdf.multi_cell(172, line_h, text)
                y += n_lines * line_h + 0.5

    ROAD_Y, ROAD_H, HILL_BAND_H = 88, 14, 7
    CAR_X_POSITIONS = [8, 55, 102, 149, 30, 125]

    for slide_index, slide_data in enumerate(SLIDES):
        pdf.add_page()
        kind = slide_data["kind"]

        draw_hills(ROAD_Y, HILL_BAND_H)
        draw_road(ROAD_Y, ROAD_H)
        draw_car(
            CAR_X_POSITIONS[slide_index % len(CAR_X_POSITIONS)], ROAD_Y + 1, 16,
            CAR_PALETTE[slide_index % len(CAR_PALETTE)],
        )

        if kind == "title":
            checker_strip(0)
            checker_strip(102.5)
            pdf.set_xy(10, 22)
            pdf.set_font("Arial", "B", 12)
            pdf.set_text_color(*MUTED)
            pdf.cell(0, 6, slide_data["kicker"])
            pdf.set_xy(10, 31)
            pdf.set_font("Arial", "B", 40)
            pdf.set_text_color(*RACING_RED)
            pdf.cell(0, 16, slide_data["title"])
            pdf.set_xy(10, 49)
            pdf.set_font("Arial", "B", 18)
            pdf.set_text_color(*INK)
            pdf.multi_cell(170, 8, slide_data["subtitle"])
            pdf.set_xy(10, 64)
            pdf.set_font("Arial", "", 10.5)
            pdf.set_text_color(*MUTED)
            pdf.multi_cell(170, 5.5, slide_data["note"])
            pdf.set_xy(10, 73)
            pdf.set_font("Arial", "B", 10)
            pdf.set_text_color(*INK)
            pdf.cell(0, 6, slide_data["footer"])

        elif kind == "final":
            checker_strip(0)
            checker_strip(102.5)
            pdf.set_xy(10, 16)
            pdf.set_font("Arial", "B", 12)
            pdf.set_text_color(*MUTED)
            pdf.cell(0, 6, slide_data["kicker"])
            pdf.set_xy(10, 24)
            pdf.set_font("Arial", "B", 30)
            pdf.set_text_color(*INK)
            pdf.cell(0, 12, slide_data["title"])
            pdf.set_xy(10, 39)
            pdf.set_font("Arial", "B", 34)
            pdf.set_text_color(*RACING_RED)
            pdf.cell(0, 14, slide_data["subtitle"])
            pdf.set_xy(10, 58)
            pdf.set_font("Arial", "", 10.5)
            pdf.set_text_color(*MUTED)
            pdf.multi_cell(170, 5.5, slide_data["note"])
            pdf.set_xy(10, 73)
            pdf.set_font("Arial", "B", 10)
            pdf.set_text_color(*INK)
            pdf.cell(0, 6, slide_data["footer"])

        elif kind == "track":
            kicker(slide_data["kicker"])
            title(slide_data["title"], size=22)
            stops = slide_data["stops"]
            n = len(stops)
            margin, gap = 10, 4
            card_w = (190 - 2 * margin - gap * (n - 1)) / n
            card_top, card_h = 36, 46
            for i, (label, name, desc) in enumerate(stops):
                x = margin + i * (card_w + gap)
                pdf.set_draw_color(*RACING_RED)
                pdf.set_line_width(0.6)
                pdf.rect(x, card_top, card_w, card_h)
                pdf.set_xy(x + 2, card_top + 3)
                pdf.set_font("Arial", "B", 9)
                pdf.set_text_color(*RACING_RED)
                pdf.cell(card_w - 4, 4, label)
                pdf.set_xy(x + 2, card_top + 10)
                pdf.set_font("Arial", "B", 12)
                pdf.set_text_color(*INK)
                pdf.multi_cell(card_w - 4, 5, name)
                pdf.set_xy(x + 2, card_top + 24)
                pdf.set_font("Arial", "", 8.5)
                pdf.set_text_color(*MUTED)
                pdf.multi_cell(card_w - 4, 4, desc)
                if i < n - 1:
                    pdf.set_xy(x + card_w, card_top + card_h / 2 - 4)
                    pdf.set_font("Arial", "B", 14)
                    pdf.set_text_color(*RACING_RED)
                    pdf.cell(gap, 8, ">", align="C")

        else:
            kicker(slide_data["kicker"])
            title(slide_data["title"])
            body_lines(slide_data["body"])

    out_path = DOCS_DIR / "presentation.pdf"
    pdf.output(str(out_path))
    return out_path


if __name__ == "__main__":
    pptx_path = build_pptx()
    pdf_path = build_pdf()
    print(f"Wrote {pptx_path}")
    print(f"Wrote {pdf_path}")
