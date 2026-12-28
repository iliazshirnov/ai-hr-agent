# -*- coding: utf-8 -*-
"""Презентация-схема: как работает ИИ-агент найма и куда приходят ответы."""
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
GREEN_LINE = RGBColor(0xBF, 0xE8, 0xD0)
YELLOW_BG = RGBColor(0xFF, 0xF8, 0xE6)
YELLOW_LINE = RGBColor(0xF0, 0xD0, 0x8A)
BROWN = RGBColor(0x7A, 0x5A, 0x00)
MUTED = RGBColor(0x7E, 0x93, 0xB8)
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
        s.line.width = Pt(1.5)
    try:
        s.adjustments[0] = radius
    except Exception:
        pass
    return s


def text(slide, x, y, w, h, paras, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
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


def footer(slide, num):
    text(slide, 0.5, 7.05, 12.3, 0.3, [("ИИ-агент найма · схема · %d/8" % num, 9, False, MUTED)], align=PP_ALIGN.CENTER)


def title(slide, t, sub=None):
    text(slide, 0.55, 0.32, 12.2, 0.65, [(t, 28, True, NAVY)])
    if sub:
        text(slide, 0.55, 0.98, 12.2, 0.4, [(sub, 14, False, GRAY)])


# ================= 1. Титул =================
s = new_slide()
bg(s, NAVY)
text(s, 0.9, 0.85, 8, 0.4, [("СХЕМА РАБОТЫ", 14, True, BLUE_LIGHT)])
text(s, 0.9, 2.0, 11.5, 1.9, [("Как работает", 44, True, WHITE), ("ИИ-агент найма", 44, True, WHITE)], spacing=1.05)
text(s, 0.9, 4.15, 11.5, 0.9, [("От отклика кандидата до готового решения — и куда приходят все ответы", 21, False, BLUE_LIGHT)])
text(s, 0.9, 6.55, 11.5, 0.4, [("Схема потоков данных", 13, False, MUTED)])

# ================= 2. Общая схема =================
s = new_slide()
title(s, "Общая схема: путь кандидата", "5 шагов — автоматически")
steps = [
    ("📥", "Отклики", "HeadHunter, email, Telegram"),
    ("🤖", "ИИ-агент", "n8n забирает резюме"),
    ("🧠", "GigaChat", "оценка 0–100"),
    ("⚖️", "Решение", "пригласить / уточнить / отказ"),
    ("📤", "Ответы", "кандидату, рекрутёру, в таблицу"),
]
bw, gap = 2.25, 0.32
total = 5 * bw + 4 * gap
sx = (13.333 - total) / 2
sy = 1.85
bh = 3.0
for i, (ic, ttl, dsc) in enumerate(steps):
    bx = sx + i * (bw + gap)
    card(s, bx, sy, bw, bh, WHITE, BLUE, 0.08)
    text(s, bx + 0.1, sy + 0.35, bw - 0.2, 0.6, [(ic, 32, False, NAVY)], align=PP_ALIGN.CENTER)
    text(s, bx + 0.1, sy + 1.05, bw - 0.2, 0.4, [(ttl, 17, True, NAVY)], align=PP_ALIGN.CENTER)
    text(s, bx + 0.1, sy + 1.5, bw - 0.2, 1.3, [(dsc, 12.5, False, GRAY)], align=PP_ALIGN.CENTER)
    if i < 4:
        text(s, bx + bw + 0.02, sy + bh / 2 - 0.3, gap - 0.04, 0.6, [("→", 22, True, RGBColor(0x9D, 0xB4, 0xD6))], align=PP_ALIGN.CENTER)
card(s, sx, 5.2, total, 0.95, YELLOW_BG, YELLOW_LINE, 0.12)
text(s, sx + 0.25, 5.2, total - 0.5, 0.95,
     [("Всё происходит автоматически, 24/7: агент запускается по расписанию и обрабатывает каждый отклик отдельно.", 14.5, False, BROWN)],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 2)

# ================= 3. Входы =================
s = new_slide()
title(s, "Откуда агент берёт кандидатов", "3 канала на входе")
inputs = [
    ("📋", "HeadHunter", "Отклики на вакансии через API. Главный канал — сюда приходит основной поток."),
    ("✉️", "Email", "Резюме, присланные на почту компании. Агент разбирает вложения."),
    ("💬", "Telegram", "Кандидаты пишут в бот — агент отвечает и квалифицирует."),
]
cw, gap = 3.9, 0.25
total = 3 * cw + 2 * gap
sx = (13.333 - total) / 2
for i, (ic, ttl, dsc) in enumerate(inputs):
    x = sx + i * (cw + gap)
    card(s, x, 1.9, cw, 2.9, LIGHT_BLUE)
    text(s, x + 0.3, 2.1, 0.9, 0.6, [(ic, 30, False, NAVY)])
    text(s, x + 0.3, 2.8, cw - 0.6, 0.4, [(ttl, 18, True, NAVY)])
    text(s, x + 0.3, 3.3, cw - 0.6, 1.3, [(dsc, 13.5, False, GRAY)])
card(s, sx, 5.2, total, 0.95, GREEN_BG, GREEN_LINE, 0.12)
text(s, sx + 0.25, 5.2, total - 0.5, 0.95,
     [("На старте достаточно одного канала — HeadHunter. Остальные подключаются по мере роста.", 14.5, False, GREEN_DARK)],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 3)

# ================= 4. Что делает агент =================
s = new_slide()
title(s, "Что делает агент", "Три шага, 3–5 секунд на кандидата")
steps = [
    ("1", "Извлекает данные", "Резюме → структура: опыт, навыки, образование, контакты."),
    ("2", "Оценивает", "Сравнивает с требованиями вакансии и ставит оценку 0–100."),
    ("3", "Принимает решение", "≥70 — пригласить, 40–69 — уточнить, <40 — вежливый отказ."),
]
y = 1.6
for num, ttl, dsc in steps:
    card(s, 0.6, y, 7.2, 1.35, LIGHT_BLUE)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.85), Inches(y + 0.4), Inches(0.55), Inches(0.55))
    c.fill.solid()
    c.fill.fore_color.rgb = NAVY
    c.line.fill.background()
    tf = c.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = num
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = WHITE
    r.font.name = FONT
    text(s, 1.65, y + 0.2, 5.9, 0.35, [(ttl, 16, True, NAVY)])
    text(s, 1.65, y + 0.62, 5.9, 0.6, [(dsc, 12.5, False, GRAY)])
    y += 1.55
card(s, 8.15, 1.6, 4.6, 4.6, NAVY, None, 0.06)
text(s, 8.45, 1.85, 4.0, 4.1, [
    ("Результат агента", 15, True, WHITE),
    ("", 6, False, WHITE),
    ('"total_score": 85,', 12.5, False, BLUE_LIGHT),
    ('"action": "shortlist",', 12.5, False, BLUE_LIGHT),
    ('"matched": ["опыт продаж"],', 12.5, False, BLUE_LIGHT),
    ('"summary": "Кандидат', 12.5, False, BLUE_LIGHT),
    ('соответствует..."', 12.5, False, BLUE_LIGHT),
    ("", 6, False, WHITE),
    ("JSON — удобно для", 11, False, MUTED),
    ("автоматизации и CRM", 11, False, MUTED),
], spacing=1.0, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 4)

# ================= 5. Куда приходят ответы =================
s = new_slide()
title(s, "Куда приходят ответы", "Три потока — три получателя")
outs = [
    ("👤", "Кандидату", "Тот же канал, откуда писал: email, Telegram или чат HH. Приглашение / вопрос / отказ.", "ответ кандидату"),
    ("👨‍💼", "Рекрутёру", "Telegram-бот или email: оценка, короткий список, «нужно ваше решение».", "уведомление рекрутёру"),
    ("📊", "В таблицу", "Google Sheets или CRM: все кандидаты, оценки, решения, статусы.", "лог и отчёты"),
]
cw, gap = 3.9, 0.25
total = 3 * cw + 2 * gap
sx = (13.333 - total) / 2
for i, (ic, ttl, dsc, tag) in enumerate(outs):
    x = sx + i * (cw + gap)
    card(s, x, 1.9, cw, 3.3, WHITE, BLUE, 0.08)
    text(s, x + 0.3, 2.1, 0.9, 0.6, [(ic, 30, False, NAVY)])
    text(s, x + 0.3, 2.8, cw - 0.6, 0.4, [(ttl, 18, True, NAVY)])
    text(s, x + 0.3, 3.3, cw - 0.6, 1.5, [(dsc, 13, False, GRAY)])
    text(s, x + 0.3, 4.7, cw - 0.6, 0.3, [(tag, 11, False, BLUE)])
card(s, sx, 5.55, total, 0.85, YELLOW_BG, YELLOW_LINE, 0.12)
text(s, sx + 0.25, 5.55, total - 0.5, 0.85,
     [("Финальное решение всегда подтверждает рекрутёр — агент готовит, человек решает.", 14, False, BROWN)],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 5)

# ================= 6. Где живёт агент =================
s = new_slide()
title(s, "Где живёт агент", "3 варианта развёртывания")
opts = [
    ("☁️", "Наш n8n Cloud", "Клиент даёт доступ к своему HH. Быстрый старт, минимум затрат.", "малый и средний бизнес"),
    ("🏢", "Сервер клиента", "Настраиваем у клиента. Данные и инфраструктура — полностью его.", "крупные компании"),
    ("🔀", "Гибрид", "Логика у нас, данные у клиента. Компромисс по безопасности.", "средний+ бизнес"),
]
cw, gap = 3.9, 0.25
total = 3 * cw + 2 * gap
sx = (13.333 - total) / 2
for i, (ic, ttl, dsc, tag) in enumerate(opts):
    x = sx + i * (cw + gap)
    card(s, x, 1.9, cw, 3.2, LIGHT_BLUE)
    text(s, x + 0.3, 2.1, 0.9, 0.6, [(ic, 30, False, NAVY)])
    text(s, x + 0.3, 2.8, cw - 0.6, 0.4, [(ttl, 17, True, NAVY)])
    text(s, x + 0.3, 3.3, cw - 0.6, 1.4, [(dsc, 13, False, GRAY)])
    text(s, x + 0.3, 4.6, cw - 0.6, 0.3, [(tag, 11, False, BLUE)])
card(s, sx, 5.4, total, 0.9, GREEN_BG, GREEN_LINE, 0.12)
text(s, sx + 0.25, 5.4, total - 0.5, 0.9,
     [("Начинаем с n8n Cloud — это быстрее всего и не требует от клиента инфраструктуры.", 14, False, GREEN_DARK)],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 6)

# ================= 7. Что нужно от клиента =================
s = new_slide()
title(s, "Что нужно от клиента для запуска", "Чек-лист внедрения")
items = [
    ("1", "Доступ к HeadHunter", "Платный аккаунт работодателя + OAuth-доступ (или ключ API)."),
    ("2", "Канал для ответов", "Email компании или Telegram-бот, откуда агент пишет кандидатам."),
    ("3", "Куда слать уведомления", "Telegram рекрутёра или email — куда приходит короткий список."),
    ("4", "Таблица или CRM", "Google Sheets / CRM для логов и отчётов (опционально)."),
    ("5", "Критерии отбора", "Требования к вакансии и приоритеты — что важно в кандидате."),
]
y = 1.5
for num, ttl, dsc in items:
    card(s, 0.9, y, 11.5, 0.92, LIGHT_BLUE)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.15), Inches(y + 0.24), Inches(0.45), Inches(0.45))
    c.fill.solid()
    c.fill.fore_color.rgb = BLUE
    c.line.fill.background()
    tf = c.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = num
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = WHITE
    r.font.name = FONT
    text(s, 1.85, y + 0.12, 10.3, 0.3, [(ttl, 15, True, NAVY)])
    text(s, 1.85, y + 0.45, 10.3, 0.4, [(dsc, 12, False, GRAY)])
    y += 1.06
footer(s, 7)

# ================= 8. Всё на одном слайде =================
s = new_slide()
title(s, "Вся схема на одном слайде", "Входы → агент → выходы")
# Left: inputs
inputs = [("📋", "HeadHunter"), ("✉️", "Email"), ("💬", "Telegram")]
for i, (ic, ttl) in enumerate(inputs):
    y = 1.85 + i * 1.25
    card(s, 0.45, y, 3.0, 1.0, LIGHT_BLUE)
    text(s, 0.7, y + 0.22, 0.5, 0.5, [(ic, 20, False, NAVY)])
    text(s, 1.25, y + 0.3, 2.0, 0.4, [(ttl, 14, True, NAVY)])
    text(s, 1.25, y + 0.62, 2.0, 0.3, [("вход", 10, False, GRAY)])
text(s, 3.55, 3.4, 0.9, 0.5, [("→", 26, True, RGBColor(0x9D, 0xB4, 0xD6))], align=PP_ALIGN.CENTER)
# Center: agent
card(s, 4.55, 2.05, 4.2, 3.3, NAVY, None, 0.06)
text(s, 4.75, 2.25, 3.8, 2.9, [
    ("🤖 ИИ-агент", 18, True, WHITE),
    ("", 6, False, WHITE),
    ("n8n + GigaChat", 13, False, BLUE_LIGHT),
    ("", 6, False, WHITE),
    ("Оценивает резюме", 12.5, False, BLUE_LIGHT),
    ("и принимает решение", 12.5, False, BLUE_LIGHT),
    ("", 6, False, WHITE),
    ("3–5 секунд", 15, True, WHITE),
    ("на кандидата", 11, False, MUTED),
], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 8.85, 3.4, 0.9, 0.5, [("→", 26, True, RGBColor(0x9D, 0xB4, 0xD6))], align=PP_ALIGN.CENTER)
# Right: outputs
outputs = [("👤", "Кандидату", "ответ в его канал"), ("👨‍💼", "Рекрутёру", "уведомление + список"), ("📊", "В таблицу", "лог и отчёты")]
for i, (ic, ttl, dsc) in enumerate(outputs):
    y = 1.85 + i * 1.25
    card(s, 9.85, y, 3.05, 1.0, GREEN_BG, GREEN_LINE, 0.1)
    text(s, 10.1, y + 0.2, 0.5, 0.5, [(ic, 20, False, NAVY)])
    text(s, 10.65, y + 0.18, 2.1, 0.3, [(ttl, 13.5, True, NAVY)])
    text(s, 10.65, y + 0.5, 2.1, 0.3, [(dsc, 10, False, GRAY)])
card(s, 0.45, 6.15, 12.45, 0.75, YELLOW_BG, YELLOW_LINE, 0.15)
text(s, 0.7, 6.15, 12.0, 0.75,
     [("Итог: агент берёт отклики → оценивает → отвечает кандидату, уведомляет рекрутёра и ведёт лог. Человек только подтверждает.", 13.5, False, BROWN)],
     anchor=MSO_ANCHOR.MIDDLE)
footer(s, 8)

out = r"C:\Users\Zxcvb\OneDrive\Документы\deepseek-harness\default-workspace\Презентация_схема_работы_агента.pptx"
prs.save(out)
print("Сохранено:", out, "| слайдов:", len(prs.slides))
