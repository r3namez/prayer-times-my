"""Malaysian prayer times Telegram bot. Data: JAKIM e-solat."""
from __future__ import annotations
import asyncio
import calendar
import logging
import os
import sqlite3
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import httpx
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CallbackQueryHandler, CommandHandler, ContextTypes,
)

from zones import ZONES

# Explode grouped areas into individual cities, all mapping back to the same zone.
CITIES_BY_STATE: dict = {}  # state -> list[(city, zone)]
ALL_CITIES: list = []       # [(state, city, zone)] indexed for callback_data
for _state, _areas in ZONES.items():
    _list = []
    for _group, _zone in _areas.items():
        for _c in [c.strip() for c in _group.split(",")]:
            _list.append((_c, _zone))
            ALL_CITIES.append((_state, _c, _zone))
    _list.sort(key=lambda x: x[0])
    CITIES_BY_STATE[_state] = _list

TOKEN = os.environ["BOT_TOKEN"]
DB = os.environ.get("BOT_DB", "bot.sqlite3")
MYT = ZoneInfo("Asia/Kuala_Lumpur")
PRAYERS = ["Fajr", "Sunrise", "Duhr", "Asr", "Maghrib", "Isha"]
NOTIFY_PRAYERS = ["Fajr", "Sunrise", "Duhr", "Asr", "Maghrib", "Isha"]
FARD = ["Fajr", "Duhr", "Asr", "Maghrib", "Isha"]  # 5 obligatory for check-in
JAKIM_URL = "https://www.e-solat.gov.my/index.php"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bot")

_cache: dict[tuple[str, str], dict] = {}  # (zone, YYYY-MM-DD) -> times


# ---------- DB ----------
def db() -> sqlite3.Connection:
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def db_init() -> None:
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users (
            chat_id INTEGER PRIMARY KEY,
            zone TEXT, state TEXT, city TEXT,
            notify_minutes INTEGER DEFAULT 10,
            subscribed INTEGER DEFAULT 0
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS checkins (
            chat_id INTEGER, day TEXT, prayer TEXT,
            PRIMARY KEY (chat_id, day, prayer)
        )""")


def get_user(chat_id: int) -> sqlite3.Row | None:
    with db() as c:
        return c.execute("SELECT * FROM users WHERE chat_id=?", (chat_id,)).fetchone()


def upsert_user(chat_id: int, **fields) -> None:
    with db() as c:
        c.execute("INSERT OR IGNORE INTO users(chat_id) VALUES(?)", (chat_id,))
        if fields:
            cols = ", ".join(f"{k}=?" for k in fields)
            c.execute(f"UPDATE users SET {cols} WHERE chat_id=?",
                      (*fields.values(), chat_id))


# ---------- JAKIM ----------
async def fetch_times(zone: str, d: datetime) -> dict:
    key = (zone, d.strftime("%Y-%m-%d"))
    if key in _cache:
        return _cache[key]
    params = {"r": "esolatApi/takwimsolat", "period": "today", "zone": zone}
    async with httpx.AsyncClient(timeout=15) as x:
        r = await x.get(JAKIM_URL, params=params)
        r.raise_for_status()
        data = r.json()
    row = data["prayerTime"][0]
    times = {
        "Fajr": row["fajr"][:5],
        "Sunrise": row["syuruk"][:5],
        "Duhr": row["dhuhr"][:5],
        "Asr": row["asr"][:5],
        "Maghrib": row["maghrib"][:5],
        "Isha": row["isha"][:5],
    }
    _cache[key] = times
    return times


def render_table(city: str, d: datetime, times: dict) -> str:
    title = f"{city}, {d.day}-{d.month}-{d.year}"
    name_col = 8
    inner = max(19, len(title) + 4)  # 19 = default body inner width
    time_pad = inner - 17            # trailing spaces after HH:MM
    top = "+" + "-" * inner + "+"
    header = "| " + title.center(inner - 2) + " |"
    mid = "+" + "-" * (name_col + 2) + "+" + "-" * (inner - name_col - 3) + "+"
    lines = [top, header, mid]
    for p in PRAYERS:
        lines.append(f"| {p:<{name_col}} | {times[p]}" + " " * time_pad + "|")
    lines.append(mid)
    return "```\n" + "\n".join(lines) + "\n```"


# ---------- Handlers ----------
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Assalamu alaikum. Malaysian prayer times bot.\n\n"
        "Commands:\n"
        "/setlocation – pick your state & area\n"
        "/prayer – today's prayer times\n"
        "/subscribe – reminders before each prayer\n"
        "/unsubscribe – stop reminders\n"
        "/notifytime <minutes> – lead time (default 10)\n\n"
        "Start with /setlocation."
    )


async def setlocation(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    kb = [[InlineKeyboardButton(s, callback_data=f"st|{s}")] for s in ZONES]
    await update.message.reply_text("Pick your state:", reply_markup=InlineKeyboardMarkup(kb))


async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    parts = q.data.split("|", 2)
    if parts[0] == "st":
        state = parts[1]
        cities = CITIES_BY_STATE[state]
        kb = [[InlineKeyboardButton(city, callback_data=f"c|{ALL_CITIES.index((state, city, zone))}")]
              for city, zone in cities]
        kb.append([InlineKeyboardButton("« back", callback_data="back")])
        # Chunk long lists into 2 columns
        if len(kb) > 12:
            body = kb[:-1]
            paired = [body[i:i+2] for i in range(0, len(body), 2)]
            paired = [[b for row in pair for b in row] for pair in paired]
            kb = paired + [kb[-1]]
        await q.edit_message_text(f"{state} — pick city:", reply_markup=InlineKeyboardMarkup(kb))
    elif parts[0] == "c":
        idx = int(parts[1])
        state, city, zone = ALL_CITIES[idx]
        upsert_user(q.message.chat_id, state=state, city=city, zone=zone)
        await q.edit_message_text(f"✅ Location set: {city}, {state} ({zone}).\nTry /prayer.")
        # Reschedule if subscribed
        u = get_user(q.message.chat_id)
        if u and u["subscribed"]:
            await schedule_user(ctx.application, q.message.chat_id)
    elif parts[0] == "back":
        kb = [[InlineKeyboardButton(s, callback_data=f"st|{s}")] for s in ZONES]
        await q.edit_message_text("Pick your state:", reply_markup=InlineKeyboardMarkup(kb))


async def prayer(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    u = get_user(update.effective_chat.id)
    if not u or not u["zone"]:
        await update.message.reply_text("Set your location first with /setlocation.")
        return
    now = datetime.now(MYT)
    try:
        times = await fetch_times(u["zone"], now)
    except Exception as e:
        log.exception("JAKIM fetch failed")
        await update.message.reply_text(f"Could not fetch prayer times: {e}")
        return
    await update.message.reply_text(render_table(u["city"], now, times), parse_mode="Markdown")


# ---------- Check-in ----------
def _today_str() -> str:
    return datetime.now(MYT).strftime("%Y-%m-%d")


def _done_today(chat_id: int, day: str) -> set:
    with db() as c:
        return {r["prayer"] for r in c.execute(
            "SELECT prayer FROM checkins WHERE chat_id=? AND day=?", (chat_id, day))}


def _checkin_kb(chat_id: int, day: str) -> InlineKeyboardMarkup:
    done = _done_today(chat_id, day)
    row1, row2 = [], []
    for i, p in enumerate(FARD):
        mark = "✅" if p in done else "◻️"
        btn = InlineKeyboardButton(f"{mark} {p}", callback_data=f"ck|{p}")
        (row1 if i < 3 else row2).append(btn)
    return InlineKeyboardMarkup([row1, row2])


def _checkin_text(chat_id: int, day: str) -> str:
    done = _done_today(chat_id, day)
    return (f"🕌 Check-in for {day}\n"
            f"{len(done)}/5 prayers marked.\n"
            "Tap to toggle.")


async def checkin(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    day = _today_str()
    await update.message.reply_text(_checkin_text(chat_id, day), reply_markup=_checkin_kb(chat_id, day))


async def on_checkin_toggle(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    log.info("checkin toggle: data=%r chat=%s", q.data, q.message.chat_id)
    await q.answer()
    prayer = q.data.split("|", 1)[1]
    day = _today_str()
    chat_id = q.message.chat_id
    with db() as c:
        cur = c.execute("DELETE FROM checkins WHERE chat_id=? AND day=? AND prayer=?",
                        (chat_id, day, prayer))
        if cur.rowcount == 0:
            c.execute("INSERT INTO checkins(chat_id, day, prayer) VALUES(?,?,?)",
                      (chat_id, day, prayer))
    await q.edit_message_text(_checkin_text(chat_id, day),
                              reply_markup=_checkin_kb(chat_id, day))


async def streak(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    today = datetime.now(MYT).date()
    with db() as c:
        rows = c.execute(
            "SELECT day, COUNT(*) n FROM checkins WHERE chat_id=? GROUP BY day HAVING n=5",
            (chat_id,)).fetchall()
    full_days = {r["day"] for r in rows}
    # Count back from today (or yesterday if today incomplete).
    start = today if today.isoformat() in full_days else today - timedelta(days=1)
    n = 0
    d = start
    while d.isoformat() in full_days:
        n += 1
        d -= timedelta(days=1)
    await update.message.reply_text(f"🔥 Current streak: {n} day{'s' if n != 1 else ''}.")


async def month(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    today = datetime.now(MYT).date()
    y, m = today.year, today.month
    first, last = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    with db() as c:
        rows = c.execute(
            "SELECT day, COUNT(*) n FROM checkins WHERE chat_id=? AND day>=? AND day<=? GROUP BY day",
            (chat_id, first.isoformat(), last.isoformat())).fetchall()
    counts = {r["day"]: r["n"] for r in rows}

    def cell(d: int) -> str:
        if d == 0:
            return "  "
        iso = date(y, m, d).isoformat()
        n = counts.get(iso, 0)
        if n == 5: return "✅"
        if n > 0:  return "•·"  # partial
        if date(y, m, d) > today: return " ·"
        return "··"

    lines = [f"📅 {calendar.month_name[m]} {y}", "Mo Tu We Th Fr Sa Su"]
    for week in calendar.monthcalendar(y, m):
        lines.append(" ".join(cell(d) for d in week))
    full = sum(1 for n in counts.values() if n == 5)
    lines.append(f"\n✅ {full} full day{'s' if full != 1 else ''} this month.")
    await update.message.reply_text("```\n" + "\n".join(lines) + "\n```", parse_mode="Markdown")


async def next_prayer(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    u = get_user(update.effective_chat.id)
    if not u or not u["zone"]:
        await update.message.reply_text("Set your location first with /setlocation.")
        return
    now = datetime.now(MYT)
    try:
        times = await fetch_times(u["zone"], now)
    except Exception as e:
        await update.message.reply_text(f"Could not fetch prayer times: {e}")
        return
    for p in PRAYERS:
        hh, mm = map(int, times[p].split(":"))
        pdt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if pdt > now:
            diff = pdt - now
            h, m = divmod(int(diff.total_seconds()) // 60, 60)
            await update.message.reply_text(
                f"⏳ Next: {p} at {times[p]} — in {h}h {m}m."
            )
            return
    # Everything past — next is tomorrow's Fajr (drift is seconds, reuse today's).
    hh, mm = map(int, times["Fajr"].split(":"))
    tomorrow = now.replace(hour=hh, minute=mm, second=0, microsecond=0) + timedelta(days=1)
    diff = tomorrow - now
    h, m = divmod(int(diff.total_seconds()) // 60, 60)
    await update.message.reply_text(
        f"⏳ Next: Fajr tomorrow at {times['Fajr']} — in {h}h {m}m."
    )


async def subscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    u = get_user(chat_id)
    if not u or not u["zone"]:
        await update.message.reply_text("Set your location first with /setlocation.")
        return
    upsert_user(chat_id, subscribed=1)
    await schedule_user(ctx.application, chat_id)
    await update.message.reply_text("🔔 Subscribed. You'll be reminded before each prayer.")


async def unsubscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    upsert_user(chat_id, subscribed=0)
    for job in ctx.application.job_queue.get_jobs_by_name(f"user-{chat_id}"):
        job.schedule_removal()
    await update.message.reply_text("🔕 Unsubscribed.")


async def notifytime(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Usage: /notifytime <minutes>  (0–60)")
        return
    m = int(ctx.args[0])
    if not 0 <= m <= 60:
        await update.message.reply_text("Minutes must be 0–60.")
        return
    chat_id = update.effective_chat.id
    upsert_user(chat_id, notify_minutes=m)
    await update.message.reply_text(f"⏰ Lead time set to {m} minutes.")
    u = get_user(chat_id)
    if u and u["subscribed"]:
        await schedule_user(ctx.application, chat_id)


# ---------- Scheduling ----------
async def schedule_user(app: Application, chat_id: int) -> None:
    """Clear this user's pending reminders and schedule today's remaining ones."""
    for job in app.job_queue.get_jobs_by_name(f"user-{chat_id}"):
        job.schedule_removal()
    u = get_user(chat_id)
    if not u or not u["subscribed"] or not u["zone"]:
        return
    now = datetime.now(MYT)
    try:
        times = await fetch_times(u["zone"], now)
    except Exception:
        log.exception("schedule_user: fetch failed for %s", chat_id)
        return
    lead = int(u["notify_minutes"])
    for p in NOTIFY_PRAYERS:
        hh, mm = map(int, times[p].split(":"))
        prayer_dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        remind_dt = prayer_dt - timedelta(minutes=lead)
        if remind_dt <= now:
            continue
        app.job_queue.run_once(
            reminder_job,
            when=remind_dt,
            name=f"user-{chat_id}",
            data={"chat_id": chat_id, "prayer": p, "hhmm": times[p], "lead": lead},
            job_kwargs={"misfire_grace_time": 3600},
        )


async def reminder_job(ctx: ContextTypes.DEFAULT_TYPE) -> None:
    d = ctx.job.data
    msg = f"👋 Hey! It's almost time for {d['prayer']}. It's at {d['hhmm']}."
    await ctx.bot.send_message(d["chat_id"], msg)


async def daily_reschedule(ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """Rebuild all subscribers' reminders for the new day."""
    _cache.clear()
    with db() as c:
        rows = c.execute("SELECT chat_id FROM users WHERE subscribed=1 AND zone IS NOT NULL").fetchall()
    for r in rows:
        await schedule_user(ctx.application, r["chat_id"])


# ---------- Bootstrap ----------
async def post_init(app: Application) -> None:
    await app.bot.set_my_commands([
        BotCommand("prayer", "Today's prayer times"),
        BotCommand("next", "Time until next prayer"),
        BotCommand("checkin", "Mark today's prayers done"),
        BotCommand("streak", "Current streak of full days"),
        BotCommand("month", "This month's check-in calendar"),
        BotCommand("setlocation", "Set your state and area"),
        BotCommand("subscribe", "Subscribe to prayer reminders"),
        BotCommand("unsubscribe", "Stop reminders"),
        BotCommand("notifytime", "Minutes before prayer to notify"),
        BotCommand("start", "Help"),
    ])
    # On startup, schedule today's remaining reminders for existing subscribers.
    with db() as c:
        rows = c.execute("SELECT chat_id FROM users WHERE subscribed=1 AND zone IS NOT NULL").fetchall()
    for r in rows:
        await schedule_user(app, r["chat_id"])


def main() -> None:
    db_init()
    app = (Application.builder().token(TOKEN)
           .connect_timeout(30).read_timeout(30).write_timeout(30).pool_timeout(30)
           .post_init(post_init).build())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("setlocation", setlocation))
    app.add_handler(CommandHandler("prayer", prayer))
    app.add_handler(CommandHandler("next", next_prayer))
    app.add_handler(CommandHandler("checkin", checkin))
    app.add_handler(CommandHandler("streak", streak))
    app.add_handler(CommandHandler("month", month))
    app.add_handler(CallbackQueryHandler(on_checkin_toggle, pattern=r"^ck\|"))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe))
    app.add_handler(CommandHandler("notifytime", notifytime))
    app.add_handler(CallbackQueryHandler(on_button, pattern=r"^(st\||c\||ar\||back$)"))
    async def _unhandled_cb(u, c):
        log.warning("unhandled callback: %r", u.callback_query.data)
        await u.callback_query.answer("Button expired — send /checkin again")
    async def _err(u, c):
        log.exception("handler error", exc_info=c.error)
    app.add_handler(CallbackQueryHandler(_unhandled_cb))
    app.add_error_handler(_err)
    app.job_queue.run_daily(daily_reschedule, time=time(0, 5, tzinfo=MYT), name="daily-reschedule")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()


# ---------- self-check ----------
def _selfcheck() -> None:
    times = {"Fajr": "04:40", "Sunrise": "05:58", "Duhr": "12:14",
             "Asr": "15:38", "Maghrib": "18:23", "Isha": "19:41"}
    out = render_table("Male'", datetime(2026, 7, 4), times)
    assert "| Fajr     | 04:40  |" in out, out
    assert "|  Male', 4-7-2026  |" in out, out
    assert "+----------+--------+" in out
    # every zone code well-formed
    for state, areas in ZONES.items():
        for name, code in areas.items():
            assert len(code) == 5 and code[:3].isalpha() and code[3:].isdigit(), (state, name, code)
    print("ok")


if os.environ.get("SELFCHECK"):
    _selfcheck()
