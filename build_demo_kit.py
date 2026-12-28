# -*- coding: utf-8 -*-
"""Демо-набор для показа клиенту: промпт + 3 резюме + сценарий."""
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x3B, 0x66)
BLUE = RGBColor(0x2F, 0x6F, 0xD0)
GRAY = RGBColor(0x55, 0x60, 0x70)

doc = Document()
st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(11)


def h(text, level=1):
    p = doc.add_heading(text, level=level)
    for r in p.runs:
        r.font.color.rgb = NAVY
    return p


def p(text, bold=False, italic=False, size=11, color=None):
    par = doc.add_paragraph()
    r = par.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    if color:
        r.font.color.rgb = color
    return par


def shade_cell(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_fill)
    tcPr.append(shd)


def code_block(text, size=9.5):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.cell(0, 0)
    shade_cell(cell, 'F2F5FA')
    cell.text = ''
    par = cell.paragraphs[0]
    run = par.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(size)
    cell.width = Cm(16)
    return t


def bullet(lead, rest=''):
    par = doc.add_paragraph(style='List Bullet')
    r = par.add_run(lead)
    r.bold = True
    if rest:
        par.add_run(rest)
    return par


# ---------- Титул ----------
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run('ДЕМО-НАБОР ДЛЯ КЛИЕНТА')
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = NAVY

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run('ИИ-агент скрининга резюме: показ за 10 минут')
r.italic = True
r.font.size = Pt(12)
r.font.color.rgb = GRAY

# ---------- Как показывать ----------
h('Как показывать (3 шага)', 1)
p('1. Открой GigaChat в браузере (новый чат).')
p('2. Вставь ПРОМПТ (ниже) целиком → отправь.')
p('3. Вставь резюме кандидата (блок 1, 2 или 3) → отправь → покажи результат клиенту.')
p('')
p('Совет: показывай на РЕЗЮМЕ КЛИЕНТА, если он их дал. Наши резюме — для запаса.', italic=True, size=10, color=GRAY)

# ---------- Промпт ----------
h('ПРОМПТ (копируй целиком)', 1)
PROMPT = (
    'Ты — опытный рекрутёр. Оцени соответствие кандидата вакансии.\n\n'
    'Правила:\n'
    '1. Оценивай только по информации из резюме. Если данных нет — считай, что критерий не подтверждён.\n'
    '2. Не учитывай пол, возраст, национальность и прочие неотносимые признаки.\n'
    '3. Будь объективен и последователен.\n\n'
    'Вакансия: Продавец-консультант.\n'
    'Требования: опыт продаж от 1 года; работа с кассой; сменный график; консультирование покупателей.\n\n'
    'Верни ТОЛЬКО валидный JSON без markdown-разметки:\n'
    '{ "total_score": 0, "matched": [], "missing": [], "red_flags": [], "action": "", "clarifying_questions": [], "summary": "" }\n\n'
    'action — строго одно из: "shortlist" (total_score >= 70), "clarify" (40–69), "reject" (< 40).\n'
    'summary — 1–2 предложения для рекрутёра.\n\n'
    'Резюме кандидата:'
)
code_block(PROMPT)

# ---------- Резюме 1 ----------
h('Резюме 1 — сильный кандидат (Мария Петрова)', 1)
code_block(
    'Мария Петрова, 8 (900) 123-45-67, m.petrova@mail.ru.\n'
    'Опыт: продавец-консультант, «Магазин одежды», март 2022 — настоящее время.\n'
    'Консультирование покупателей, работа на кассе, выкладка товара, мерчандайзинг.\n'
    'До этого: продавец, продуктовый супермаркет, 2019–2022.\n'
    'Навыки: 1С:Розница, кассовая дисциплина, мерчандайзинг, грамотная речь, консультирование.\n'
    'Образование: среднее специальное (торговое).'
)
p('Ожидаемый результат: total_score ≈ 80–90, action = shortlist.', size=10, color=GRAY)
p('Проверено: агент дал 85 баллов и shortlist.', size=10, color=RGBColor(0x1F, 0x7A, 0x4D))

# ---------- Резюме 2 ----------
h('Резюме 2 — средний кандидат (Алексей Сидоров)', 1)
code_block(
    'Алексей Сидоров, 8 (900) 987-65-43, a.sidorov@mail.ru.\n'
    'Опыт: продавец, «Магазин техники», январь 2024 — настоящее время.\n'
    'Продажи бытовой техники, консультирование.\n'
    'Навыки: продажи, работа с клиентами.\n'
    'Образование: высшее.'
)
p('Ожидаемый результат: total_score ≈ 45–65, action = clarify (опыт меньше года, навыков мало).', size=10, color=GRAY)

# ---------- Резюме 3 ----------
h('Резюме 3 — нерелевантный кандидат (Ольга Кузнецова)', 1)
code_block(
    'Ольга Кузнецова, 8 (900) 111-22-33, o.kuznecova@mail.ru.\n'
    'Опыт: бухгалтер, ООО «Ромашка», июнь 2018 — настоящее время.\n'
    'Ведение бухгалтерского и налогового учёта.\n'
    'Навыки: 1С:Бухгалтерия, налоговая отчётность.\n'
    'Образование: высшее (экономическое).'
)
p('Ожидаемый результат: total_score < 40, action = reject (другой профиль).', size=10, color=GRAY)

# ---------- Что говорить ----------
h('Что говорить клиенту (шпаргалка)', 1)
bullet('«Смотрите: агент за 3 секунды оценил кандидата — ', '85 баллов, рекомендует пригласить. Рекрутёру остаётся только проверить.»')
bullet('«На потоке 100 резюме в неделю это экономит ', '2–3 часа рекрутёра ежедневно.»')
bullet('«Ответ кандидату — ', 'за минуты вместо дней, скрининг быстрее на 60–80%.»')
bullet('«Финальное решение — ', 'за вашим рекрутёром, агент только готовит короткий список.»')
bullet('«Данные — ', 'по 152-ФЗ, GigaChat размещён в РФ.»')

# ---------- Если резюме клиента ----------
h('Если клиент дал свои резюме', 1)
p('1. Вставь промпт (выше).')
p('2. Замени текст после «Резюме кандидата:» на резюме клиента.')
p('3. Отправь — покажи результат.')
p('4. Можно поменять в промпте вакансию и требования на вакансию клиента.')

# ---------- Вопросы ----------
h('Частые вопросы клиента', 1)
t = doc.add_table(rows=1, cols=2)
t.style = 'Table Grid'
hdr = t.rows[0].cells
hdr[0].text = 'Вопрос'
hdr[1].text = 'Ответ'
for c in hdr:
    for par in c.paragraphs:
        for run in par.runs:
            run.bold = True
qa = [
    ('А если ИИ ошибётся?', 'Агент готовит короткий список, финальное решение — за рекрутёром. Первый месяц дорабатываем бесплатно.'),
    ('Сколько стоит?', 'Настройка от 30 000 ₽ + подписка от 8 000 ₽/мес. Для пилота — скидка 50%.'),
    ('Данные конфиденциальны?', 'GigaChat размещён в РФ, работаем по 152-ФЗ, данные не уходят за рубеж.'),
    ('У нас есть ATS', 'Отлично — подключаемся поверх, не заменяем вашу систему.'),
]
for q, a in qa:
    row = t.add_row().cells
    row[0].text = q
    row[1].text = a

# ---------- Fallback ----------
h('Если что-то пошло не так', 1)
p('• Интернет/сервис подвёл → покажи сохранённый пример: «Мария Петрова → 85 баллов → shortlist».')
p('• Клиент не дал резюме → используй блоки 1–3 из этого набора.')
p('• Не открывается GigaChat → открой ChatGPT и вставь тот же промпт (структура ответа та же).')

doc.save(r"C:\Users\Zxcvb\OneDrive\Документы\deepseek-harness\default-workspace\Демо-набор_для_клиента.docx")
print("Сохранено.")
