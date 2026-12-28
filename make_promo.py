# -*- coding: utf-8 -*-
"""Промо-картинка AI HR Agent для отправки клиентам (1600x1200)."""
from PIL import Image, ImageDraw, ImageFont
import os

W, H = 1600, 1200
BG = (244, 246, 250)
NAVY = (31, 59, 102)
BLUE = (47, 111, 208)
GREEN = (42, 157, 92)
TEXT = (34, 49, 74)
MUTED = (107, 122, 144)
CARD = (255, 255, 255)
BORDER = (220, 227, 238)
WHITE = (255, 255, 255)
LIGHT_BLUE = (157, 180, 214)


def font(name, size):
    base = r"C:\Windows\Fonts"
    files = {"bold": "segoeuib.ttf", "semi": "seguisb.ttf",
             "regular": "segoeui.ttf", "light": "segoeuil.ttf"}
    return ImageFont.truetype(os.path.join(base, files.get(name, "segoeui.ttf")), size)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)


def rrect(box, radius, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text(x, y, s, f, fill, anchor="la"):
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)


def check_mark(cx, cy, size, color=WHITE, width=3):
    d.line((cx - size, cy, cx - size * 0.25, cy + size * 0.7), fill=color, width=width)
    d.line((cx - size * 0.25, cy + size * 0.7, cx + size, cy - size * 0.8), fill=color, width=width)


def triangle(cx, cy, size, color=WHITE):
    d.polygon([(cx - size * 0.6, cy - size), (cx - size * 0.6, cy + size),
               (cx + size * 0.9, cy)], fill=color)


# ---------- шапка ----------
d.rectangle((0, 0, W, 150), fill=NAVY)
d.ellipse((60, 36, 140, 116), fill=BLUE)
text(100, 76, "AI", font("bold", 38), WHITE, anchor="mm")
text(168, 44, "AI HR Agent", font("bold", 54), WHITE)
text(170, 108, "ИИ-агент для найма: поиск, отбор, приглашения", font("regular", 23), LIGHT_BLUE)
rrect((1240, 50, 1540, 104), 27, (42, 74, 122))
text(1390, 77, "Установка за 5 минут", font("semi", 21), WHITE, anchor="mm")

# ---------- заголовок ----------
text(60, 182, "Агент, который сам находит", font("bold", 52), NAVY)
text(60, 246, "и отбирает кандидатов", font("bold", 52), NAVY)
text(60, 322, "Ищет резюме на HeadHunter · оценивает через GigaChat · отправляет приглашения на собеседование",
     font("regular", 22), MUTED)

# ---------- левая колонка: функции ----------
text(60, 380, "Что делает агент", font("bold", 30), NAVY)
features = [
    ("H", "Поиск резюме на HeadHunter", "регион, опыт, зарплата, тип занятости"),
    ("G", "Оценка через GigaChat", "0–100 баллов за 3–5 секунд на кандидата"),
    ("@", "Приглашения на собеседование", "автоматически, если оценка выше порога"),
    ("R", "Ответы кандидатам на email", "приглашение, уточнение или отказ — за час"),
    ("!", "Уведомления рекрутёру", "короткий список и статусы на почту"),
]
y = 430
for i, (icon, title, desc) in enumerate(features):
    rrect((60, y, 800, y + 100), 16, CARD, BORDER, 2)
    color = BLUE if i % 2 == 0 else GREEN
    rrect((80, y + 22, 136, y + 78), 14, color)
    text(108, y + 50, icon, font("bold", 28), WHITE, anchor="mm")
    text(156, y + 18, title, font("semi", 22), TEXT)
    text(156, y + 50, desc, font("regular", 17), MUTED)
    y += 112

# ---------- цифры (полная ширина) ----------
stats = [
    ("60–80%", "быстрее скрининг"),
    ("2–3 часа", "экономии в день"),
    ("24/7", "без выходных"),
    ("5 минут", "установка"),
]
sy, sh = 1002, 76
sw = (1540 - 60 - 3 * 20) / 4
for i, (num, cap) in enumerate(stats):
    x = 60 + i * (sw + 20)
    rrect((x, sy, x + sw, sy + sh), 14, CARD, BORDER, 2)
    text(x + sw / 2, sy + 24, num, font("bold", 27), NAVY, anchor="mm")
    text(x + sw / 2, sy + 55, cap, font("regular", 15), MUTED, anchor="mm")

# ---------- правая колонка: макет приложения ----------
text(860, 380, "Как это выглядит", font("bold", 30), NAVY)
rrect((860, 430, 1540, 960), 18, CARD, BORDER, 2)
# заголовок окна
d.rounded_rectangle((860, 430, 1540, 480), 18, fill=NAVY)
d.rectangle((860, 462, 1540, 480), fill=NAVY)
text(880, 452, "AI HR Agent", font("semi", 19), WHITE, anchor="lm")
d.ellipse((1458, 448, 1468, 458), fill=(127, 212, 160))
text(1476, 454, "Готово", font("regular", 14), (127, 212, 160), anchor="lm")
# вкладки
d.rectangle((860, 480, 1540, 524), fill=(238, 243, 251))
text(880, 502, "Настройки", font("regular", 15), MUTED, anchor="lm")
text(985, 502, "Автописк", font("semi", 15), NAVY, anchor="lm")
d.line((973, 520, 1063, 520), fill=BLUE, width=3)
text(1090, 502, "Лог", font("regular", 15), MUTED, anchor="lm")

rows = [
    ("Поисковый запрос", "продавец-консультант"),
    ("Регион", "Пензенская область"),
    ("Город", "Пенза"),
    ("Порог приглашения", "70"),
    ("Резюме за цикл", "5"),
]
ry = 540
for label, value in rows:
    text(880, ry + 17, label, font("regular", 14), MUTED, anchor="lm")
    rrect((1080, ry, 1520, ry + 34), 8, (251, 252, 254), BORDER, 1)
    text(1092, ry + 17, value, font("regular", 14), TEXT, anchor="lm")
    ry += 46

# чекбоксы
for i, label in enumerate(["Авто-приглашения", "Dry-run"]):
    cx = 880 + i * 300
    rrect((cx, 770, cx + 22, 792), 5, BLUE)
    check_mark(cx + 11, 781, 6, WHITE, 2)
    text(cx + 32, 782, label, font("regular", 14), TEXT, anchor="lm")

# лог-блок
rrect((880, 806, 1200, 890), 12, (15, 27, 46))
text(896, 822, "10 резюме проверено", font("regular", 13), (127, 212, 160))
text(896, 842, "3 приглашения отправлено", font("regular", 13), LIGHT_BLUE)
text(896, 862, "оценка 85 → shortlist", font("regular", 12), (127, 160, 210))

# кнопка Старт
rrect((1230, 812, 1520, 884), 14, GREEN)
triangle(1300, 848, 13, WHITE)
text(1370, 848, "Старт", font("bold", 21), WHITE, anchor="mm")

# ---------- CTA ----------
rrect((60, 1096, 1540, 1180), 18, NAVY)
text(90, 1138, "Демо за 15 минут — покажем на ваших резюме", font("semi", 24), WHITE, anchor="lm")
text(930, 1138, "Илья Жирнов · +7 937 410-16-89 · @iliazshirnov",
     font("regular", 20), LIGHT_BLUE, anchor="lm")

out = r"C:\Users\Zxcvb\OneDrive\Документы\deepseek-harness\default-workspace\Презентация_AI_HR_Agent.png"
img.save(out, "PNG", optimize=True)
print("Сохранено:", out, os.path.getsize(out) // 1024, "КБ")
