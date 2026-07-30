# Namaadhu Vaguthu MY

Telegram bot for Malaysian prayer times. Data from JAKIM e-solat.

## Setup

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export BOT_TOKEN=... # from @BotFather
python bot.py
```

Optional self-check (no network, no token needed):

```bash
SELFCHECK=1 BOT_TOKEN=x python -c "import bot; bot._selfcheck()"
```

## Commands

- `/setlocation` – pick state, then area (JAKIM zone)
- `/prayer` – today's times
- `/subscribe` / `/unsubscribe` – reminders
- `/notifytime <minutes>` – lead time (default 10)
