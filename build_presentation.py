# -*- coding: utf-8 -*-
"""Презентация для клиентов: как работает ИИ-агент найма (16:9, 8 слайдов)."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

NAVY = RGBColor(0x1F, 0x3B, 0x66)
BLUE = RGBColor(0x2F, 0x6F, 0xD0)
GREEN = RGBColor(0x2F, 0x9E, 0x63)
GREEN_DARK = RGBColor(0x1F, 0x7A, 0x4D)
RED = RGBColor(0xB0, 0x3A, 0x24)
LIGHT_BLUE = RGBColor(0xEE, 0xF3, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GRAY = RGBColor(0x5B, 0x6B, 0x82)
GRAY_DARK = RGBColor(0x3F, 0x4A, 0x5A)
BLUE_LIGHT = RGBColor(0xC9, 0xD6, 0xE8)
GREEN_BG = RGBColor(0xEE, 0xFA, 0xF3)
RED_BG = RGBColor(0xFF, 0xF4, 0xF0)
YELLOW_BG = RGBColor(0xFF, 0xF8, 0xE6)
YELLOW_LINE = RGBColor(0xF0, 0xD0, 0x8A)
RED_LINE = RGBColor(0xF3, 0xC5, 0xB8)
GREEN_LINE = RGBColor(0xBF, 0xE8, 0xD0)
MUTED = RGBColor(0x7E, 0x93, 0xB8)
BROWN = RGBColor(0x7A, 0x5A, 0x00)
FONT = "Segoe UI"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def new_slide():
    return prs.slides.add_slide(BLANK)


def bg(slide, color):
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), prs.slide_width, prs.slide_height)
    r.fill.solid()
    r.fill.fore_color.rgb = color
    r.line.fill.background()
    return r


def card(slide, x, y, w, h, fill, line=None, radius=0.06):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    try:
        s.adjustments[0] = radius
    except Exception:
        pass
    return s


def text(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    """paras: список (text, size, bold, color)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, (t, size, bold, color) in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run()
        r.text = t
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = FONT
    return box


def num_circle(slide, x, y, d, num):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = NAVY
    c.line.fill.background()
    tf = c.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = num
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = WHITE
    r.font.name = FONT
    return c


# ---------- 1. Титул ----------
s = new_slide()
bg(s, NAVY)
text(s, 0.9, 0.8, 8, 0.4, [("ИИ-АГЕНТ ДЛЯ НАЙМА", 14, True, BLUE_LIGHT)])
text(s, 0.9, 2.0, 11.5, 1.9, [("Как работает", 46, True, WHITE), ("ИИ-агент найма", 46, True, WHITE)], spacing=1.05)
text(s, 0.9, 4.15, 11.5, 0.9, [("От отклика кандидата до ответа — 10 секунд вместо 1–2 дней", 23, False, BLUE_LIGHT)])
text(s, 0.9, 6.6, 11.5, 0.4, [("Автоматизация найма · демонстрация", 13, False, MUTED)])

# ---------- 2. Проблема ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Проблема: рекрутёр тонет в рутине", 30, True, NAVY)])
text(s, 0.6, 1.05, 12.1, 0.4, [("Знакомая картина?", 15, False, GRAY)])
items = [
    ("⏰", "Часы на разбор резюме", "Рекрутёр вручную читает десятки резюме на каждую вакансию."),
    ("🐌", "Ответ через 1–2 дня", "Хорошие кандидаты уходят быстрее, чем вы успеваете ответить."),
    ("💸", "Стоимость найма растёт", "Чем дольше закрывается вакансия, тем дороже найм."),
    ("😩", "Рекрутёр не успевает", "Вместо собеседований — переписка и сортировка."),
    ("📉", "Теряем кандидатов", "Отклики копятся, часть остаётся без ответа."),
    ("🔁", "Всё повторяется", "Так с каждой вакансией и каждым потоком откликов."),
]
cw, ch, gx, gy = 3.9, 1.55, 0.2, 0.2
x0, y0 = 0.6, 1.7
for i, (ic, ttl, dsc) in enumerate(items):
    col = i % 3
    row = i // 3
    x = x0 + col * (cw + gx)
    y = y0 + row * (ch + gy)
    card(s, x, y, cw, ch, LIGHT_BLUE)
    text(s, x + 0.18, y + 0.12, 0.8, 0.45, [(ic, 22, False, NAVY)])
    text(s, x + 0.18, y + 0.58, cw - 0.36, 0.3, [(ttl, 15, True, NAVY)])
    text(s, x + 0.18, y + 0.9, cw - 0.36, 0.55, [(dsc, 12.5, False, GRAY)])
card(s, 0.6, 5.55, 12.13, 0.95, YELLOW_BG, YELLOW_LINE, 0.12)
text(s, 0.85, 5.55, 11.7, 0.95,
     [("Итог: до 60–70% времени рекрутёра уходит на первичный скрининг и переписку — а не на собеседования.", 15, False, BROWN)],
     anchor=MSO_ANCHOR.MIDDLE)

# ---------- 3. Решение: 5 шагов ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Решение: агент проходит весь путь за вас", 30, True, NAVY)])
text(s, 0.6, 1.05, 12.1, 0.4, [("5 шагов — автоматически, 24/7", 15, False, GRAY)])
steps = [
    ("ШАГ 1", "📋", "HeadHunter", "кандидат отправил отклик"),
    ("ШАГ 2", "🤖", "Робот n8n", "забирает резюме и данные"),
    ("ШАГ 3", "🧠", "GigaChat", "оценивает кандидата\n0–100"),
    ("ШАГ 4", "⚖️", "Решение", "пригласить / уточнить / отказ"),
    ("ШАГ 5", "✉️", "Кандидат", "получает ответ за секунды"),
]
bw, gap = 2.05, 0.35
total = 5 * bw + 4 * gap
sx = (13.333 - total) / 2
sy = 1.75
bh = 2.75
for i, (lab, ic, ttl, dsc) in enumerate(steps):
    bx = sx + i * (bw + gap)
    card(s, bx, sy, bw, bh, WHITE, BLUE, 0.08)
    text(s, bx + 0.1, sy + 0.15, bw - 0.2, 0.3, [(lab, 10, True, BLUE)], align=PP_ALIGN.CENTER)
    text(s, bx + 0.1, sy + 0.45, bw - 0.2, 0.55, [(ic, 30, False, NAVY)], align=PP_ALIGN.CENTER)
    text(s, bx + 0.1, sy + 1.05, bw - 0.2, 0.35, [(ttl, 16, True, NAVY)], align=PP_ALIGN.CENTER)
    desc_paras = [(line, 12, False, GRAY) for line in dsc.split("\n")]
    text(s, bx + 0.1, sy + 1.45, bw - 0.2, 1.15, desc_paras, align=PP_ALIGN.CENTER)
    if i < 4:
        text(s, bx + bw + 0.02, sy + bh / 2 - 0.3, gap - 0.04, 0.6,
             [("→", 22, True, RGBColor(0x9D, 0xB4, 0xD6))], align=PP_ALIGN.CENTER)
card(s, sx, 4.85, total, 0.95, YELLOW_BG, YELLOW_LINE, 0.12)
text(s, sx + 0.25, 4.85, total - 0.5, 0.95,
     [("Всё автоматически: агент запускается по расписанию и обрабатывает каждый отклик отдельно. Рекрутёр видит готовый список.", 14.5, False, BROWN)],
     anchor=MSO_ANCHOR.MIDDLE)

# ---------- 4. Что происходит на каждом шаге ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Что происходит на каждом шаге", 30, True, NAVY)])
rows = [
    ("1", "Кандидат откликается", "На HeadHunter появляется новый отклик — с резюме, опытом, навыками и контактами."),
    ("2", "Робот забирает данные", "n8n по расписанию подключается к API HeadHunter и забирает новые отклики и полные резюме."),
    ("3", "ИИ оценивает кандидата", "GigaChat сравнивает резюме с требованиями вакансии и ставит оценку 0–100 по деловым качествам."),
    ("4", "Принимается решение", "≥ 70 — пригласить на собеседование; 40–69 — уточнить; < 40 — вежливый отказ."),
    ("5", "Кандидат получает ответ", "Агент пишет приглашение, вопрос или отказ. Рекрутёр видит короткий список и подтверждает."),
]
ry = 1.35
for num, ttl, dsc in rows:
    card(s, 0.6, ry, 12.13, 1.0, LIGHT_BLUE, None, 0.1)
    num_circle(s, 0.8, ry + 0.26, 0.48, num)
    text(s, 1.48, ry + 0.14, 11.0, 0.3, [(ttl, 16, True, NAVY)])
    text(s, 1.48, ry + 0.5, 11.0, 0.45, [(dsc, 12.5, False, GRAY)])
    ry += 1.12

# ---------- 5. Было / Стало ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Как было и как стало", 30, True, NAVY)])
card(s, 0.5, 1.5, 6.05, 4.85, RED_BG, RED_LINE, 0.06)
text(s, 0.85, 1.7, 5.4, 0.5, [("😓  Было", 22, True, RED)])
text(s, 0.85, 2.35, 5.4, 3.8, [
    ("•  Рекрутёр часами разбирает резюме вручную", 15, False, GRAY_DARK),
    ("•  Ответ кандидату — через 1–2 дня", 15, False, GRAY_DARK),
    ("•  Хорошие кандидаты уходят к конкурентам", 15, False, GRAY_DARK),
    ("•  Однотипная переписка съедает день", 15, False, GRAY_DARK),
    ("•  Высокая стоимость найма", 15, False, GRAY_DARK),
], spacing=1.7)
card(s, 6.78, 1.5, 6.05, 4.85, GREEN_BG, GREEN_LINE, 0.06)
text(s, 7.13, 1.7, 5.4, 0.5, [("✅  Стало", 22, True, GREEN)])
text(s, 7.13, 2.35, 5.4, 3.8, [
    ("•  Агент обрабатывает резюме за секунды", 15, False, GRAY_DARK),
    ("•  Ответ кандидату — менее чем за час", 15, False, GRAY_DARK),
    ("•  Лучших кандидатов не теряем", 15, False, GRAY_DARK),
    ("•  Рекрутёр занимается только собеседованиями", 15, False, GRAY_DARK),
    ("•  Стоимость найма снижается", 15, False, GRAY_DARK),
], spacing=1.7)

# ---------- 6. Результат для бизнеса ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Результат для бизнеса", 30, True, NAVY)])
metrics = [
    ("−60–80%", "времени на первичный скрининг"),
    ("< 1 часа", "скорость ответа кандидату"),
    ("24/7", "агент работает без выходных"),
    ("0", "пропущенных откликов"),
]
mw, gap = 2.9, 0.2
mtotal = 4 * mw + 3 * gap
mx = (13.333 - mtotal) / 2
my = 1.8
for i, (v, l) in enumerate(metrics):
    x = mx + i * (mw + gap)
    card(s, x, my, mw, 2.3, WHITE, BLUE, 0.1)
    text(s, x + 0.15, my + 0.5, mw - 0.3, 0.95, [(v, 34, True, BLUE)], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.15, my + 1.5, mw - 0.3, 0.7, [(l, 13.5, False, GRAY)], align=PP_ALIGN.CENTER)
text(s, 0.6, 4.9, 12.1, 0.5, [("…и всё это без найма дополнительных людей.", 15, False, GRAY)], align=PP_ALIGN.CENTER)

# ---------- 7. Финальное решение — за человеком ----------
s = new_slide()
text(s, 0.6, 0.35, 12.1, 0.7, [("Финальное решение — за человеком", 30, True, NAVY)])
card(s, 0.6, 1.6, 12.13, 3.4, GREEN_BG, GREEN_LINE, 0.06)
text(s, 0.95, 1.85, 11.5, 0.5, [("ИИ готовит — человек решает", 24, True, GREEN_DARK)])
text(s, 0.95, 2.6, 11.5, 2.1, [
    ("Агент не нанимает и не увольняет. Он готовит короткий список, пишет черновики ответов и подсказывает, кого стоит позвать.", 16, False, GRAY_DARK),
    ("Финальное решение о собеседовании и найме всегда принимает рекрутёр. Это и безопаснее для бизнеса, и честнее по отношению к кандидатам.", 16, False, GRAY_DARK),
], spacing=1.5)

# ---------- 8. Призыв к действию ----------
s = new_slide()
bg(s, NAVY)
text(s, 0.9, 1.7, 11.5, 1.7, [("Сократите рутину найма", 40, True, WHITE), ("на 60–80%", 40, True, WHITE)], spacing=1.05)
text(s, 0.9, 3.75, 11.2, 0.9, [("Покажем живое демо на ваших реальных резюме — за 15 минут.", 22, False, BLUE_LIGHT)])
card(s, 0.9, 4.95, 4.6, 0.9, WHITE, None, 0.15)
text(s, 0.9, 4.95, 4.6, 0.9, [("Записаться на демо", 18, True, NAVY)], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.9, 6.55, 11.5, 0.4, [("[Ваше имя · телефон · Telegram · сайт]", 14, False, MUTED)])

out = r"C:\Users\Zxcvb\OneDrive\Документы\deepseek-harness\default-workspace\Презентация_ИИ-агент_найма.pptx"
prs.save(out)
print("Сохранено:", out, "| слайдов:", len(prs.slides))
