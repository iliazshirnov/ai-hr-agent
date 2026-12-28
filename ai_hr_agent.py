# -*- coding: utf-8 -*-
"""
AI HR Agent — настольное приложение для автоматизации скрининга резюме.

Что делает:
  - проверяет почту (IMAP) на новые письма с резюме;
  - оценивает кандидатов через GigaChat (0–100 + решение);
  - в режиме dry-run показывает черновики ответов, ничего не отправляя;
  - в рабочем режиме отвечает кандидатам (SMTP) и ведёт лог.

Запуск: python ai_hr_agent.py
Сборка: python -m PyInstaller --onefile --noconsole --name "AI-HR-Agent" ai_hr_agent.py
"""
import base64
import csv
import email
import imaplib
import json
import os
import queue
import re
import smtplib
import ssl
import subprocess
import sys
import threading
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from email.header import decode_header
from email.mime.text import MIMEText
from email.utils import parseaddr

APP_NAME = "AI-HR-Agent"
CONFIG_NAME = "config.json"
LOG_NAME = "log.csv"
APP_DIR = None


def _candidate_dirs():
    """Возможные папки данных: берём первую, куда реально можно писать."""
    cands = []
    home = os.environ.get("AIHRAGENT_HOME")
    if home:
        cands.append(home)
    for env in ("APPDATA", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            cands.append(os.path.join(base, "AIHRagent"))
    if getattr(sys, "frozen", False):
        cands.append(os.path.join(os.path.dirname(sys.executable), "AIHRagent_data"))
    else:
        cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "AIHRagent_data"))
    cands.append(os.path.join(os.environ.get("TEMP", os.path.expanduser("~")), "AIHRagent"))
    return cands


def ensure_app_dir():
    global APP_DIR
    if APP_DIR and os.path.isdir(APP_DIR):
        return APP_DIR
    for cand in _candidate_dirs():
        try:
            os.makedirs(cand, exist_ok=True)
            probe = os.path.join(cand, ".write_test")
            with open(probe, "w", encoding="utf-8") as f:
                f.write("ok")
            os.remove(probe)
            APP_DIR = cand
            return APP_DIR
        except Exception:
            continue
    raise RuntimeError("Не удалось найти папку для данных — проверьте права доступа")


def config_path():
    return os.path.join(ensure_app_dir(), CONFIG_NAME)


def data_file(name):
    """Путь к файлу данных (работает и в exe, и из исходников)."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        return os.path.join(base, name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), name)


def load_hh_areas():
    """Справочник регионов и городов HH."""
    try:
        with open(data_file("hh_areas.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def log_path():
    return os.path.join(ensure_app_dir(), LOG_NAME)


def state_path():
    return os.path.join(ensure_app_dir(), "processed.json")


def load_processed():
    try:
        with open(state_path(), "r", encoding="utf-8") as f:
            return set(json.load(f).get("uids", []))
    except Exception:
        return set()


def save_processed(uids):
    try:
        with open(state_path(), "w", encoding="utf-8") as f:
            json.dump({"uids": sorted(uids)[-2000:]}, f)
    except Exception:
        pass

DEFAULT_CONFIG = {
    "email": "",
    "password": "",
    "imap_host": "imap.gmail.com",
    "smtp_host": "smtp.gmail.com",
    "gigachat_client_id": "",
    "gigachat_client_secret": "",
    "vacancy": "Продавец-консультант",
    "requirements": "опыт продаж от 1 года; работа с кассой; сменный график; консультирование покупателей",
    "check_interval_min": 5,
    "dry_run": True,
    "auto_send": False,
    "max_per_cycle": 5,
    "recruiter_email": "",
    "recruiter_notify": True,
    "hh_enabled": False,
    "hh_client_id": "",
    "hh_client_secret": "",
    "hh_access_token": "",
    "hh_max_per_cycle": 5,
    "hh_search_enabled": False,
    "hh_search_query": "",
    "hh_search_area": "71",
    "hh_search_area_name": "Пензенская область / Пенза",
    "hh_search_experience": "",
    "hh_search_salary_from": "",
    "hh_search_salary_to": "",
    "hh_search_currency": "RUR",
    "hh_search_order": "relevance",
    "hh_search_employment": "",
    "hh_respond_chat": False,
    "hh_search_per_page": 5,
    "hh_vacancy_id": "",
    "hh_invite_score": 70,
    "hh_auto_invite": True,
    "hh_invite_message": (
        "Здравствуйте! Меня зовут Илья Жирнов. Мы рассмотрели ваше резюме и хотели бы пригласить вас "
        "на собеседование по вакансии «{vacancy}». Подскажите, пожалуйста, удобно ли вам на этой неделе? "
        "Собеседование занимает около 30 минут."
    ),
}

# ---------------------------------------------------------------- config
def load_config():
    cfg = dict(DEFAULT_CONFIG)
    path = config_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
        except Exception:
            pass
    return cfg


def save_config(cfg):
    with open(config_path(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- http
def _ssl_context_unverified():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def http_post(url, data, headers, timeout=60):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context_unverified()) as r:
        return r.status, r.read().decode("utf-8", errors="ignore")


# ---------------------------------------------------------------- GigaChat
def gigachat_token(cfg):
    cid = cfg["gigachat_client_id"].strip()
    sec = cfg["gigachat_client_secret"].strip()
    if not cid or not sec:
        raise RuntimeError("Не заданы Client ID / Client Secret GigaChat")
    auth = base64.b64encode(f"{cid}:{sec}".encode("utf-8")).decode("ascii")
    headers = {
        "Authorization": "Basic " + auth,
        "RqUID": str(uuid.uuid4()),
        "Content-Type": "application/x-www-form-urlencoded",
    }
    status, body = http_post(
        "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        b"scope=GIGACHAT_API_PERS",
        headers,
        timeout=30,
    )
    if status != 200:
        raise RuntimeError(f"GigaChat OAuth: HTTP {status}: {body[:200]}")
    return json.loads(body)["access_token"]


def build_prompt(cfg, resume_text):
    return (
        "Ты — опытный рекрутёр. Оцени соответствие кандидата вакансии.\n\n"
        "Правила:\n"
        "1. Оценивай только по информации из резюме. Если данных нет — считай, что критерий не подтверждён.\n"
        "2. Не учитывай пол, возраст, национальность и прочие неотносимые признаки.\n\n"
        f"Вакансия: {cfg['vacancy']}.\n"
        f"Требования: {cfg['requirements']}.\n\n"
        "Верни ТОЛЬКО валидный JSON без markdown-разметки:\n"
        '{"total_score": 0, "matched": [], "missing": [], "red_flags": [], '
        '"action": "", "clarifying_questions": [], "summary": ""}\n'
        'action — строго одно из: "shortlist" (total_score >= 70), "clarify" (40–69), "reject" (< 40).\n\n'
        "Резюме кандидата:\n" + resume_text[:12000]
    )


def gigachat_score(cfg, resume_text, token=None):
    if token is None:
        token = gigachat_token(cfg)
    payload = json.dumps({
        "model": "GigaChat",
        "temperature": 0,
        "messages": [{"role": "user", "content": build_prompt(cfg, resume_text)}],
    }).encode("utf-8")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    status, body = http_post(
        "https://gigachat.devices.sberbank.ru/api/v1/chat/completions", payload, headers
    )
    if status != 200:
        raise RuntimeError(f"GigaChat chat: HTTP {status}: {body[:200]}")
    j = json.loads(body)
    reply = j["choices"][0]["message"]["content"]
    return parse_llm_json(reply), reply


def parse_llm_json(reply):
    cleaned = re.sub(r"```(?:json)?", "", reply).strip()
    m = re.search(r"\{.*\}", cleaned, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


# ---------------------------------------------------------------- email
def _decode_header(value):
    out = []
    for part, enc in decode_header(value or ""):
        if isinstance(part, bytes):
            out.append(part.decode(enc or "utf-8", errors="ignore"))
        else:
            out.append(part)
    return "".join(out)


def _strip_html(html):
    text = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    return re.sub(r"[ \t]+", " ", text)


def message_body_text(msg):
    parts = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp:
                continue
            if ctype == "text/plain":
                try:
                    parts.append(part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8", errors="ignore"))
                except Exception:
                    pass
            elif ctype == "text/html" and not parts:
                try:
                    parts.append(_strip_html(part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8", errors="ignore")))
                except Exception:
                    pass
    else:
        try:
            parts.append(msg.get_payload(decode=True).decode(
                msg.get_content_charset() or "utf-8", errors="ignore"))
        except Exception:
            pass
    return "\n".join(parts).strip()


def attachments_text(msg):
    texts = []
    for part in msg.walk():
        filename = _decode_header(part.get_filename() or "")
        if not filename:
            continue
        low = filename.lower()
        payload = part.get_payload(decode=True)
        if not payload:
            continue
        try:
            if low.endswith(".txt"):
                texts.append(payload.decode("utf-8", errors="ignore"))
            elif low.endswith(".pdf"):
                try:
                    import io
                    from pypdf import PdfReader
                    reader = PdfReader(io.BytesIO(payload))
                    texts.append("\n".join((p.extract_text() or "") for p in reader.pages))
                except Exception:
                    pass
            elif low.endswith(".docx"):
                try:
                    import io
                    import docx
                    d = docx.Document(io.BytesIO(payload))
                    texts.append("\n".join(p.text for p in d.paragraphs))
                except Exception:
                    pass
        except Exception:
            pass
    return "\n".join(t for t in texts if t).strip()


# ---------------------------------------------------------------- actions
def draft_reply(cfg, action, name, clarifying=None):
    sign = (
        f"\n\nС уважением,\n{cfg.get('sender_name') or 'HR-отдел'}\n"
        f"{cfg.get('sender_phone') or ''}\n"
    ).rstrip()
    if action == "shortlist":
        return (
            f"Здравствуйте, {name}!\n\n"
            f"Спасибо за отклик на вакансию «{cfg['vacancy']}». Ваш опыт нам подходит, "
            f"и мы хотели бы пригласить вас на собеседование.\n\n"
            f"Подскажите, пожалуйста, какой день и время на этой неделе вам удобны? "
            f"Собеседование занимает около 30 минут." + sign
        )
    if action == "clarify":
        qs = clarifying or []
        q_text = "\n".join(f"— {q}" for q in qs) if qs else "— Уточните, пожалуйста, ваш опыт и навыки."
        return (
            f"Здравствуйте, {name}!\n\n"
            f"Спасибо за отклик на вакансию «{cfg['vacancy']}». Чтобы точнее рассмотреть вашу заявку, "
            f"уточните, пожалуйста:\n{q_text}" + sign
        )
    return (
        f"Здравствуйте, {name}!\n\n"
        f"Спасибо за интерес к вакансии «{cfg['vacancy']}». К сожалению, на данном этапе "
        f"мы двигаемся с другими кандидатами." + sign
    )


def send_reply(cfg, to_addr, subject, body):
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Re: " + subject
    msg["From"] = cfg["email"]
    msg["To"] = to_addr
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(cfg["smtp_host"], 465, timeout=30, context=ctx) as s:
        s.login(cfg["email"], cfg["password"])
        s.sendmail(cfg["email"], [to_addr], msg.as_string())


def send_recruiter_notification(cfg, candidate, subject, score, action, summary, draft):
    """Уведомление рекрутёру о новом кандидате (v1.1)."""
    to = (cfg.get("recruiter_email") or "").strip()
    if not to or not cfg.get("recruiter_notify", True):
        return False
    body = (
        "Новый кандидат обработан ИИ-агентом.\n\n"
        f"Кандидат: {candidate}\n"
        f"Письмо: {subject}\n"
        f"Оценка: {score} ({action})\n"
        f"Комментарий: {summary or '—'}\n\n"
        "Черновик ответа кандидату:\n"
        f"{draft}\n"
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = f"[AI HR] {action} — {candidate} ({score})"
    msg["From"] = cfg["email"]
    msg["To"] = to
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(cfg["smtp_host"], 465, timeout=30, context=ctx) as s:
        s.login(cfg["email"], cfg["password"])
        s.sendmail(cfg["email"], [to], msg.as_string())
    return True


# ---------------------------------------------------------------- HeadHunter
HH_BASE = "https://api.hh.ru"
HH_AUTH_BASE = "https://hh.ru"
HH_UA = "AI-HR-Agent/1.1"


def hh_get_token(cfg):
    """Токен HH: из настроек или client_credentials."""
    token = (cfg.get("hh_access_token") or "").strip()
    if token:
        return token
    cid = (cfg.get("hh_client_id") or "").strip()
    sec = (cfg.get("hh_client_secret") or "").strip()
    if not cid or not sec:
        raise RuntimeError("HeadHunter не настроен: введите Client ID/Secret или Access Token")
    data = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": cid,
        "client_secret": sec,
    }).encode("utf-8")
    req = urllib.request.Request(HH_AUTH_BASE + "/oauth/token", data=data, headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": HH_UA,
        "HH-User-Agent": HH_UA,
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            j = json.loads(r.read().decode("utf-8", errors="ignore"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        if "unsupported_grant_type" in body:
            raise RuntimeError(
                "HH: client_credentials не поддерживается — вставьте Access Token "
                "из личного кабинета dev.hh.ru. Ответ: " + body[:160]
            )
        if e.code in (400, 401, 403):
            raise RuntimeError(
                "HH: проверьте Client ID/Secret (или вставьте готовый Access Token). "
                "Ответ: " + body[:160]
            )
        raise RuntimeError(f"HH OAuth: HTTP {e.code}: {body[:160]}")
    tok = j.get("access_token")
    if not tok:
        raise RuntimeError("HH: не удалось получить токен: " + str(j)[:200])
    cfg["hh_access_token"] = tok
    return tok


def hh_get(cfg, path, params=None):
    token = hh_get_token(cfg)
    url = HH_BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token,
        "User-Agent": HH_UA,
        "HH-User-Agent": HH_UA,
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))


def hh_resume_text(cfg, resume_id):
    """Текст резюме HH по id."""
    d = hh_get(cfg, "/resumes/" + str(resume_id))
    parts = []
    if d.get("title"):
        parts.append("Должность: " + str(d["title"]))
    if (d.get("area") or {}).get("name"):
        parts.append("Регион: " + str(d["area"]["name"]))
    for exp in (d.get("experience") or [])[:4]:
        parts.append(
            f"{exp.get('position','')} — {exp.get('company','')} "
            f"({exp.get('start','')}–{exp.get('end') or 'наст. время'})"
        )
    skills = [s.get("name") for s in (d.get("key_skills") or []) if s.get("name")]
    if skills:
        parts.append("Навыки: " + ", ".join(skills))
    for edu in (d.get("education") or [])[:2]:
        if edu.get("name"):
            parts.append("Образование: " + str(edu["name"]))
    if d.get("description"):
        parts.append(str(d["description"])[:1500])
    return "\n".join(parts).strip() or ("Резюме HH #" + str(resume_id))


def hh_fetch_responses(cfg):
    """Последние отклики на вакансии работодателя."""
    data = hh_get(cfg, "/negotiations/response", {
        "order_by": "created_at",
        "per_page": int(cfg.get("hh_max_per_cycle", 5) or 5),
        "page": 0,
    })
    return data.get("items", [])


def hh_search_resumes(cfg):
    """Поиск резюме в базе HH с фильтрами (нужен платный доступ работодателя к базе резюме)."""
    query = (cfg.get("hh_search_query") or "").strip() or (cfg.get("vacancy") or "").strip()
    params = {
        "text": query,
        "per_page": int(cfg.get("hh_search_per_page", 5) or 5),
        "order_by": (cfg.get("hh_search_order") or "relevance"),
    }
    area = str(cfg.get("hh_search_area") or "").strip()
    if area.isdigit():
        params["area"] = int(area)
    exp = str(cfg.get("hh_search_experience") or "").strip()
    if exp:
        params["experience"] = exp
    for key, api_key in (("hh_search_salary_from", "salary_from"),
                         ("hh_search_salary_to", "salary_to")):
        val = str(cfg.get(key) or "").strip()
        if val.isdigit():
            params[api_key] = int(val)
    cur = str(cfg.get("hh_search_currency") or "").strip()
    if cur and ("salary_from" in params or "salary_to" in params):
        params["currency"] = cur
    emp = str(cfg.get("hh_search_employment") or "").strip()
    if emp:
        params["employment"] = emp
    data = hh_get(cfg, "/resumes", params)
    return data.get("items", [])


def hh_invite(cfg, resume_id, message):
    """Приглашение соискателя на вакансию (POST /negotiations)."""
    vacancy_id = str(cfg.get("hh_vacancy_id") or "").strip()
    if not vacancy_id:
        raise RuntimeError("Не указан «ID вакансии HH» — без него приглашение отправить нельзя")
    token = hh_get_token(cfg)
    data = urllib.parse.urlencode({
        "vacancy_id": vacancy_id,
        "resume_id": str(resume_id),
        "message": message,
    }).encode("utf-8")
    req = urllib.request.Request(HH_BASE + "/negotiations", data=data, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": HH_UA,
        "HH-User-Agent": HH_UA,
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status in (200, 201, 204), r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HH приглашение: HTTP {e.code}: {body[:200]}")


def hh_send_message(cfg, negotiation_id, message):
    """Отправка сообщения в отклике/приглашении HH."""
    token = hh_get_token(cfg)
    data = urllib.parse.urlencode({"message": message}).encode("utf-8")
    req = urllib.request.Request(
        HH_BASE + "/negotiations/" + str(negotiation_id) + "/messages",
        data=data,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": HH_UA,
            "HH-User-Agent": HH_UA,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status in (200, 201, 204), r.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"HH чат: HTTP {e.code}: {body[:200]}")


def append_log(row):
    path = log_path()
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        if new:
            w.writerow(["дата", "от кого", "тема", "оценка", "решение", "dry_run", "отправлено"])
        w.writerow(row)


# ---------------------------------------------------------------- worker
class AgentWorker:
    def __init__(self, cfg, log_fn):
        self.cfg = cfg
        self.log = log_fn
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        self.stop_event.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def _run(self):
        self.log("Агент запущен.")
        while not self.stop_event.is_set():
            try:
                self.run_cycle()
            except Exception as e:
                self.log(f"ОШИБКА цикла: {type(e).__name__}: {e}")
            secs = max(60, int(self.cfg.get("check_interval_min", 5)) * 60)
            self.log(f"Следующая проверка через {secs // 60} мин.")
            for _ in range(secs):
                if self.stop_event.is_set():
                    break
                time.sleep(1)
        self.log("Агент остановлен.")

    def run_cycle(self):
        self._poll_email()
        if self.cfg.get("hh_enabled"):
            try:
                self._poll_hh()
            except Exception as e:
                self.log(f"HH: ошибка — {type(e).__name__}: {e}")
        if self.cfg.get("hh_search_enabled"):
            try:
                self._search_resumes()
            except Exception as e:
                self.log(f"HH-поиск: ошибка — {type(e).__name__}: {e}")

    def _poll_email(self):
        cfg = self.cfg
        self.log("Проверяю почту...")
        imap = imaplib.IMAP4_SSL(cfg["imap_host"], 993, timeout=30)
        try:
            imap.login(cfg["email"], cfg["password"])
            imap.select("INBOX")
            typ, data = imap.search(None, "UNSEEN")
            ids = data[0].split() if data and data[0] else []
            done = load_processed()
            ids = [u for u in ids if u.decode("utf-8", "ignore") not in done]
            if not ids:
                self.log("Новых писем нет.")
                return
            self.log(f"Новых писем: {len(ids)}. Обрабатываю последние {min(len(ids), cfg['max_per_cycle'])}.")
            token = None
            for uid in ids[-cfg["max_per_cycle"]:]:
                if self.stop_event.is_set():
                    break
                typ, msg_data = imap.fetch(uid, "(RFC822)")
                if typ != "OK" or not msg_data or not msg_data[0]:
                    continue
                msg = email.message_from_bytes(msg_data[0][1])
                subject = _decode_header(msg.get("Subject", ""))
                from_addr = parseaddr(msg.get("From", ""))[1]
                body = message_body_text(msg)
                att = attachments_text(msg)
                resume_text = (body + "\n" + att).strip()
                low_subj = subject.lower()
                hint = any(k in low_subj for k in ("резюме", "resume", "вакансия", "candidate", "отклик", "cv"))
                if not hint and not att:
                    self.log(f"Пропуск: {from_addr} — не похоже на резюме (тема: «{subject[:40]}»)")
                    done.add(uid.decode("utf-8", "ignore"))
                    continue
                if len(resume_text) < 80:
                    self.log(f"Пропуск: письмо от {from_addr} слишком короткое.")
                    done.add(uid.decode("utf-8", "ignore"))
                    continue
                if token is None:
                    token = gigachat_token(cfg)
                result, raw = gigachat_score(cfg, resume_text, token)
                if not result:
                    self.log(f"Не удалось распарсить ответ модели для {from_addr}: {raw[:120]}")
                    done.add(uid.decode("utf-8", "ignore"))
                    continue
                score = result.get("total_score", "?")
                action = result.get("action", "?")
                name = result.get("candidate_name") or from_addr.split("@")[0]
                reply = draft_reply(cfg, action, name, result.get("clarifying_questions"))
                sent = "нет"
                if not cfg.get("dry_run") and cfg.get("auto_send"):
                    try:
                        send_reply(cfg, from_addr, subject, reply)
                        sent = "да"
                    except Exception as e:
                        self.log(f"Ошибка отправки {from_addr}: {e}")
                self.log(
                    f"{from_addr} | «{subject[:40]}» | score={score} | action={action} | "
                    f"{'DRY-RUN' if cfg.get('dry_run') else 'отправка=' + sent}"
                )
                self.log("  Черновик: " + reply.replace("\n", " ")[:160] + "...")
                append_log([
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    from_addr, subject, score, action,
                    "да" if cfg.get("dry_run") else "нет", sent,
                ])
                try:
                    if send_recruiter_notification(cfg, from_addr, subject, score, action,
                                                   result.get("summary"), reply):
                        self.log("  Уведомление рекрутёру отправлено.")
                except Exception as e:
                    self.log(f"  Ошибка уведомления рекрутёру: {e}")
                done.add(uid.decode("utf-8", "ignore"))
            save_processed(done)
        finally:
            try:
                imap.logout()
            except Exception:
                pass

    def _poll_hh(self):
        cfg = self.cfg
        self.log("Проверяю отклики HeadHunter...")
        items = hh_fetch_responses(cfg)
        if not items:
            self.log("HH: новых откликов нет.")
            return
        done = load_processed()
        token = None
        processed = 0
        for item in items:
            if self.stop_event.is_set():
                break
            neg = item.get("id")
            key = "hh:" + str(neg)
            if key in done:
                continue
            resume = item.get("resume") or {}
            rid = resume.get("id")
            applicant = item.get("applicant") or {}
            candidate = " ".join(
                filter(None, [applicant.get("first_name"), applicant.get("last_name")])
            ) or resume.get("title") or ("Кандидат HH #" + str(neg))
            if not rid:
                self.log(f"HH: в отклике {neg} нет резюме — пропуск.")
                done.add(key)
                continue
            try:
                text = hh_resume_text(cfg, rid)
            except Exception as e:
                self.log(f"HH: не удалось получить резюме {rid}: {e}")
                done.add(key)
                continue
            if token is None:
                token = gigachat_token(cfg)
            result, raw = gigachat_score(cfg, text, token)
            if not result:
                self.log(f"HH: не удалось распарсить оценку: {raw[:120]}")
                done.add(key)
                continue
            score = result.get("total_score", "?")
            action = result.get("action", "?")
            reply = draft_reply(cfg, action, candidate, result.get("clarifying_questions"))
            self.log(f"HH: {candidate} | score={score} | action={action}")
            self.log("  Черновик: " + reply.replace("\n", " ")[:160] + "...")
            append_log([
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                "HH: " + candidate, resume.get("title") or "", score, action,
                "да" if cfg.get("dry_run") else "нет", "нет",
            ])
            try:
                if send_recruiter_notification(cfg, "HH: " + candidate,
                                               resume.get("title") or "", score, action,
                                               result.get("summary"), reply):
                    self.log("  Уведомление рекрутёру отправлено.")
            except Exception as e:
                self.log(f"  Ошибка уведомления рекрутёру: {e}")
            if cfg.get("hh_respond_chat") and not cfg.get("dry_run"):
                try:
                    ok, status = hh_send_message(cfg, neg, reply)
                    if ok:
                        self.log("  ✉ Авто-ответ отправлен в чат HH.")
                    else:
                        self.log(f"  ⚠ Чат HH: статус {status}")
                except Exception as e:
                    self.log(f"  ❌ Чат HH: {e}")
            done.add(key)
            processed += 1
            if processed >= int(cfg.get("hh_max_per_cycle", 5) or 5):
                break
        save_processed(done)
        self.log(f"HH: обработано откликов: {processed}.")

    def _search_resumes(self):
        """Поиск подходящих резюме в базе HH и авто-приглашение на собеседование."""
        cfg = self.cfg
        self.log("Ищу подходящие резюме на HeadHunter...")
        items = hh_search_resumes(cfg)
        if not items:
            self.log("HH-поиск: ничего не найдено.")
            return
        done = load_processed()
        token = None
        found = 0
        invited = 0
        try:
            threshold = int(cfg.get("hh_invite_score", 70) or 70)
        except Exception:
            threshold = 70
        for item in items:
            if self.stop_event.is_set():
                break
            rid = str(item.get("id") or "")
            if not rid:
                continue
            key = "hhs:" + rid
            if key in done:
                continue
            title = item.get("title") or ("резюме " + rid)
            try:
                text = hh_resume_text(cfg, rid)
            except Exception as e:
                self.log(f"HH-поиск: не удалось получить резюме {rid}: {e}")
                done.add(key)
                continue
            if token is None:
                token = gigachat_token(cfg)
            result, raw = gigachat_score(cfg, text, token)
            if not result:
                self.log(f"HH-поиск: не удалось разобрать оценку: {raw[:120]}")
                done.add(key)
                continue
            score = result.get("total_score", 0)
            action = result.get("action", "")
            try:
                score_num = int(score)
            except Exception:
                score_num = 0
            self.log(f"HH-поиск: «{title}» | score={score} | {action}")
            found += 1
            invited_now = "нет"
            if score_num >= threshold:
                if cfg.get("dry_run"):
                    self.log(f"  Черновик приглашения (dry-run) для «{title}» — не отправлено.")
                elif cfg.get("hh_auto_invite", True):
                    msg = (cfg.get("hh_invite_message") or "").replace(
                        "{vacancy}", str(cfg.get("vacancy") or "")
                    ).replace("{sender}", "Илья Жирнов")
                    try:
                        ok, status = hh_invite(cfg, rid, msg)
                        if ok:
                            invited += 1
                            invited_now = "да"
                            self.log(f"  ✅ Приглашение отправлено: «{title}»")
                        else:
                            self.log(f"  ⚠ HH вернул статус {status}")
                    except Exception as e:
                        self.log(f"  ❌ Приглашение не отправлено: {e}")
                else:
                    self.log("  Приглашение не отправлено (авто-приглашения выключены)")
            else:
                self.log(f"  Ниже порога {threshold} — пропуск.")
            append_log([
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                "HH-поиск: " + title, str(item.get("area", {}).get("name") or ""),
                score, action, "да" if cfg.get("dry_run") else "нет", invited_now,
            ])
            done.add(key)
            if found >= int(cfg.get("hh_search_per_page", 5) or 5):
                break
        save_processed(done)
        self.log(f"HH-поиск: проверено {found}, приглашено {invited}.")


# ---------------------------------------------------------------- GUI
C_BG = "#F4F6FA"
C_CARD = "#FFFFFF"
C_BORDER = "#DCE3EE"
C_NAVY = "#1F3B66"
C_TEXT = "#22314A"
C_MUTED = "#6B7A90"
C_ACCENT = "#2F6FD0"
C_ACCENT_DARK = "#2559A8"
C_DANGER = "#C0392B"
C_OK = "#2A9D5C"


def run_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext

    cfg = load_config()
    log_q = queue.Queue()

    root = tk.Tk()
    root.title(APP_NAME + " — ИИ-скрининг резюме")
    root.geometry("1040x840")
    root.minsize(960, 740)
    root.configure(bg=C_BG)

    # ---- стили
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(".", font=("Segoe UI", 10), background=C_BG, foreground=C_TEXT)
    style.configure("TNotebook", background=C_BG, borderwidth=0)
    style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(18, 8))
    style.map("TNotebook.Tab",
              background=[("selected", C_CARD)],
              foreground=[("selected", C_NAVY)])
    style.configure("App.TEntry", padding=6, fieldbackground="#FFFFFF")
    style.configure("Start.TButton", background=C_OK, foreground="#FFFFFF",
                    font=("Segoe UI", 10, "bold"), padding=(24, 10), borderwidth=0)
    style.map("Start.TButton", background=[("active", "#238A4F")])
    style.configure("Stop.TButton", background=C_DANGER, foreground="#FFFFFF",
                    font=("Segoe UI", 10, "bold"), padding=(24, 10), borderwidth=0)
    style.map("Stop.TButton", background=[("active", "#A93226")])
    style.configure("Accent.TButton", background=C_ACCENT, foreground="#FFFFFF",
                    font=("Segoe UI", 10, "bold"), padding=(22, 10), borderwidth=0)
    style.map("Accent.TButton", background=[("active", C_ACCENT_DARK)])
    style.configure("Danger.TButton", background=C_DANGER, foreground="#FFFFFF",
                    font=("Segoe UI", 10, "bold"), padding=(16, 10), borderwidth=0)
    style.map("Danger.TButton", background=[("active", "#A93226")])
    style.configure("Secondary.TButton", background="#E9EEF7", foreground=C_NAVY,
                    font=("Segoe UI", 10), padding=(16, 10), borderwidth=0)
    style.map("Secondary.TButton", background=[("active", "#DCE5F2")])

    # ---- шапка
    header = tk.Frame(root, bg=C_NAVY)
    header.pack(fill="x")
    hleft = tk.Frame(header, bg=C_NAVY)
    hleft.pack(side="left", padx=20, pady=(14, 12))
    tk.Label(hleft, text="AI HR Agent", bg=C_NAVY, fg="#FFFFFF",
             font=("Segoe UI", 16, "bold")).pack(anchor="w")
    tk.Label(hleft, text="ИИ-скрининг резюме · почта и HeadHunter", bg=C_NAVY, fg="#9DB4D6",
             font=("Segoe UI", 9)).pack(anchor="w")
    status_var = tk.StringVar(value="●  Готово")
    status_lbl = tk.Label(header, textvariable=status_var, bg=C_NAVY, fg="#7FD4A0",
                          font=("Segoe UI", 10, "bold"))
    status_lbl.pack(side="right", padx=20, pady=16)

    def set_status(text, color="#7FD4A0"):
        status_var.set("●  " + text)
        status_lbl.configure(fg=color)

    # ---- нижняя панель (резервируем место, чтобы не обрезалась)
    bar = tk.Frame(root, bg=C_BG)
    bar.pack(side="bottom", fill="x", padx=16, pady=(4, 14))

    # ---- вкладки
    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True, padx=16, pady=(14, 8))

    tab_cfg_outer = tk.Frame(notebook, bg=C_BG)
    notebook.add(tab_cfg_outer, text="   Настройки   ")

    canvas = tk.Canvas(tab_cfg_outer, bg=C_BG, highlightthickness=0)
    vbar = ttk.Scrollbar(tab_cfg_outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=vbar.set)
    vbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    tab_cfg = tk.Frame(canvas, bg=C_BG)
    win_id = canvas.create_window((0, 0), window=tab_cfg, anchor="nw")
    tab_cfg.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))

    def _wheel_any(event):
        w = event.widget
        while w is not None:
            if isinstance(w, tk.Canvas):
                w.yview_scroll(int(-1 * (event.delta / 120)), "units")
                return
            w = getattr(w, "master", None)

    root.bind_all("<MouseWheel>", _wheel_any)

    fields = {}

    def attach_menu(widget):
        m = tk.Menu(widget, tearoff=0)
        m.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
        m.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
        m.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
        m.add_separator()
        m.add_command(label="Выделить всё", command=lambda: widget.event_generate("<<SelectAll>>"))

        def popup(event):
            widget.focus_set()
            try:
                m.tk_popup(event.x_root, event.y_root)
            finally:
                m.grab_release()

        widget.bind("<Button-3>", popup)
        widget.bind("<Control-a>", lambda e: (widget.event_generate("<<SelectAll>>"), "break")[1])
        widget.bind("<Control-v>", lambda e: (widget.event_generate("<<Paste>>"), "break")[1])

    def make_card(parent, title):
        outer = tk.Frame(parent, bg=C_BORDER)
        inner = tk.Frame(outer, bg=C_CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(inner, text=title, bg=C_CARD, fg=C_NAVY,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 4))
        body = tk.Frame(inner, bg=C_CARD)
        body.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        return outer, body

    HINTS = {
        "email": ("Почта, на которую приходят резюме кандидатов", None),
        "password": ("Gmail: создать пароль приложения →", "https://myaccount.google.com/apppasswords"),
        "imap_host": ("Gmail: imap.gmail.com · Яндекс: imap.yandex.ru · Mail.ru: imap.mail.ru", None),
        "smtp_host": ("Gmail: smtp.gmail.com · Яндекс: smtp.yandex.ru · Mail.ru: smtp.mail.ru", None),
        "gigachat_client_id": ("Где взять: developers.sber.ru → Studio → GigaChat API →", "https://developers.sber.ru/studio/workspaces/my-space/get/gigachat-api"),
        "gigachat_client_secret": ("Там же: «Настройки API» → «Получить ключ» →", "https://developers.sber.ru/studio/workspaces/my-space/get/gigachat-api"),
        "vacancy": ("Название должности, как в объявлении", None),
        "check_interval_min": ("Как часто проверять почту и HeadHunter", None),
        "recruiter_email": ("Куда присылать уведомления о кандидатах", None),
        "hh_client_id": ("dev.hh.ru → «Мои приложения» → приложение работодателя →", "https://dev.hh.ru/admin"),
        "hh_client_secret": ("Там же, в настройках приложения →", "https://dev.hh.ru/admin"),
        "hh_access_token": ("Можно вставить готовый токен из dev.hh.ru →", "https://dev.hh.ru/admin"),
        "hh_search_query": ("Например: продавец-консультант, менеджер по продажам", None),
        "hh_search_area": ("ID региона: Пенза — 71 · Москва — 1 · СПб — 2", None),
        "hh_vacancy_id": ("Из ссылки вакансии: hh.ru/vacancy/XXXXX → это число", "https://hh.ru/employer/vacancies"),
        "hh_invite_score": ("Приглашать, если оценка ≥ этого значения", None),
        "hh_search_per_page": ("Сколько резюме проверять за один цикл", None),
    }

    def open_url(url):
        """Надёжное открытие ссылки: пробуем браузеры по очереди, затем системный обработчик."""
        candidates = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles%\Yandex\YandexBrowser\Application\browser.exe"),
            os.path.expandvars(r"%LocalAppData%\Yandex\YandexBrowser\Application\browser.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles%\Mozilla Firefox\firefox.exe"),
        ]
        for exe in candidates:
            if exe and os.path.isfile(exe):
                try:
                    subprocess.Popen([exe, url], shell=False)
                    return True
                except Exception:
                    continue
        try:
            os.startfile(url)
            return True
        except Exception:
            pass
        try:
            subprocess.Popen(["cmd", "/c", "start", "", url], shell=False,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return True
        except Exception:
            pass
        try:
            import webbrowser as _wb
            return bool(_wb.open(url))
        except Exception:
            return False

    def copy_url(url):
        try:
            root.clipboard_clear()
            root.clipboard_append(url)
        except Exception:
            pass

    def show_links_dialog():
        win = tk.Toplevel(root)
        win.title("Где взять данные")
        win.configure(bg=C_CARD)
        win.geometry("780x520")
        win.transient(root)
        tk.Label(win, text="Где взять данные для заполнения", bg=C_CARD, fg=C_NAVY,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=18, pady=(16, 2))
        tk.Label(win, text="Нажмите «Открыть» или «Копировать» — ссылка появится в браузере или буфере обмена.",
                 bg=C_CARD, fg=C_MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 8))
        items = [
            ("Пароль приложения Gmail", "https://myaccount.google.com/apppasswords",
             "Создать пароль для приложения (нужна 2FA)"),
            ("GigaChat API — Client ID и Secret", "https://developers.sber.ru/studio/workspaces/my-space/get/gigachat-api",
             "Личный кабинет Studio → проект GigaChat API → «Настройки API» → «Получить ключ»"),
            ("HeadHunter — приложения работодателя", "https://dev.hh.ru/admin",
             "«Мои приложения» → приложение работодателя"),
            ("HeadHunter — документация API", "https://github.com/hhru/api",
             "Справочник API для разработчиков"),
        ]
        for title, url, hint in items:
            card = tk.Frame(win, bg=C_BG)
            card.pack(fill="x", padx=16, pady=6)
            tk.Label(card, text=title, bg=C_BG, fg=C_TEXT,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(8, 0))
            tk.Label(card, text=hint, bg=C_BG, fg=C_MUTED,
                     font=("Segoe UI", 8)).pack(anchor="w", padx=12)
            row = tk.Frame(card, bg=C_BG)
            row.pack(fill="x", padx=12, pady=(2, 8))
            urlvar = tk.StringVar(value=url)
            e = ttk.Entry(row, textvariable=urlvar, style="App.TEntry")
            e.pack(side="left", fill="x", expand=True)
            attach_menu(e)
            ttk.Button(row, text="Открыть", style="Secondary.TButton",
                       command=lambda u=url: open_url(u)).pack(side="left", padx=(6, 0))
            ttk.Button(row, text="Копировать", style="Secondary.TButton",
                       command=lambda u=url: (copy_url(u),
                                              set_status("Ссылка скопирована", "#7FD4A0"))).pack(side="left", padx=(6, 0))
        ttk.Button(win, text="Закрыть", style="Accent.TButton",
                   command=win.destroy).pack(pady=12)

    def add_hint(parent, text, url=None, indent=0):
        row = tk.Frame(parent, bg=C_CARD)
        row.pack(fill="x", pady=(0, 4))
        lbl = tk.Label(row, text=text, bg=C_CARD,
                       fg=(C_ACCENT if url else C_MUTED),
                       font=("Segoe UI", 8), anchor="w",
                       cursor=("hand2" if url else ""))
        lbl.pack(side="left", padx=(indent, 0))
        if url:
            def on_click(event=None, u=url):
                if not open_url(u):
                    copy_url(u)
                    messagebox.showinfo(
                        "Ссылка скопирована",
                        "Не удалось открыть браузер автоматически.\n"
                        "Ссылка скопирована в буфер обмена — вставьте её в браузер:\n\n" + u,
                    )
                else:
                    set_status("Открываю ссылку…", "#9DB4D6")

            lbl.bind("<Button-1>", on_click)
            lbl.bind("<Control-Button-1>", lambda e, u=url: (copy_url(u),
                                                            set_status("Ссылка скопирована", "#7FD4A0"), "break")[2])
            menu = tk.Menu(lbl, tearoff=0)
            menu.add_command(label="Открыть в браузере", command=on_click)
            menu.add_command(label="Скопировать ссылку", command=lambda u=url: (
                copy_url(u), set_status("Ссылка скопирована", "#7FD4A0")))
            lbl.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
            lbl.bind("<Enter>", lambda e: lbl.configure(font=("Segoe UI", 8, "underline")))
            lbl.bind("<Leave>", lambda e: lbl.configure(font=("Segoe UI", 8)))

    def add_field(parent, label, key, show=""):
        row = tk.Frame(parent, bg=C_CARD)
        row.pack(fill="x", pady=3)
        tk.Label(row, text=label, bg=C_CARD, fg=C_MUTED, width=19, anchor="w",
                 font=("Segoe UI", 9)).pack(side="left")
        var = tk.StringVar(value=str(cfg.get(key, "")))
        e = ttk.Entry(row, textvariable=var, show=show, style="App.TEntry")
        e.pack(side="left", fill="x", expand=True)
        attach_menu(e)
        fields[key] = var
        if key in HINTS:
            hint_text, hint_url = HINTS[key]
            add_hint(parent, hint_text, hint_url, indent=130)

    def add_check(parent, text, var):
        tk.Checkbutton(parent, text=text, variable=var, bg=C_CARD, fg=C_TEXT,
                       activebackground=C_CARD, anchor="w", cursor="hand2",
                       font=("Segoe UI", 9)).pack(fill="x", pady=1)

    # ---- два столбца
    left = tk.Frame(tab_cfg, bg=C_BG)
    left.pack(side="left", fill="both", expand=True, padx=(0, 8))
    right = tk.Frame(tab_cfg, bg=C_BG)
    right.pack(side="left", fill="both", expand=True, padx=(8, 0))

    c1, b1 = make_card(left, "Подключение")
    c1.pack(fill="x", pady=(0, 10))
    add_field(b1, "Email", "email")
    add_field(b1, "Пароль приложения", "password", show="*")
    add_field(b1, "IMAP сервер", "imap_host")
    add_field(b1, "SMTP сервер", "smtp_host")

    c2, b2 = make_card(left, "GigaChat")
    c2.pack(fill="x", pady=(0, 10))
    add_field(b2, "Client ID", "gigachat_client_id")
    add_field(b2, "Client Secret", "gigachat_client_secret", show="*")

    c3, b3 = make_card(left, "HeadHunter")
    c3.pack(fill="x", pady=(0, 10))
    hh_var = tk.BooleanVar(value=bool(cfg.get("hh_enabled", False)))
    add_check(b3, "Включить отклики с HeadHunter", hh_var)
    add_field(b3, "HH Client ID", "hh_client_id")
    add_field(b3, "HH Client Secret", "hh_client_secret", show="*")
    add_field(b3, "HH Access Token", "hh_access_token", show="*")

    c4, b4 = make_card(right, "Вакансия")
    c4.pack(fill="x", pady=(0, 10))
    add_field(b4, "Должность", "vacancy")
    tk.Label(b4, text="Требования", bg=C_CARD, fg=C_MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    req_text = tk.Text(b4, height=5, wrap="word", font=("Segoe UI", 10), relief="flat",
                       bg="#FBFCFE", highlightbackground=C_BORDER, highlightthickness=1)
    req_text.insert("1.0", cfg.get("requirements", ""))
    req_text.pack(fill="x")
    attach_menu(req_text)
    add_hint(b4, "Что важно в кандидате: опыт, навыки, график, касса, 1С…", None)

    c5, b5 = make_card(right, "Параметры")
    c5.pack(fill="x")
    add_field(b5, "Интервал, мин", "check_interval_min")
    add_field(b5, "Email рекрутёра", "recruiter_email")
    dry_var = tk.BooleanVar(value=bool(cfg.get("dry_run", True)))
    add_check(b5, "Dry-run — ничего не отправлять", dry_var)
    auto_var = tk.BooleanVar(value=bool(cfg.get("auto_send", False)))
    add_check(b5, "Автоотправка ответов кандидатам", auto_var)
    notify_var = tk.BooleanVar(value=bool(cfg.get("recruiter_notify", True)))
    add_check(b5, "Уведомлять рекрутёра о кандидатах", notify_var)

    # ---- вкладка «Автопоиск»
    tab_auto = tk.Frame(notebook, bg=C_BG)
    notebook.add(tab_auto, text="   Автопоиск   ")

    auto_canvas = tk.Canvas(tab_auto, bg=C_BG, highlightthickness=0)
    auto_vbar = ttk.Scrollbar(tab_auto, orient="vertical", command=auto_canvas.yview)
    auto_canvas.configure(yscrollcommand=auto_vbar.set)
    auto_vbar.pack(side="right", fill="y")
    auto_canvas.pack(side="left", fill="both", expand=True)
    auto_frame = tk.Frame(auto_canvas, bg=C_BG)
    auto_win = auto_canvas.create_window((0, 0), window=auto_frame, anchor="nw")
    auto_frame.bind("<Configure>", lambda e: auto_canvas.configure(scrollregion=auto_canvas.bbox("all")))
    auto_canvas.bind("<Configure>", lambda e: auto_canvas.itemconfigure(auto_win, width=e.width))

    left_auto = tk.Frame(auto_frame, bg=C_BG)
    left_auto.pack(side="left", fill="both", expand=True, padx=(0, 8))
    right_auto = tk.Frame(auto_frame, bg=C_BG)
    right_auto.pack(side="left", fill="both", expand=True, padx=(8, 0))

    c6, b6 = make_card(left_auto, "Параметры поиска")
    c6.pack(fill="x", pady=(0, 10))
    search_var = tk.BooleanVar(value=bool(cfg.get("hh_search_enabled", False)))
    add_check(b6, "Включить поиск резюме на HH", search_var)
    add_field(b6, "Поисковый запрос", "hh_search_query")

    areas = load_hh_areas()
    region_names = [r["name"] for r in areas]
    region_by_name = {r["name"]: r for r in areas}
    area_id = str(cfg.get("hh_search_area") or "").strip()
    cur_region = None
    cur_city = "(весь регион)"
    for r in areas:
        if str(r["id"]) == area_id:
            cur_region = r
            break
        for cid, cname in r["cities"]:
            if str(cid) == area_id:
                cur_region = r
                cur_city = cname
                break
        if cur_region:
            break
    if cur_region is None:
        cur_region = region_by_name.get("Пензенская область") or (areas[0] if areas else None)

    tk.Label(b6, text="Регион", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    region_var = tk.StringVar(value=cur_region["name"] if cur_region else "")
    region_cb = ttk.Combobox(b6, textvariable=region_var, values=region_names,
                             state="readonly", font=("Segoe UI", 9))
    region_cb.pack(fill="x")

    tk.Label(b6, text="Город", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    city_var = tk.StringVar(value=cur_city)
    city_cb = ttk.Combobox(b6, textvariable=city_var, values=["(весь регион)"],
                           state="readonly", font=("Segoe UI", 9))
    city_cb.pack(fill="x")

    def refresh_cities(event=None):
        r = region_by_name.get(region_var.get())
        vals = ["(весь регион)"] + ([c[1] for c in r["cities"]] if r else [])
        city_cb.configure(values=vals)
        if city_var.get() not in vals:
            city_var.set("(весь регион)")

    region_cb.bind("<<ComboboxSelected>>", refresh_cities)
    refresh_cities()
    add_hint(b6, "Например: «Пензенская область» → «Пенза». ID подставится сам.", None)

    exp_map = {
        "": "любой",
        "noExperience": "нет опыта",
        "between1And3": "1–3 года",
        "between3And6": "3–6 лет",
        "moreThan6": "более 6 лет",
    }
    exp_rev = {v: k for k, v in exp_map.items()}
    tk.Label(b6, text="Опыт работы", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    exp_var = tk.StringVar(value=exp_map.get(cfg.get("hh_search_experience", ""), "любой"))
    ttk.Combobox(b6, textvariable=exp_var, values=list(exp_map.values()),
                 state="readonly", font=("Segoe UI", 9)).pack(fill="x")

    add_field(b6, "Зарплата от, ₽", "hh_search_salary_from")
    add_field(b6, "Зарплата до, ₽", "hh_search_salary_to")
    tk.Label(b6, text="Валюта", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    cur_var = tk.StringVar(value=str(cfg.get("hh_search_currency", "RUR") or "RUR"))
    ttk.Combobox(b6, textvariable=cur_var, values=["RUR", "USD", "EUR"],
                 state="readonly", font=("Segoe UI", 9)).pack(fill="x")

    emp_map = {
        "": "любая",
        "full": "полная",
        "part": "частичная",
        "project": "проектная",
        "probation": "стажировка",
    }
    emp_rev = {v: k for k, v in emp_map.items()}
    tk.Label(b6, text="Тип занятости", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    emp_var = tk.StringVar(value=emp_map.get(cfg.get("hh_search_employment", ""), "любая"))
    ttk.Combobox(b6, textvariable=emp_var, values=list(emp_map.values()),
                 state="readonly", font=("Segoe UI", 9)).pack(fill="x")

    order_map = {"relevance": "по релевантности", "date": "по дате"}
    order_rev = {v: k for k, v in order_map.items()}
    tk.Label(b6, text="Сортировка", bg=C_CARD, fg=C_MUTED, anchor="w",
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    order_var = tk.StringVar(value=order_map.get(cfg.get("hh_search_order", "relevance"), "по релевантности"))
    ttk.Combobox(b6, textvariable=order_var, values=list(order_map.values()),
                 state="readonly", font=("Segoe UI", 9)).pack(fill="x")

    c7, b7 = make_card(right_auto, "Приглашения на собеседование")
    c7.pack(fill="x", pady=(0, 10))
    add_field(b7, "ID вакансии HH", "hh_vacancy_id")
    add_hint(b7, "Из ссылки вакансии: hh.ru/vacancy/XXXXX → это число", "https://hh.ru/employer/vacancies")
    add_field(b7, "Порог приглашения", "hh_invite_score")
    add_field(b7, "Резюме за цикл", "hh_search_per_page")
    auto_inv_var = tk.BooleanVar(value=bool(cfg.get("hh_auto_invite", True)))
    add_check(b7, "Авто-приглашения на собеседование", auto_inv_var)
    chat_var = tk.BooleanVar(value=bool(cfg.get("hh_respond_chat", False)))
    add_check(b7, "Авто-ответ в чате HH на отклики", chat_var)
    tk.Label(b7, text="Текст приглашения", bg=C_CARD, fg=C_MUTED,
             font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 2))
    invite_text = tk.Text(b7, height=5, wrap="word", font=("Segoe UI", 9), relief="flat",
                          bg="#FBFCFE", highlightbackground=C_BORDER, highlightthickness=1)
    invite_text.insert("1.0", cfg.get("hh_invite_message", ""))
    invite_text.pack(fill="x")
    attach_menu(invite_text)
    add_hint(b7, "{vacancy} — подставится название вакансии", None)

    c8, b8 = make_card(right_auto, "Как это работает")
    c8.pack(fill="x")
    tk.Label(
        b8,
        text=(
            "1. Приложение ищет резюме на HH по фильтрам\n"
            "2. Оценивает каждое через GigaChat (0–100)\n"
            "3. При оценке ≥ порога — отправляет\n"
            "   приглашение на собеседование\n"
            "4. Пишет лог и уведомляет рекрутёра\n\n"
            "Нужен платный доступ к базе резюме HH."
        ),
        bg=C_CARD, fg=C_MUTED, font=("Segoe UI", 9),
        justify="left", anchor="w",
    ).pack(fill="x")

    # ---- вкладка лога
    tab_log = tk.Frame(notebook, bg=C_BG)
    notebook.add(tab_log, text="   Лог   ")
    notebook.select(tab_cfg_outer)
    log_box = scrolledtext.ScrolledText(
        tab_log, height=28, state="disabled", wrap="word",
        font=("Consolas", 10), bg="#0F1B2E", fg="#D6E2F5",
        insertbackground="#D6E2F5", relief="flat", padx=12, pady=10,
    )
    log_box.pack(fill="both", expand=True)
    log_box.tag_config("ok", foreground="#7FD4A0")
    log_box.tag_config("err", foreground="#FF8A80")
    log_box.tag_config("draft", foreground="#8FA6C4", font=("Consolas", 9, "italic"))
    log_box.tag_config("head", foreground="#FFFFFF", font=("Consolas", 10, "bold"))

    # ---- лог
    def log(msg):
        log_q.put((datetime.now().strftime("%H:%M:%S"), msg))

    def poll_log():
        try:
            while True:
                ts, msg = log_q.get_nowait()
                low = msg.lower()
                if "ошибка" in low or "error" in low or "fail" in low:
                    tag = "err"
                elif "ok" in low or "отправлено" in low or "сохранены" in low:
                    tag = "ok"
                elif msg.startswith("  "):
                    tag = "draft"
                else:
                    tag = ""
                log_box.configure(state="normal")
                log_box.insert("end", "[%s] " % ts, "draft")
                log_box.insert("end", msg + "\n", tag)
                log_box.see("end")
                log_box.configure(state="disabled")
        except queue.Empty:
            pass
        root.after(300, poll_log)

    # ---- действия
    worker_holder = {"worker": None}

    def collect_config():
        c = dict(cfg)
        for k, v in fields.items():
            val = v.get().strip()
            if k == "check_interval_min":
                try:
                    val = int(val)
                except Exception:
                    val = 5
            c[k] = val
        c["requirements"] = req_text.get("1.0", "end").strip()
        c["dry_run"] = dry_var.get()
        c["auto_send"] = auto_var.get()
        c["recruiter_notify"] = notify_var.get()
        c["hh_enabled"] = hh_var.get()
        c["hh_search_enabled"] = search_var.get()
        c["hh_auto_invite"] = auto_inv_var.get()
        c["hh_invite_message"] = invite_text.get("1.0", "end").strip()
        c["hh_search_experience"] = exp_rev.get(exp_var.get(), "")
        c["hh_search_currency"] = cur_var.get()
        c["hh_search_order"] = order_rev.get(order_var.get(), "relevance")
        c["hh_search_employment"] = emp_rev.get(emp_var.get(), "")
        c["hh_respond_chat"] = chat_var.get()
        r = region_by_name.get(region_var.get())
        city = city_var.get()
        aid = ""
        if r:
            if city and city != "(весь регион)":
                for cid, cname in r["cities"]:
                    if cname == city:
                        aid = str(cid)
                        break
            if not aid:
                aid = str(r["id"])
        if aid:
            c["hh_search_area"] = aid
            c["hh_search_area_name"] = region_var.get() + (
                (" / " + city) if city and city != "(весь регион)" else ""
            )
        return c

    def do_save():
        c = collect_config()
        save_config(c)
        cfg.update(c)
        log("Настройки сохранены.")
        set_status("Настройки сохранены")

    def do_test():
        c = collect_config()
        log("Проверяю подключения...")
        set_status("Проверка…", "#9DB4D6")
        try:
            imap = imaplib.IMAP4_SSL(c["imap_host"], 993, timeout=20)
            imap.login(c["email"], c["password"])
            imap.select("INBOX")
            imap.logout()
            log("  IMAP: OK")
        except Exception as e:
            log("  IMAP: ОШИБКА %s: %s" % (type(e).__name__, e))
        try:
            gigachat_token(c)
            log("  GigaChat: OK (токен получен)")
        except Exception as e:
            log("  GigaChat: ОШИБКА %s: %s" % (type(e).__name__, e))
        if c.get("hh_enabled"):
            try:
                hh_get_token(c)
                hh_fetch_responses(c)
                log("  HeadHunter: OK")
            except Exception as e:
                log("  HeadHunter: ОШИБКА %s: %s" % (type(e).__name__, e))
        set_status("Проверка выполнена")

    def do_start():
        if worker_holder["worker"] is not None:
            log("Агент уже запущен.")
            return
        c = collect_config()
        save_config(c)
        cfg.update(c)
        w = AgentWorker(c, log)
        w.start()
        worker_holder["worker"] = w
        set_status("Агент работает", "#7FD4A0")
        log("Нажмите «Стоп», чтобы остановить.")

    def do_stop():
        w = worker_holder.get("worker")
        if w:
            w.stop()
            worker_holder["worker"] = None
            set_status("Агент остановлен", "#FF8A80")
        else:
            set_status("Агент не запущен", "#FF8A80")

    def do_cycle_now():
        c = collect_config()
        save_config(c)
        cfg.update(c)
        log("Запускаю одну проверку...")
        set_status("Проверка…", "#9DB4D6")
        w = AgentWorker(c, log)

        def run_once():
            w.run_cycle()
            log("Проверка завершена.")
            set_status("Проверка завершена")

        threading.Thread(target=run_once, daemon=True).start()

    def do_start_stop():
        """Одна кнопка: старт (зелёная) / стоп (красная)."""
        if worker_holder.get("worker") is None:
            do_start()
            startstop_btn.configure(text="■  Стоп", style="Stop.TButton")
        else:
            do_stop()
            startstop_btn.configure(text="▶  Старт", style="Start.TButton")

    # ---- кнопки в нижней панели
    ttk.Button(bar, text="Сохранить", style="Secondary.TButton",
               command=do_save).pack(side="left", padx=(0, 8))
    ttk.Button(bar, text="Проверить подключение", style="Secondary.TButton",
               command=do_test).pack(side="left", padx=(0, 8))
    ttk.Button(bar, text="Проверить сейчас", style="Secondary.TButton",
               command=do_cycle_now).pack(side="left")
    ttk.Button(bar, text="🔗 Где взять", style="Secondary.TButton",
               command=show_links_dialog).pack(side="left", padx=(8, 0))
    startstop_btn = ttk.Button(bar, text="▶  Старт", style="Start.TButton",
                               command=do_start_stop)
    startstop_btn.pack(side="right")

    poll_log()
    log("Приложение запущено. Проверьте подключение и нажмите «Старт».")
    root.mainloop()




if __name__ == "__main__":
    if "--selftest" in sys.argv:
        print("AI-HR-Agent selftest")
        print("  Python:", sys.version.split()[0])
        ensure_app_dir()
        print("  APP_DIR:", APP_DIR)
        print("  запись в APP_DIR: OK")
        cfg = load_config()
        print("  конфиг загружен, полей:", len(cfg))
        try:
            import tkinter  # noqa: F401
            print("  tkinter: OK")
        except Exception as e:
            print("  tkinter: FAIL", e)
        try:
            import pypdf
            print("  pypdf: OK", pypdf.__version__)
        except Exception as e:
            print("  pypdf: FAIL", e)
        try:
            import docx  # noqa: F401
            print("  python-docx: OK")
        except Exception as e:
            print("  python-docx: FAIL", e)
        print("SELFTEST DONE")
        sys.exit(0)
    try:
        run_gui()
    except Exception:
        import traceback
        err = traceback.format_exc()
        try:
            ensure_app_dir()
            with open(os.path.join(APP_DIR, "error.log"), "a", encoding="utf-8") as f:
                f.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n" + err + "\n")
        except Exception:
            pass
        try:
            import tkinter as _tk
            from tkinter import messagebox as _mb
            _r = _tk.Tk()
            _r.withdraw()
            _mb.showerror("AI HR Agent — ошибка", err[-1500:])
            _r.destroy()
        except Exception:
            pass
        raise
