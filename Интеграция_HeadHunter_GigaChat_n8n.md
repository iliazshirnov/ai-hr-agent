# Интеграция: HeadHunter API + GigaChat + n8n

Связка «HeadHunter → ИИ-агент → ответ кандидату» для автоматического скрининга откликов.
Всё в блоках ` ``` ` — копируйте целиком. Промпты агента (извлечение/скоринг/ответы) уже в файле
`Прототип_агента_скрининга_резюме.md` — здесь только интеграционная обвязка.

---

## 0. Общая схема

```
HeadHunter (отклик на вакансию)
        │  webhook ИЛИ опрос по расписанию
        ▼
n8n: забираем отклик → получаем резюме (уже структурированное!)
        │
        ▼
GigaChat: скоринг 0–100 + решение (shortlist / clarify / reject)
        │
        ▼
n8n: маршрутизация
   ├─ shortlist → приглашение (сообщение в отклике + смена статуса)
   ├─ clarify   → уточняющий вопрос
   └─ reject    → вежливый отказ
        │
        ▼
Лог в Google Sheets + уведомление рекрутёру (human-in-the-loop)
```

**Важное упрощение:** HeadHunter отдаёт резюме уже в виде структурированного JSON
(навыки, опыт, образование, контакты). Поэтому шаг «извлечение из текста» из прототипа
**можно пропустить** — данные для скоринга берём прямо из полей резюме HH.

---

## 1. Регистрация и ключи (один раз)

### 1.1. HeadHunter — приложение и доступ к API

1. Зайдите на **https://dev.hh.ru** → «Создать приложение». Укажите:
   - название и описание приложения;
   - **redirect_uri** — например `https://ваш-домен.n8n.cloud/oauth2/callback` или локальный.
2. Получите **`client_id`** и **`client_secret`**.
3. Запросите scope'ы: `negotiations` (отклики), `resume` (чтение резюме).
4. ⚠️ Методы откликов требуют **платного доступа работодателя** на HeadHunter
   (тариф, где доступен API переписки). Без него API вернёт ошибку доступа.

### 1.2. GigaChat — ключи

1. Личный кабинет **SberCloud** / `developers.sber.ru` → проект → GigaChat API.
2. Получите **`client_id`** (идентификатор) и **`client_secret`** (ключ) для авторизации.

---

## 2. Авторизация

### 2.1. HeadHunter — OAuth2 (authorization code)

**Шаг A. Запросить разрешение** (открыть в браузере):

```
https://hh.ru/oauth/authorize?response_type=code&client_id={CLIENT_ID}&redirect_uri={REDIRECT_URI}&scope=negotiations%20resume
```

**Шаг B. Обменять code на токен:**

```
POST https://hh.ru/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code
client_id={CLIENT_ID}
client_secret={CLIENT_SECRET}
code={CODE}
redirect_uri={REDIRECT_URI}
```

Ответ: `access_token` (живёт ~14 дней) и `refresh_token`.

**Шаг C. Обновление токена (повторять раз в ~14 дней):**

```
POST https://hh.ru/oauth/token
grant_type=refresh_token&refresh_token={REFRESH_TOKEN}
```

> В n8n это удобно настроить через **HTTP Request + Generic OAuth2 credential**
> (или вручную хранить токен в переменной). Для старта проще один раз получить
> `access_token` и вставить его в переменную окружения `HH_ACCESS_TOKEN`.

### 2.2. GigaChat — OAuth (client_credentials)

Токен GigaChat живёт **~30 минут**, поэтому его получаем в каждом запуске workflow
(отдельным узлом перед вызовом модели).

```
POST https://ngw.devices.sberbank.ru:9443/api/v2/oauth
Authorization: Basic {base64(client_id:client_secret)}
RqUID: {любой-UUID}
Content-Type: application/x-www-form-urlencoded

scope=GIGACHAT_API_PERS
```

Ответ: `access_token` и `expires_at`.

---

## 3. Получение откликов

Два способа. **Рекомендую начать с опроса (polling)** — не нужен публичный URL.

### Способ 1 — Опрос по расписанию (проще для старта)

**Узел:** `Schedule Trigger` (каждые 15 минут) → `HTTP Request`:

```
GET https://api.hh.ru/negotiations/response?page=0&per_page=20&order_by=created_at
Authorization: Bearer {HH_ACCESS_TOKEN}
User-Agent: MyApp/1.0 (you@example.com)
```

Ответ (сокращённо):

```json
{
  "items": [
    {
      "id": "123456789",
      "state": "response",
      "has_updates": true,
      "created_at": "2026-11-12T10:00:00+0300",
      "vacancy": {"id": "987654", "name": "Продавец-консультант", "url": "..."},
      "resume": {"id": "abc123", "title": "Продавец-консультант", "url": "..."},
      "messages_url": "https://api.hh.ru/negotiations/123456789/messages"
    }
  ],
  "page": 0, "pages": 1, "per_page": 20, "found": 1
}
```

### Способ 2 — Webhook (масштабируемость)

```
POST https://api.hh.ru/webhook/subscriptions
Authorization: Bearer {HH_ACCESS_TOKEN}

{
  "url": "https://ваш-n8n-webhook-url",
  "event_type": "NEGOTIATION_UPDATE"
}
```

HeadHunter сначала пришлёт `PING` для проверки, затем уведомления о новых откликах.
Требует публично доступного URL вашего n8n.

---

## 4. Получение резюме (структурированного)

Из отклика берём `resume.id` (или `resume.url`) и запрашиваем полное резюме:

```
GET https://api.hh.ru/resumes/{resume_id}
Authorization: Bearer {HH_ACCESS_TOKEN}
User-Agent: MyApp/1.0 (you@example.com)
```

Полезные поля ответа (для скоринга):

```json
{
  "first_name": "Мария", "last_name": "Петрова",
  "title": "Продавец-консультант",
  "total_experience": {"months": 72},
  "skills": [{"name": "Работа с кассой"}, {"name": "1С:Розница"}, {"name": "Мерчандайзинг"}],
  "experience": [
    {"company": "Магазин одежды", "position": "Продавец-консультант",
     "start": "2022-03-01", "end": null, "description": "консультирование, касса..."}
  ],
  "education": {"level": {"name": "Среднее специальное"}},
  "contact": [{"type": {"id": "email"}, "value": "m.petrova@mail.ru"}],
  "area": {"name": "Москва"}
}
```

---

## 5. Скоринг в GigaChat

**Узел `HTTP Request` — GigaChat Chat:**

```
POST https://gigachat.devices.sberbank.ru/api/v1/chat/completions
Authorization: Bearer {{ $json.access_token }}
Content-Type: application/json

{
  "model": "GigaChat",
  "temperature": 0,
  "messages": [
    {"role": "system", "content": "{ПРОМПТ-СКОРИНГ из прототипа, раздел 3.2}"},
    {"role": "user", "content": "Вакансия: ... Требования: ... Критерии: ... Данные кандидата: {{JSON резюме}}"}
  ]
}
```

> GigaChat не имеет нативного «JSON mode». В промпте уже жёстко прописано
> «верни только JSON без markdown». Дополнительно парсим и валидируем в Code-узле
> (раздел 7), а при ошибке парсинга — уходим в ручную обработку (fallback).

Данные кандидата для User-промпта формируем из полей резюме HH (шаг 4),
**без** отдельного вызова извлечения:

```
Кандидат: Мария Петрова
Желаемая позиция: Продавец-консультант
Опыт (мес): 72
Навыки: Работа с кассой, 1С:Розница, Мерчандайзинг
Опыт работы: [Магазин одежды, Продавец-консультант, 2022-03-01 — н.в., консультирование, касса]
Образование: Среднее специальное
Локация: Москва
```

---

## 6. Ответ кандидату и смена статуса

### 6.1. Отправить сообщение в отклике

```
POST https://api.hh.ru/negotiations/{negotiation_id}/messages
Authorization: Bearer {HH_ACCESS_TOKEN}
Content-Type: application/json

{"message": "{сгенерированный текст ответа}"}
```

### 6.2. Сменить статус (необязательно)

У каждого отклика в ответе API есть массив `actions` с готовыми URL для действий
(например, «пригласить на собеседование» или «отказать»). Выполняете `PUT` по нужному
URL из `actions`, если хотите менять статус. Для старта достаточно отправки сообщения.

> ⚠️ HeadHunter переводит переписку на новую систему «чатов». Если в будущем
> `POST .../messages` вернёт предупреждение — проверьте актуальный метод в
> OpenAPI: https://api.hh.ru/openapi/redoc.

---

## 7. Сборка в n8n (по узлам)

| # | Узел | Настройка |
|---|------|-----------|
| 1 | **Schedule Trigger** | интервал 15 минут |
| 2 | **HTTP Request «HH Отклики»** | GET `https://api.hh.ru/negotiations/response?page=0&per_page=20` + заголовки |
| 3 | **Code «Разбить на items»** | возвращает массив откликов (код ниже) |
| 4 | **HTTP Request «HH Резюме»** | GET `https://api.hh.ru/resumes/{{ $json.resume.id }}` |
| 5 | **HTTP Request «GigaChat Token»** | OAuth из 2.2 |
| 6 | **HTTP Request «GigaChat Score»** | chat completions из 5, `Authorization: Bearer {{ $json.access_token }}` |
| 7 | **Code «Парсинг и валидация»** | парсит JSON, проверяет `action` (код ниже) |
| 8 | **Switch** | по полю `action`: shortlist / clarify / reject / fallback |
| 9 | **HTTP Request «Ответ»** (×3) | генерация текста ответа (промпты 3.3 прототипа) |
| 10 | **HTTP Request «HH Сообщение»** | POST из 6.1, текст — из узла 9 |
| 11 | **Google Sheets** | лог: дата, имя, вакансия, score, action, текст |
| 12 | **Email/Telegram** | уведомление рекрутёру (human-in-the-loop) |

**Узел 3 — Code (разбить items):**

```javascript
// Вход: $json = { items: [...], page, pages, found }
const list = ($json.items || []);
if (list.length === 0) return [];
return list.map(n => ({ json: n }));
```

**Узел 7 — Code (парсинг и валидация):**

```javascript
// Вход: $json — ответ GigaChat Score
let raw = '';
try {
  raw = $json.choices[0].message.content;
} catch (e) { raw = String($json); }

let parsed;
try {
  // GigaChat может оборачивать JSON в ```json ... ```
  const cleaned = raw.replace(/```(?:json)?/gi, '').trim();
  parsed = JSON.parse(cleaned);
} catch (e) {
  return [{ json: { valid: false, action: 'fallback', raw } }];
}

const ok = typeof parsed.total_score === 'number'
        && ['shortlist', 'clarify', 'reject'].includes(parsed.action);

return [{ json: { ...parsed, valid: ok, negotiation_id: $('HH Отклики').first().json.id } }];
```

---

## 8. Чек-лист запуска

1. ☐ Зарегистрировать приложение на dev.hh.ru, получить `client_id`/`secret`.
2. ☐ Получить OAuth-токен HH (раздел 2.1), сохранить в `HH_ACCESS_TOKEN`.
3. ☐ Получить ключи GigaChat (раздел 1.2).
4. ☐ Проверить, что на HH активен **платный доступ работодателя** (иначе API откликов не отдаст данные).
5. ☐ Собрать workflow по таблице (раздел 7), вставить промпты из прототипа.
6. ☐ Прогнать вручную (`Execute workflow`) и проверить лог.
7. ☐ Настроить human-in-the-loop: сначала слать ответы рекрутёру на подтверждение, потом включать автоотправку.

---

## 9. Важные нюансы

- **Заголовок `User-Agent` обязателен** в запросах к HeadHunter: укажите имя приложения и контакт, иначе HH вернёт ошибку.
- **Токен GigaChat короткоживущий** (~30 мин) — получайте его каждый запуск, не кэшируйте надолго.
- **Лимиты HH API** — следите за частотой запросов; при polling ставьте интервал ≥ 5 минут.
- **152-ФЗ**: резюме содержат персональные данные. GigaChat размещён в РФ, что упрощает соответствие; обеспечьте согласие кандидатов (на HH оно уже подразумевается при отклике, но для передачи третьим сервисам уточните у юриста).
- **Антидискриминация**: промпт скоринга запрещает учитывать пол/возраст/национальность — периодически проверяйте на «слепых» резюме.
