import asyncio
import logging
import os
import random
import sqlite3
import time
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)
from aiogram.types import ErrorEvent

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DB_PATH = os.getenv("DB_PATH", "bot.db")

print("=== BOT v19 (SQLite + ошибки + новости + страницы) ===")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

bot = Bot(token=TOKEN)
dp = Dispatcher()

BOT_NAME = "@love_fantasies_rp_bot"
PENDING_SUGGEST = set()
LUCK_COOLDOWN = 15
last_luck_use = {}
PER_PAGE = 7

ACTIONS = {
    # ---------- Базовые ----------
    "hug": {
        "label": "Обнять",
        "keywords": ["обнять", "обня", "hug"],
        "offer": "{actor} хочет тебя обнять",
        "accepted": "{responder} принял(а) обнимашки",
        "declined": "{responder} отказался(ась) от обнимашек",
    },
    "kiss": {
        "label": "Поцеловать",
        "keywords": ["поцелу", "целовать", "kiss", "чмок"],
        "offer": "{actor} целует тебя",
        "accepted": "{responder} ответил(а) на поцелуй",
        "declined": "{responder} увернулся(лась)",
    },
    "pet": {
        "label": "Погладить",
        "keywords": ["поглад", "гладить", "pet"],
        "offer": "{actor} хочет погладить тебя",
        "accepted": "{responder} разрешил(а) себя погладить",
        "declined": "{responder} отвернулся(лась)",
    },
    "pinch": {
        "label": "Ущипнуть",
        "keywords": ["щип", "pinch"],
        "offer": "{actor} целится ущипнуть тебя",
        "accepted": "{responder} получил(а) щипок — «ай, больно!»",
        "declined": "{responder} успел(а) увернуться",
    },
    "smack": {
        "label": "Шлепнуть по попке",
        "keywords": ["шлеп", "попк", "smack"],
        "offer": "{actor} замахивается шлепнуть тебя по попке",
        "accepted": "{responder} получил(а) шлепок по попке",
        "declined": "{responder} ловко увернулся(лась)",
    },
    "slap": {
        "label": "Пощёчина («но-но»)",
        "keywords": ["пощечин", "щёлк", "slap"],
        "offer": "{actor} отвесила звонкую пощечину со словами: «Но-но, парнища» 👋",
        "accepted": "{responder} хихикнул — ладно, было весело 💕",
        "declined": "{responder} нахмурился — за что?..",
    },
    "air_kiss": {
        "label": "Воздушный поцелуй",
        "keywords": ["воздушный", "чмок в воздух", "air_kiss"],
        "offer": "{actor} посылает тебе воздушный поцелуй 🌬️",
        "accepted": "{responder} поймал(а) его — как мило ✨",
        "declined": "❌ {responder} не поймал(а) поцелуй",
    },
    "whisper": {
        "label": "Прошептать на ушко",
        "keywords": ["шёпот", "шептать", "whisper", "на ушко"],
        "offer": "{actor} шепчет тебе на ушко 🤫",
        "accepted": "{responder} прислушался(ась) — и ему/ей понравилось",
        "declined": "❌ {responder} попросил(а) говорить громче",
    },
    "compliment": {
        "label": "Сказать комплимент",
        "keywords": ["комплимент", "ты красивый", "ты милая"],
        "offer": "{actor} говорит тебе комплимент",
        "accepted": "{responder} покраснел(а) — спасибо 💕",
        "declined": "❌ {responder} смутился(ась) и отвернулся(лась)",
    },
    "cuddle": {
        "label": "Прижаться и посидеть",
        "keywords": ["прижаться", "посидеть рядом", "cuddle"],
        "offer": "{actor} предлагает просто прижаться и посидеть рядом",
        "accepted": "🤗 {responder} прижался(ась) — тепло и спокойно",
        "declined": "❌ {responder} пока не готов(а) к такому",
    },
    "tickle": {
        "label": "Пощекотать",
        "keywords": ["щекот", "tickle", "пощекотать"],
        "offer": "{actor} хочет тебя пощекотать 😊",
        "accepted": "😆 {responder} засмеялся(ась) — это весело!",
        "declined": "❌ {responder} увернулся(ась)",
    },
    "dance": {
        "label": "Пригласить на танец",
        "keywords": ["танец", "танцевать", "dance"],
        "offer": "{actor} приглашает тебя на медленный танец",
        "accepted": "💃 {responder} согласился(ась) — вы танцуете",
        "declined": "❌ {responder} отказался(ась), но улыбнулся(ась)",
    },
    "sweet_msg": {
        "label": "Отправить милое сообщение",
        "keywords": ["сообщение", "написать", "sweet_msg"],
        "offer": "{actor} отправляет тебе милое сообщение",
        "accepted": "{responder} прочитал(а) и улыбнулся(ась) 💕",
        "declined": "❌ {responder} отложил(а) телефон",
    },
    "massage": {
        "label": "Сделать массаж",
        "keywords": ["массаж", "массировать"],
        "offer": "{actor} предлагает сделать тебе лёгкий массаж",
        "accepted": "{responder} согласился — как приятно ✨",
        "declined": "❌ {responder} пока не хочет этого",
    },
    # ---------- Лёгкий флирт ----------
    "smile": {
        "label": "Улыбнуться загадочно",
        "keywords": ["загадочн", "улыбк", "smile"],
        "offer": "{actor} ловит твой взгляд и загадочно улыбается 😏",
        "accepted": "{responder} улыбнулся(ась) в ответ — и вот уже никто не смотрит в сторону",
        "declined": "❌ {responder} сделал(а) вид, что не заметил(а)",
    },
    "wink": {
        "label": "Игриво подмигнуть",
        "keywords": ["подмиг", "wink"],
        "offer": "{actor} игриво подмигивает тебе 😉",
        "accepted": "{responder} подмигнул(а) в ответ — соучастники найдены",
        "declined": "❌ {responder} нахмурился(лась) — не оценил(а)",
    },
    "naughty_whisper": {
        "label": "Шепнуть дерзость на ушко",
        "keywords": ["дерзость", "дерзко шепн", "naughty"],
        "offer": "{actor} наклоняется и шепчет тебе дерзость на ушко 🤫",
        "accepted": "{responder} зарделся(ась) — но улыбка выдаёт, что понравилось",
        "declined": "❌ {responder} возмущённо шикает: «Фу, какой нахал(ка)!»",
    },
    "neck_kiss": {
        "label": "Поцеловать в шею",
        "keywords": ["в шею", "шею", "neck_kiss"],
        "offer": "{actor} хочет нежно поцеловать тебя в шею",
        "accepted": "{responder} подставил(а) шею — поцелуй мягкий и тёплый 💕",
        "declined": "❌ {responder} отдёрнулся(ась): «Слишком быстро!»",
    },
    "back_hug": {
        "label": "Обнять сзади",
        "keywords": ["сзади", "со спины", "hug_back"],
        "offer": "{actor} подходит сзади и обнимает тебя",
        "accepted": "{responder} прижимается спиной — тепло и спокойно",
        "declined": "❌ {responder} выскальзывает из объятий",
    },
    "lean_in": {
        "label": "Прижаться всем телом",
        "keywords": ["всем телом", "прижаться всем", "lean_in"],
        "offer": "{actor} прижимается к тебе всем телом",
        "accepted": "{responder} тает в объятиях — так хорошо",
        "declined": "❌ {responder} отступает на шаг",
    },
    "play_hair": {
        "label": "Играть с волосами",
        "keywords": ["волос", "прядь на палец", "hair_play"],
        "offer": "{actor} играет с твоими волосами, накручивая прядь на палец",
        "accepted": "{responder} прикрывает глаза — как приятно",
        "declined": "❌ {responder} мягко отстраняет руку",
    },
    # ---------- Дерзкий флирт ----------
    "whisper_tease": {
        "label": "Дразнить шёпотом",
        "keywords": ["дразнить", "ну что боишься", "tease"],
        "offer": "{actor} дразнит тебя шёпотом: «Ну что, боишься?..»",
        "accepted": "{responder} смеётся: «Нет. А ты?»",
        "declined": "❌ {responder} гордо молчит",
    },
    "lip_kiss": {
        "label": "Поцеловать в губы",
        "keywords": ["в губы", "губы", "lip_kiss"],
        "offer": "{actor} хочет поцеловать тебя в губы",
        "accepted": "{responder} отвечает на поцелуй — нежно и смело 💋",
        "declined": "❌ {responder} подставил(а) щёку: «Не сегодня»",
    },
    "pull_cloak": {
        "label": "Стянуть с плеч накидку",
        "keywords": ["накидк", "с плеч", "стянуть"],
        "offer": "{actor} аккуратно стягивает с твоих плеч накидку",
        "accepted": "{responder} позволяет — и замирает в ожидании",
        "declined": "❌ {responder} придерживает накидку: «Рано ещё»",
    },
    "lap_sit": {
        "label": "Посадить к себе на колени",
        "keywords": ["колени", "на колени", "lap_sit"],
        "offer": "{actor} похлопывает по коленям: «Присаживайся» 😏",
        "accepted": "{responder} садится — теперь близко-близко",
        "declined": "❌ {responder} демонстративно остаётся стоять",
    },
    "remove_shoes": {
        "label": "Снять с тебя обувь",
        "keywords": ["обувь", "снять обувь", "remove_shoes"],
        "offer": "{actor} опускается на колено и снимает с тебя обувь",
        "accepted": "{responder} облегчённо выдыхает — усталость как рукой сняло",
        "declined": "❌ {responder} прячет ноги: «Сам(а) справлюсь!»",
    },
    "blanket": {
        "label": "Накинуть одеяло на нас",
        "keywords": ["одеял", "плед", "blanket"],
        "offer": "{actor} накрывает вас обоих одним одеялом 🛏️",
        "accepted": "{responder} устраивается под одеялом — уютно и щекотно",
        "declined": "❌ {responder} забирает одеяло себе целиком",
    },
    "dark_corner": {
        "label": "Увести в тёмный угол",
        "keywords": ["угол", "тёмн", "dark_corner"],
        "offer": "{actor} кивает в сторону тёмного угла: «Пойдём?»",
        "accepted": "{responder} идёт следом — что там будет, знает только тьма",
        "declined": "❌ {responder} остаётся на свету",
    },
    "lets_go": {
        "label": "Шепнуть «пойдём отсюда»",
        "keywords": ["пойдём отсюда", "уйдём", "lets_go"],
        "offer": "{actor} шепчет тебе на ухо: «Пойдём отсюда…»",
        "accepted": "{responder} хватает куртку: «Веду!»",
        "declined": "❌ {responder} показывает на толпу: «Мне тут хорошо»",
    },
    "sofa": {
        "label": "Улечься рядом на диван",
        "keywords": ["диван", "улечься", "sofa"],
        "offer": "{actor} приглашает улечься рядом на диван",
        "accepted": "{responder} устраивается рядом — плечо к плечу",
        "declined": "❌ {responder} предпочитает кресло",
    },
    "wrist_kiss": {
        "label": "Прижаться губами к запястью",
        "keywords": ["запясть", "wrist_kiss"],
        "offer": "{actor} берёт твою руку и прижимается губами к запястью",
        "accepted": "{responder} чувствует мурашки — до самых пальцев",
        "declined": "❌ {responder} отдёргивает руку: «Эй, щекотно!»",
    },
    # ---------- Дерзко-романтический ----------
    "collarbone": {
        "label": "Провести губами по ключице",
        "keywords": ["ключиц", "collarbone"],
        "offer": "{actor} проводит губами по твоей ключице",
        "accepted": "{responder} замирает, задерживая дыхание",
        "declined": "❌ {responder} поправляет воротник: «Осторожнее»",
    },
    "hand_waist": {
        "label": "Положить руку на талию",
        "keywords": ["талию", "талия", "hand_waist"],
        "offer": "{actor} кладёт руку тебе на талию",
        "accepted": "{responder} придвигается ближе, не отстраняясь",
        "declined": "❌ {responder} мягко убирает руку",
    },
    "tuck_hair": {
        "label": "Заправить прядь за ухо",
        "keywords": ["за ухо", "заправить прядь", "tuck_hair"],
        "offer": "{actor} заправляет прядь тебе за ухо и задерживает взгляд",
        "accepted": "{responder} не отводит глаз — тишина громче слов",
        "declined": "❌ {responder} отворачивается, пряча румянец",
    },
    "temple_kiss": {
        "label": "Поцеловать в висок",
        "keywords": ["висок", "temple_kiss"],
        "offer": "{actor} целует тебя в висок",
        "accepted": "{responder} прижимается виском в ответ — доверительно и нежно",
        "declined": "❌ {responder} слегка отстраняется",
    },
    "back_stroke": {
        "label": "Погладить по спине",
        "keywords": ["по спине", "спин", "back_stroke"],
        "offer": "{actor} медленно поглаживает тебя по спине",
        "accepted": "{responder} млеет — тепло расходится по телу",
        "declined": "❌ {responder} просит не трогать",
    },
    "dream_whisper": {
        "label": "Шепнуть, о чём мечтал(а) ночью",
        "keywords": ["мечта", "о чём", "dream_whisper"],
        "offer": "{actor} шепчет тебе на ухо, о чём мечтал(а) этой ночью 👀",
        "accepted": "{responder} замирает: «Ну ты и смельчак(чка)…»",
        "declined": "❌ {responder} делает круглые глаза",
    },
    "stay_minute": {
        "label": "Попросить остаться на минутку",
        "keywords": ["остан", "минутк", "stay_minute"],
        "offer": "{actor} просит: «Останься ещё на минутку…»",
        "accepted": "{responder} остаётся — и минутка явно затянется",
        "declined": "❌ {responder} смотрит на часы: «Мне пора…»",
    },
    "slow_dance": {
        "label": "Вести медленный танец без музыки",
        "keywords": ["без музыки", "медленный танец", "slow_dance"],
        "offer": "{actor} ведёт тебя в медленный танец без музыки",
        "accepted": "{responder} плывёт в такт — кажется, играет целый оркестр",
        "declined": "❌ {responder} шутит, что не умеет танцевать",
    },
}

# ---------- БАЗА ДАННЫХ ----------
_conn = sqlite3.connect(DB_PATH)
_conn.execute("PRAGMA journal_mode=WAL")


def init_db():
    cur = _conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id    INTEGER PRIMARY KEY,
            first_name TEXT,
            invited_by INTEGER,
            joined_at  TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS counters (
            name  TEXT PRIMARY KEY,
            value INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS action_counts (
            action TEXT PRIMARY KEY,
            count  INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS referrals (
            inviter_id INTEGER PRIMARY KEY,
            count      INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS subscribers (
            user_id INTEGER PRIMARY KEY
        );
    """)
    for action in ACTIONS:
        cur.execute(
            "INSERT OR IGNORE INTO action_counts (action, count) VALUES (?, 0)",
            (action,),
        )
    for name in [
        "starts", "actions_menu", "offers_sent", "accepted", "declined",
        "luck_used", "suggest_started", "suggest_sent", "suggest_dropped",
    ]:
        cur.execute("INSERT OR IGNORE INTO counters (name, value) VALUES (?, 0)", (name,))
    _conn.commit()


def bump_counter(name: str, by: int = 1):
    _conn.execute(
        "INSERT INTO counters (name, value) VALUES (?, ?) "
        "ON CONFLICT(name) DO UPDATE SET value = value + ?",
        (name, by, by),
    )
    _conn.commit()


def get_counter(name: str) -> int:
    row = _conn.execute("SELECT value FROM counters WHERE name = ?", (name,)).fetchone()
    return row[0] if row else 0


def bump_action(action: str):
    _conn.execute("UPDATE action_counts SET count = count + 1 WHERE action = ?", (action,))
    _conn.commit()


def top_actions(limit: int = 40):
    return _conn.execute(
        "SELECT action, count FROM action_counts ORDER BY count DESC LIMIT ?",
        (limit,),
    ).fetchall()


def add_user(user_id: int, first_name: str, invited_by: int | None = None) -> bool:
    """Возвращает True, если пользователь новый."""
    cur = _conn.execute(
        "INSERT OR IGNORE INTO users (user_id, first_name, invited_by) VALUES (?, ?, ?)",
        (user_id, first_name, invited_by),
    )
    _conn.commit()
    return cur.rowcount > 0


def all_users():
    return _conn.execute("SELECT user_id, first_name FROM users").fetchall()


def user_ids():
    return [row[0] for row in _conn.execute("SELECT user_id FROM users")]


def bump_referral(inviter_id: int):
    _conn.execute(
        "INSERT INTO referrals (inviter_id, count) VALUES (?, 1) "
        "ON CONFLICT(inviter_id) DO UPDATE SET count = count + 1",
        (inviter_id,),
    )
    _conn.commit()


def top_inviters(limit: int = 5):
    return _conn.execute(
        "SELECT inviter_id, count FROM referrals ORDER BY count DESC LIMIT ?", (limit,)
    ).fetchall()


def invited_total() -> int:
    return _conn.execute(
        "SELECT COUNT(*) FROM users WHERE invited_by IS NOT NULL"
    ).fetchone()[0]


def is_subscribed(user_id: int) -> bool:
    return _conn.execute(
        "SELECT 1 FROM subscribers WHERE user_id = ?", (user_id,)
    ).fetchone() is not None


def set_subscribed(user_id: int, value: bool):
    if value:
        _conn.execute("INSERT OR IGNORE INTO subscribers (user_id) VALUES (?)", (user_id,))
    else:
        _conn.execute("DELETE FROM subscribers WHERE user_id = ?", (user_id,))
    _conn.commit()


def all_subscribers():
    return [row[0] for row in _conn.execute("SELECT user_id FROM subscribers")]
# ---------------------------------


def action_keyboard(action: str, actor_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Принять", callback_data=f"rp:{action}:yes:{actor_id}"),
        InlineKeyboardButton(text="❌ Отказаться", callback_data=f"rp:{action}:no:{actor_id}"),
    ]])


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📌 Все команды", callback_data="show_actions"),
            InlineKeyboardButton(text="🎲 Испытать удачу", callback_data="luck"),
        ],
        [
            InlineKeyboardButton(text="✉️ Пригласить друга", callback_data="invite"),
            InlineKeyboardButton(text="💡 Предложить идею", callback_data="suggest"),
        ],
        [
            InlineKeyboardButton(text="📰 Новости обновлений", callback_data="news"),
        ],
    ])


def pages_count() -> int:
    return (len(ACTIONS) + PER_PAGE - 1) // PER_PAGE


def actions_menu(page: int = 0, prefix: str = "action") -> InlineKeyboardMarkup:
    page = max(0, min(page, pages_count() - 1))
    items = list(ACTIONS.items())
    chunk = items[page * PER_PAGE:(page + 1) * PER_PAGE]

    rows = [
        [InlineKeyboardButton(text=item["label"], callback_data=f"{prefix}:{action}")]
        for action, item in chunk
    ]

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="← Назад", callback_data=f"page:{page - 1}:{prefix}"))
    if page < pages_count() - 1:
        nav.append(InlineKeyboardButton(text="Далее →", callback_data=f"page:{page + 1}:{prefix}"))
    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton(text="↩ В главное меню", callback_data="main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cancel_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩ Вернуться в меню", callback_data="main")]
    ])


def invite_menu(user_id: int) -> InlineKeyboardMarkup:
    link = f"https://t.me/{BOT_NAME.lstrip('@')}?start=invite_{user_id}"
    share_text = (
        "Нашёл бот, где можно отправлять обнимашки, поцелуи и другие нежности 💕\n"
        "Заходи: жмёшь действие — и оно летит тому, кого выберешь. "
        "А «Испытать удачу» отправляет нежность случайному человеку!\n"
        f"{link}"
    )
    share_url = f"https://t.me/share/url?url={quote(link)}&text={quote(share_text)}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 Поделиться", url=share_url)],
        [InlineKeyboardButton(text="↩ В главное меню", callback_data="main")],
    ])


@dp.callback_query(F.data == "show_actions")
async def show_actions(callback: CallbackQuery):
    bump_counter("actions_menu")
    await callback.message.edit_text("Выбери действие 💕", reply_markup=actions_menu())
    await callback.answer()


@dp.callback_query(F.data.startswith("page:"))
async def change_page(callback: CallbackQuery):
    _, page_str, prefix = callback.data.split(":")
    page = int(page_str)

    if prefix == "luck":
        text = "🎲 Испытать удачу. Выбери действие — и оно улетит случайному человеку."
    else:
        text = "Выбери действие 💕"

    await callback.message.edit_text(text, reply_markup=actions_menu(page, prefix))
    await callback.answer()


@dp.callback_query(F.data.startswith("action:"))
async def send_action(callback: CallbackQuery):
    action = callback.data.split(":", 1)[1]
    item = ACTIONS.get(action)
    if not item:
        await callback.answer("Что-то пошло не так", show_alert=True)
        return
    bump_counter("offers_sent")
    bump_action(action)
    actor = callback.from_user.first_name or "Кто-то"
    await bot.send_message(
        chat_id=callback.message.chat.id,
        text=item["offer"].format(actor=actor),
        reply_markup=action_keyboard(action, callback.from_user.id),
    )
    await callback.answer()


@dp.callback_query(F.data == "invite")
async def invite_callback(callback: CallbackQuery):
    uid = callback.from_user.id
    row = _conn.execute("SELECT count FROM referrals WHERE inviter_id = ?", (uid,)).fetchone()
    count = row[0] if row else 0
    await callback.message.edit_text(
        f"✉️ Твоя личная ссылка:\n"
        f"https://t.me/{BOT_NAME.lstrip('@')}?start=invite_{uid}\n\n"
        f"Ты уже пригласил(а): {count}\n\n"
        "Нажми «Поделиться» — Telegram сам предложит, куда отправить ссылку.",
        reply_markup=invite_menu(uid),
    )
    await callback.answer()


@dp.callback_query(F.data == "suggest")
async def suggest_start(callback: CallbackQuery):
    bump_counter("suggest_started")
    PENDING_SUGGEST.add(callback.from_user.id)
    await callback.message.edit_text(
        "Напиши свою идею для бота. Для возврата нажми «↩ Вернуться в меню».",
        reply_markup=cancel_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == "main")
async def to_main(callback: CallbackQuery):
    if callback.from_user.id in PENDING_SUGGEST:
        PENDING_SUGGEST.discard(callback.from_user.id)
        bump_counter("suggest_dropped")
    await callback.message.edit_text(
        "Ну-ну, кто здесь хочет немного нежностей? 😏\n\nВыбирай кнопку — и вперёд 💋",
        reply_markup=main_menu(),
    )
    await callback.answer()


@dp.callback_query(F.data == "news")
async def news_toggle(callback: CallbackQuery):
    uid = callback.from_user.id
    subscribed = is_subscribed(uid)

    if subscribed:
        set_subscribed(uid, False)
        text = "Выписал(а). Новости об обновлениях больше не придут 🙃"
    else:
        set_subscribed(uid, True)
        text = (
            "Подписался(ась) на новости! 💕\n\n"
            "Теперь, когда у бота появятся новые действия или фишки, "
            "первым узнаешь именно ты."
        )

    button = InlineKeyboardButton(
        text="🔔 Подписаться" if not subscribed else "🔕 Отписаться",
        callback_data="news",
    )
    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[button]]),
    )
    await callback.answer()


@dp.inline_query()
async def inline_actions(inline_query: InlineQuery):
    actor = inline_query.from_user.first_name
    q = inline_query.query.lower().strip()

    if not q:
        keys = list(ACTIONS)
    else:
        keys = [k for k, item in ACTIONS.items() if any(kw in q for kw in item["keywords"])]

    results = []
    for action in keys:
        item = ACTIONS[action]
        results.append(
            InlineQueryResultArticle(
                id=action,
                title=item["label"],
                description="Отправит предложение с кнопками",
                input_message_content=InputTextMessageContent(
                    message_text=item["offer"].format(actor=actor),
                ),
                reply_markup=action_keyboard(action, inline_query.from_user.id),
            )
        )

    if not results:
        results.append(
            InlineQueryResultArticle(
                id="hint",
                title="Нет такого действия",
                description="Выбери действие в меню",
                input_message_content=InputTextMessageContent(
                    message_text="Выбери действие в меню 💕",
                ),
            )
        )

    await inline_query.answer(results, cache_time=1, is_personal=True)


@dp.callback_query(F.data.startswith("rp:"))
async def rp_callback(callback: CallbackQuery):
    _, action, decision, actor_id_str = callback.data.split(":")
    actor_id = int(actor_id_str)

    if callback.from_user.id == actor_id:
        await callback.answer("Нельзя отвечать на собственное сообщение", show_alert=True)
        return

    if decision == "yes":
        bump_counter("accepted")
    else:
        bump_counter("declined")

    item = ACTIONS[action]
    text = (item["accepted"] if decision == "yes" else item["declined"]).format(
        responder=callback.from_user.first_name,
    )

    if callback.inline_message_id:
        await bot.edit_message_text(inline_message_id=callback.inline_message_id, text=text)
    elif callback.message:
        await callback.message.edit_text(text)

    await callback.answer()


@dp.callback_query(F.data == "luck")
async def luck_start(callback: CallbackQuery):
    bump_counter("luck_used")
    await callback.message.edit_text(
        "🎲 Испытать удачу. Выбери действие — и оно улетит случайному человеку.",
        reply_markup=actions_menu(0, "luck"),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("luck:"))
async def luck_send(callback: CallbackQuery):
    action = callback.data.split(":", 1)[1]
    item = ACTIONS.get(action)
    if not item:
        await callback.answer("Неизвестное действие", show_alert=True)
        return

    uid = callback.from_user.id
    fname = callback.from_user.first_name or "Кто-то"

    now = time.time()
    if now - last_luck_use.get(uid, 0) < LUCK_COOLDOWN:
        await callback.answer(
            f"⏳ Подожди. С последнего броска прошло мало времени — примерно {int(LUCK_COOLDOWN - (now - last_luck_use[uid]))} секунд.",
            show_alert=True,
        )
        return
    last_luck_use[uid] = now

    others = [(u, f) for u, f in all_users() if u != uid]
    if not others:
        await callback.answer(
            "Пока не с кем играть. Пусть кто-нибудь ещё нажмёт /start 😊", show_alert=True
        )
        return

    target_id, target_name = random.choice(others)

    try:
        await bot.send_message(
            chat_id=target_id,
            text=item["offer"].format(actor=fname),
            reply_markup=action_keyboard(action, uid),
        )
    except Exception:
        await callback.message.edit_text(
            "Не получилось доставить: этот человек, скорее всего, заблокировал бота. Попробуй ещё раз.",
            reply_markup=main_menu(),
        )
        await callback.answer()
        return

    bump_counter("offers_sent")
    bump_action(action)

    await callback.message.edit_text(
        f"Твоё «{item['label']}» улетело к {target_name}. Что ответит — узнаем, когда он нажмёт кнопку 💕",
        reply_markup=main_menu(),
    )
    await callback.answer()


@dp.message(Command("id"))
async def cmd_id(message: Message):
    await message.answer(f"Твой chat_id: {message.chat.id}\nADMIN_ID: {ADMIN_ID}")


@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("Эта команда только для создателя 🤫")
        return

    top = top_actions()
    top_lines = "\n".join(
        f"• {ACTIONS[action]['label']}: {count}" for action, count in top if count > 0
    ) or "• пока пусто"

    names = {uid: fname for uid, fname in all_users()}
    inviter_lines = "\n".join(
        f"• {names.get(inviter_id, 'кто-то')} — {count}"
        for inviter_id, count in top_inviters() if count > 0
    ) or "• пока никто никого не позвал"

    unanswered = get_counter("offers_sent") - get_counter("accepted") - get_counter("declined")

    await message.answer(
        "📊 Статистика бота\n\n"
        f"👥 Уникальных пользователей: {len(all_users())}\n"
        f"🚀 Нажатий /start: {get_counter('starts')}\n"
        f"✉️ Пришли по приглашению: {invited_total()}\n\n"
        f"💌 Предложений отправлено: {get_counter('offers_sent')}\n"
        f"✅ Принято: {get_counter('accepted')}\n"
        f"❌ Отклонено: {get_counter('declined')}\n"
        f"⌛ Без ответа: {unanswered}\n\n"
        f"🎲 Бросков «удачи»: {get_counter('luck_used')}\n"
        f"📰 Подписчиков на новости: {len(all_subscribers())}\n\n"
        f"💬 Идей: начато {get_counter('suggest_started')} | отправлено {get_counter('suggest_sent')} | брошено {get_counter('suggest_dropped')}\n\n"
        "🔥 Популярность действий:\n"
        f"{top_lines}\n\n"
        "🏆 Топ приглашающих:\n"
        f"{inviter_lines}"
    )


@dp.message(Command("broadcast"))
async def cmd_broadcast(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("Эта команда только для создателя 🤫")
        return

    text = message.text.removeprefix("/broadcast").strip()
    if not text:
        await message.answer(
            "Использование: /broadcast <текст новости>\n"
            "Пример: /broadcast Добавлены новые нежности! Проверь меню 💕"
        )
        return

    sent = failed = 0
    for uid in all_subscribers():
        try:
            await bot.send_message(chat_id=uid, text=f"📰 {text}")
            sent += 1
        except Exception:
            failed += 1  # заблокировали бота
        await asyncio.sleep(0.2)  # бережём лимиты Telegram

    await message.answer(f"Рассылка завершена: отправлено {sent}, не доставлено {failed}.")


@dp.message(CommandStart())
async def cmd_start(message: Message):
    uid = message.from_user.id
    fname = message.from_user.first_name or "Пользователь"

    referrer_id = None
    if message.text and message.text.startswith("/start "):
        payload = message.text.split(" ", 1)[1].strip()
        if payload.startswith("invite_"):
            try:
                referrer_id = int(payload.split("_", 1)[1])
            except ValueError:
                referrer_id = None

    is_new = add_user(uid, fname, invited_by=referrer_id if referrer_id != uid else None)
    bump_counter("starts")

    hello = ""
    if is_new and referrer_id and referrer_id != uid:
        if referrer_id in user_ids():
            bump_referral(referrer_id)
            try:
                await bot.send_message(
                    chat_id=referrer_id,
                    text=f"🎉 {fname} присоединился(ась) по твоей ссылке 💕",
                )
            except Exception:
                pass  # пригласивший мог заблокировать бота
            names = {u: f for u, f in all_users()}
            hello = f"\nТебя пригласил(а) {names.get(referrer_id, 'друг')} 💋"

    await message.answer(
        f"Ну-ну, кто здесь хочет немного нежностей? 😏{hello}\n\nВыбирай кнопку — и вперёд.",
        reply_markup=main_menu(),
    )


@dp.message()
async def handle_message(message: Message):
    if message.from_user.id in PENDING_SUGGEST:
        PENDING_SUGGEST.discard(message.from_user.id)
        if ADMIN_ID:
            try:
                username = (
                    f"@{message.from_user.username}"
                    if message.from_user.username else message.from_user.first_name
                )
                await bot.send_message(
                    chat_id=ADMIN_ID,
                    text=f"💡 Предложение от {username} (ID: {message.from_user.id}):\n\n{message.text}",
                )
                bump_counter("suggest_sent")
                await message.answer("Спасибо, идея ушла создателю ✨", reply_markup=main_menu())
            except Exception:
                await message.answer(
                    "Не получилось переслать. Проверь ADMIN_ID.", reply_markup=main_menu()
                )
        else:
            await message.answer("Сохрани текст: создатель ещё не настроен.", reply_markup=main_menu())
        return

    await message.answer("Нажми /start, чтобы начать.", reply_markup=main_menu())


# ---------- ГЛОБАЛЬНЫЙ ОБРАБОТЧИК ОШИБОК ----------
@dp.errors()
async def global_error_handler(event: ErrorEvent):
    exception = event.exception
    logger.exception("Необработанная ошибка: %s", exception, exc_info=exception)

    # Алерт создателю в личку — чтобы не пропустить настоящий баг
    if ADMIN_ID:
        try:
            await bot.send_message(
                chat_id=ADMIN_ID,
                text=f"⚠️ Ошибка в боте:\n`{type(exception).__name__}: {exception}`",
                parse_mode="Markdown",
            )
        except Exception:
            pass

    # Вежливо извинимся перед пользователем
    message = event.update.message
    callback_query = event.update.callback_query

    if message:
        try:
            await message.answer(
                "Что-то пошло не так 😔 Уже разбираюсь. Попробуй ещё раз чуть позже."
            )
        except Exception:
            pass
    elif callback_query:
        try:
            await callback_query.answer(
                "Что-то пошло не так 😔 Попробуй ещё раз.", show_alert=True
            )
        except Exception:
            pass
# -------------------------------------------------


async def main():
    init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
