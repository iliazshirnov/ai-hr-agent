# -*- coding: utf-8 -*-
"""Видео-презентация AI HR Agent v6: без мерцания + нейроголос Svetlana (с повторами)."""
import asyncio
import hashlib
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave

import edge_tts
import imageio_ffmpeg
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1280, 720, 30
SR = 24000
BG = (244, 246, 250)
NAVY = (31, 59, 102)
NAVY_DARK = (20, 41, 74)
BLUE = (47, 111, 208)
GREEN = (42, 157, 92)
RED = (176, 58, 36)
TEXT = (34, 49, 74)
MUTED = (107, 122, 144)
CARD = (255, 255, 255)
BORDER = (220, 227, 238)
WHITE = (255, 255, 255)
LIGHT = (157, 180, 214)
OUT_DIR = r"C:\Users\Zxcvb\OneDrive\Документы\deepseek-harness\default-workspace"
CACHE_DIR = os.path.join(OUT_DIR, ".tts_cache")
VOICE = "ru-RU-SvetlanaNeural"
RATE = "-4%"

SCENE_TEXTS = [
    "Знакомьтесь: AI HR Agent. ИИ-агент, который берёт рутину найма на себя.",
    "Каждый день рекрутёр получает десятки резюме. На разбор уходят часы. "
    "Сильные кандидаты уходят к тем, кто ответил первым.",
    "Агент ищет резюме на Хедхантере, оценивает кандидатов через ГигаЧат за секунды "
    "и сам отправляет приглашения на собеседование.",
    "Настраивается один раз: регион, опыт, зарплата. "
    "Дальше работает сам, двадцать четыре на семь.",
    "Результат: скрининг быстрее на шестьдесят-восемьдесят процентов. Установка — пять минут.",
    "Покажем демо за пятнадцать минут на ваших резюме. Илья Жирнов. До связи!",
]
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text):
    parts = [p.strip() for p in SENT_SPLIT.split(text) if p.strip()]
    return parts or [text]


def font(kind, size):
    base = r"C:\Windows\Fonts"
    files = {"bold": "segoeuib.ttf", "semi": "seguisb.ttf",
             "regular": "segoeui.ttf", "light": "segoeuil.ttf"}
    return ImageFont.truetype(os.path.join(base, files.get(kind, "segoeui.ttf")), size)


def gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        d.line((0, y, w, y), fill=c)
    return img


def rrect(d, box, r, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def check_mark(d, cx, cy, size, color=WHITE, width=3):
    d.line((cx - size, cy, cx - size * 0.25, cy + size * 0.7), fill=color, width=width)
    d.line((cx - size * 0.25, cy + size * 0.7, cx + size, cy - size * 0.8), fill=color, width=width)


def triangle(d, cx, cy, size, color=WHITE):
    d.polygon([(cx - size * 0.6, cy - size), (cx - size * 0.6, cy + size),
               (cx + size * 0.9, cy)], fill=color)


def slide1():
    img = gradient(W, H, NAVY, NAVY_DARK)
    d = ImageDraw.Draw(img)
    cx = W // 2
    d.ellipse((cx - 58, 130, cx + 58, 246), fill=BLUE)
    d.text((cx, 189), "AI", font=font("bold", 52), fill=WHITE, anchor="mm")
    d.text((cx, 330), "AI HR Agent", font=font("bold", 76), fill=WHITE, anchor="mm")
    d.text((cx, 410), "ИИ-агент для найма", font=font("regular", 30), fill=LIGHT, anchor="mm")
    d.text((cx, 452), "поиск · отбор · приглашения", font=font("light", 22), fill=(120, 150, 195), anchor="mm")
    rrect(d, (cx - 180, 560, cx + 180, 610), 25, (42, 74, 122))
    d.text((cx, 585), "Видео-презентация", font=font("semi", 20), fill=LIGHT, anchor="mm")
    return img


def slide2():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 80), "Знакомая картина?", font=font("bold", 46), fill=NAVY)
    d.text((80, 146), "Каждый день одно и то же:", font=font("regular", 22), fill=MUTED)
    cards = [
        ("100+ резюме в неделю", "на одну вакансию — продавцы, кассиры, менеджеры"),
        ("2–3 часа в день", "уходят только на первичный разбор и ответы"),
        ("Сильные уходят первыми", "кто ответил раньше — того и кандидат"),
    ]
    y = 210
    for title, desc in cards:
        rrect(d, (80, y, 1200, y + 110), 16, CARD, BORDER, 2)
        d.rectangle((80, y + 18, 88, y + 92), fill=RED)
        d.text((115, y + 22), title, font=font("bold", 28), fill=TEXT)
        d.text((115, y + 66), desc, font=font("regular", 19), fill=MUTED)
        y += 130
    return img


def slide3():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 70), "Как это работает", font=font("bold", 46), fill=NAVY)
    d.text((80, 134), "Три шага — без участия рекрутёра", font=font("regular", 22), fill=MUTED)
    steps = [
        ("1", "Ищет резюме", "HeadHunter:\nрегион, опыт,\nзарплата", BLUE),
        ("2", "Оценивает", "GigaChat:\n0–100 баллов\nза 3–5 секунд", BLUE),
        ("3", "Приглашает", "сам отправляет\nприглашение\nна собеседование", GREEN),
    ]
    x = 80
    for i, (num, title, desc, color) in enumerate(steps):
        rrect(d, (x, 190, x + 340, 450), 18, CARD, BORDER, 2)
        d.ellipse((x + 24, 214, x + 84, 274), fill=color)
        d.text((x + 54, 244), num, font=font("bold", 30), fill=WHITE, anchor="mm")
        d.text((x + 24, 300), title, font=font("bold", 26), fill=TEXT)
        d.multiline_text((x + 24, 348), desc, font=font("regular", 18), fill=MUTED, spacing=6)
        x += 380
        if i < 2:
            d.text((x - 38, 300), "→", font=font("bold", 38), fill=(157, 180, 214))
    rrect(d, (340, 500, 940, 556), 28, (232, 240, 252))
    d.text((640, 528), "Всё автоматически, 24/7 — без выходных", font=font("semi", 22), fill=NAVY, anchor="mm")
    return img


DEMO_X, DEMO_Y, DEMO_W, DEMO_H = 150, 130, 980, 500
FIELDS = [
    ("Поисковый запрос", "продавец-консультант", 0.6),
    ("Регион", "Пензенская область", 2.2),
    ("Город", "Пенза", 3.4),
    ("Порог приглашения", "70", 4.1),
    ("Резюме за цикл", "5", 4.5),
]
LOG_LINES = [
    ("10 резюме проверено", 6.6, (127, 212, 160)),
    ("оценка 85 → shortlist", 8.2, LIGHT),
    ("3 приглашения отправлено", 9.8, (127, 212, 160)),
]


def demo_frame(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 44), "Как это выглядит", font=font("bold", 40), fill=NAVY)
    x, y, w, h = DEMO_X, DEMO_Y, DEMO_W, DEMO_H
    rrect(d, (x, y, x + w, y + h), 18, CARD, BORDER, 2)
    d.rounded_rectangle((x, y, x + w, y + 56), 18, fill=NAVY)
    d.rectangle((x, y + 36, x + w, y + 56), fill=NAVY)
    d.text((x + 20, y + 28), "AI HR Agent", font=font("semi", 18), fill=WHITE, anchor="lm")
    d.ellipse((x + w - 110, y + 22, x + w - 100, y + 32), fill=(127, 212, 160))
    d.text((x + w - 92, y + 28), "Готово", font=font("regular", 13), fill=(127, 212, 160), anchor="lm")
    d.rectangle((x, y + 56, x + w, y + 96), fill=(238, 243, 251))
    d.text((x + 20, y + 76), "Настройки", font=font("regular", 14), fill=MUTED, anchor="lm")
    d.text((x + 120, y + 76), "Автописк", font=font("semi", 14), fill=NAVY, anchor="lm")
    d.line((x + 112, y + 92, x + 196, y + 92), fill=BLUE, width=3)
    d.text((x + 225, y + 76), "Лог", font=font("regular", 14), fill=MUTED, anchor="lm")

    for i, (label, value, start) in enumerate(FIELDS):
        ry = y + 116 + i * 52
        d.text((x + 24, ry + 16), label, font=font("regular", 14), fill=MUTED, anchor="lm")
        rrect(d, (x + 300, ry, x + w - 24, ry + 34), 8, (251, 252, 254), BORDER, 1)
        if t >= start:
            n = min(len(value), int((t - start) / 0.045) + 1)
            d.text((x + 314, ry + 17), value[:n], font=font("regular", 14), fill=TEXT, anchor="lm")

    cb_y = y + 112 + len(FIELDS) * 52
    for i, label in enumerate(["Авто-приглашения", "Dry-run"]):
        cx = x + 24 + i * 300
        on = (t >= 5.4) if i == 0 else True
        if on:
            rrect(d, (cx, cb_y, cx + 22, cb_y + 22), 5, BLUE)
            check_mark(d, cx + 11, cb_y + 11, 6, WHITE, 2)
        else:
            rrect(d, (cx, cb_y, cx + 22, cb_y + 22), 5, CARD, BORDER, 2)
        d.text((cx + 32, cb_y + 11), label, font=font("regular", 14), fill=TEXT, anchor="lm")

    rx, ry = x + 24, cb_y + 60
    rrect(d, (rx, ry, rx + 420, ry + 100), 12, (15, 27, 46))
    for j, (line, at, color) in enumerate(LOG_LINES):
        if t >= at:
            d.text((rx + 16, ry + 18 + j * 26), line, font=font("regular", 15), fill=color)

    bx, by = x + w - 300, ry + 10
    pulse = 0.5 + 0.5 * math.sin(max(0.0, t - 5.4) * 4.0) if t >= 5.4 else 0.0
    g = tuple(int(GREEN[i] + (BLUE[i] - GREEN[i]) * 0.2 * pulse) for i in range(3))
    rrect(d, (bx, by, bx + 250, by + 64), 14, g)
    triangle(d, bx + 60, by + 32, 14, WHITE)
    d.text((bx + 120, by + 32), "Старт", font=font("bold", 22), fill=WHITE, anchor="mm")
    return img


def slide5():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 70), "Результат", font=font("bold", 46), fill=NAVY)
    d.text((80, 134), "Что меняется для рекрутёра", font=font("regular", 22), fill=MUTED)
    stats = [("60–80%", "быстрее скрининг", GREEN), ("2–3 часа", "экономии в день", BLUE),
             ("24/7", "работает без выходных", BLUE), ("5 минут", "установка", GREEN)]
    x = 80
    for num, cap, color in stats:
        rrect(d, (x, 200, x + 270, 400), 18, CARD, BORDER, 2)
        d.text((x + 135, 268), num, font=font("bold", 44), fill=color, anchor="mm")
        d.text((x + 135, 330), cap, font=font("regular", 16), fill=MUTED, anchor="mm")
        x += 285
    rrect(d, (80, 450, 1200, 510), 30, (232, 240, 252))
    d.text((640, 480), "Рекрутёр только подтверждает решения — агент делает всё сам",
           font=font("semi", 21), fill=NAVY, anchor="mm")
    return img


def slide6():
    img = gradient(W, H, NAVY, NAVY_DARK)
    d = ImageDraw.Draw(img)
    cx = W // 2
    d.text((cx, 180), "Демо за 15 минут", font=font("bold", 58), fill=WHITE, anchor="mm")
    d.text((cx, 250), "Покажем на ваших реальных резюме", font=font("regular", 26), fill=LIGHT, anchor="mm")
    rrect(d, (cx - 380, 350, cx + 380, 410), 30, (42, 74, 122))
    d.text((cx, 380), "Илья Жирнов · +7 937 410-16-89 · @iliazshirnov",
           font=font("regular", 21), fill=WHITE, anchor="mm")
    d.text((cx, 500), "AI HR Agent", font=font("semi", 26), fill=(120, 150, 195), anchor="mm")
    d.text((cx, 560), "Установка за 5 минут · работает 24/7", font=font("light", 18),
           fill=(100, 130, 175), anchor="mm")
    return img


STATIC = [slide1(), slide2(), slide3(), None, slide5(), slide6()]
RENDERERS = [lambda t: STATIC[0], lambda t: STATIC[1], lambda t: STATIC[2],
             demo_frame, lambda t: STATIC[4], lambda t: STATIC[5]]


def ken_burns(img, progress):
    z = 1.0 + 0.05 * progress
    inv = 1.0 / z
    cx, cy = W / 2.0, H / 2.0
    return img.transform(
        (W, H), Image.AFFINE,
        (inv, 0.0, cx - cx * inv, 0.0, inv, cy - cy * inv),
        resample=Image.BICUBIC,
    )


def render_at(idx, t, dur):
    """Кадр слайда idx в момент t (с учётом зума)."""
    img = RENDERERS[idx](t)
    if idx != 3:
        img = ken_burns(img, min(1.0, max(0.0, t / max(0.1, dur))))
    return img


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------- озвучка: edge-tts с кешем и повторами, gTTS как запасной ----------
def cache_path(text):
    h = hashlib.md5(("edge|" + VOICE + "|" + RATE + "|" + text).encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, h + ".mp3")


async def try_edge(text, path):
    try:
        c = edge_tts.Communicate(text, VOICE, rate=RATE)
        await asyncio.wait_for(c.save(path), timeout=30)
        return os.path.getsize(path) > 2000
    except Exception:
        return False


def synth_all(sentences):
    os.makedirs(CACHE_DIR, exist_ok=True)
    results = {}
    pending = []
    for s in sentences:
        p = cache_path(s)
        if os.path.exists(p) and os.path.getsize(p) > 2000:
            results[s] = p
        else:
            pending.append(s)

    # несколько раундов: чем дольше, тем больше пауза
    rounds = [(0.0, 6), (6.0, 12), (15.0, 20), (30.0, 30), (45.0, 45)]
    for rnd, (gap, tries) in enumerate(rounds, start=1):
        if not pending:
            break
        print(f"   раунд {rnd}: осталось {len(pending)}", flush=True)
        still = []
        for i, s in enumerate(pending):
            p = cache_path(s)
            ok = False
            for attempt in range(tries):
                ok = asyncio.run(try_edge(s, p))
                if ok:
                    break
                asyncio.run(asyncio.sleep(gap if gap else 0.5))
            if ok:
                results[s] = p
                print(f"     ok: {s[:40]}...", flush=True)
            else:
                still.append(s)
            asyncio.run(asyncio.sleep(max(0.5, gap)))
        pending = still

    # запасной вариант для упрямых фраз
    for s in pending:
        p = cache_path(s)
        try:
            gTTS(s, lang="ru", slow=False).save(p)
            if os.path.getsize(p) > 2000:
                results[s] = p
                print(f"     gTTS-запасной: {s[:40]}...", flush=True)
        except Exception as e:
            print(f"     не удалось: {s[:40]}... {e}", flush=True)
    return results


def decode_pcm(ffmpeg, path):
    out = subprocess.run([
        ffmpeg, "-v", "quiet", "-i", path,
        "-af", "highpass=f=70",
        "-f", "s16le", "-acodec", "pcm_s16le", "-ar", str(SR), "-ac", "1", "-",
    ], check=True, stdout=subprocess.PIPE)
    return out.stdout


def main():
    tmpdir = tempfile.mkdtemp(prefix="aihr_video_")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    try:
        print("1/4 Озвучка (Svetlana, нейроголос, с повторами)...", flush=True)
        all_sentences = []
        for text in SCENE_TEXTS:
            all_sentences.extend(split_sentences(text))
        files = synth_all(all_sentences)
        missing = [s for s in all_sentences if s not in files]
        if missing:
            print(f"   ВНИМАНИЕ: без озвучки {len(missing)} фраз", flush=True)

        scene_pcms = []
        for i, text in enumerate(SCENE_TEXTS, start=1):
            pcm = bytearray()
            for sentence in split_sentences(text):
                p = files.get(sentence)
                if p and os.path.getsize(p) > 2000:
                    pcm.extend(decode_pcm(ffmpeg, p))
                    pcm.extend(b"\x00\x00" * int(0.18 * SR))
            scene_pcms.append(bytes(pcm))
            print(f"   сцена {i}: {len(pcm) / 2 / SR:.1f} сек", flush=True)

        audio_lens = [len(p) / 2 / SR for p in scene_pcms]
        durations = [max(3.5, a + 1.1) for a in audio_lens]
        print("   аудио:", round(sum(audio_lens), 1), "сек | видео:", round(sum(durations), 1), flush=True)

        print("2/4 Рендер кадров (без мерцания)...", flush=True)
        video_tmp = os.path.join(tmpdir, "video.mp4")
        proc = subprocess.Popen([
            ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
            "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium",
            "-crf", "21", "-pix_fmt", "yuv420p", video_tmp,
        ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        black = Image.new("RGB", (W, H), (0, 0, 0))
        fade_frames = int(0.8 * FPS)
        prev_end = None
        for idx, dur in enumerate(durations):
            n = int(round(dur * FPS))
            # последний кадр предыдущего слайда — ровно таким, каким он был показан
            for i in range(n):
                t = i / FPS
                img = render_at(idx, t, dur)
                if i < fade_frames:
                    src = prev_end if prev_end is not None else black
                    img = Image.blend(src, img, smoothstep((i + 1) / fade_frames))
                proc.stdin.write(img.tobytes())
            prev_end = render_at(idx, dur - 1.0 / FPS, dur)
            print(f"   сцена {idx + 1}/{len(durations)}: {dur:.1f} сек", flush=True)
        proc.stdin.close()
        proc.wait()

        print("3/4 Сборка звуковой дорожки...", flush=True)
        total_samples = int(sum(durations) * SR) + SR
        buffer = bytearray(total_samples * 2)
        pos = 0.0
        for pcm, dur in zip(scene_pcms, durations):
            offset = int((pos + 0.35) * SR) * 2
            end = offset + len(pcm)
            if end > len(buffer):
                buffer.extend(bytes(end - len(buffer)))
            buffer[offset:end] = pcm
            pos += dur

        wav_path = os.path.join(tmpdir, "audio.wav")
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(bytes(buffer))

        print("4/4 Финальная сборка...", flush=True)
        out_path = os.path.join(OUT_DIR, "Презентация_AI_HR_Agent.mp4")
        subprocess.run([
            ffmpeg, "-y", "-i", video_tmp, "-i", wav_path,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", out_path,
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        size = os.path.getsize(out_path) / 1024 / 1024
        print(f"Готово: {out_path} | {size:.1f} МБ | {sum(durations):.1f} сек", flush=True)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
