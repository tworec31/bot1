# 📚 Book Price Bot

Telegram бот для пошуку найдешевших книг на українських сайтах.
Без Chrome Extension, без відкритих вкладок — тільки Python.

## Сайти
- Rozetka (через внутрішній JSON API — найшвидший)
- Yakaboo
- NashFormat
- BookClub
- OLX (б/в книги)

## Швидкість
Всі сайти шукаються **паралельно** → результат за 5-10 секунд.

---

## Встановлення

### 1. Встанови залежності
```bash
pip install -r requirements.txt
```

### 2. Отримай токен бота
Напиши @BotFather в Telegram → /newbot → скопіюй токен

### 3. Вставь токен у bot.py
```python
BOT_TOKEN = "1234567890:AAF..."
```

### 4. Запусти
```bash
python bot.py
```

---

## Структура проекту
```
book_bot/
├── bot.py              ← головний файл, запускати його
├── search.py           ← агрегатор (збирає всі результати)
├── requirements.txt
└── parsers/
    ├── http_client.py  ← базовий HTTP клієнт
    ├── rozetka.py      ← парсер Rozetka (JSON API)
    ├── yakaboo.py      ← парсер Yakaboo (HTML)
    ├── nashformat.py   ← парсер NashFormat (HTML)
    ├── bookclub.py     ← парсер BookClub (HTML)
    └── olx.py          ← парсер OLX (HTML)
```

## Додати новий сайт
1. Створи `parsers/newsite.py` за прикладом `nashformat.py`
2. Імпортуй та додай в `search.py` в список `tasks`
3. Готово — буде шукати паралельно з іншими

## Хостинг (безкоштовно)
- **Railway.app** — безкоштовно до 5$/міс кредиту
- **Fly.io** — є безкоштовний tier
- Просто завантаж папку та запусти `python bot.py`

## Важливо
Rozetka використовує неофіційний внутрішній API — може змінитись.
Якщо перестане працювати — перевір актуальний endpoint в DevTools браузера
(F12 → Network → фільтр "search.rozetka").
