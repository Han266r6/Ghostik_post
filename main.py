#!/usr/bin/env python3
"""
🛡️ Ghost Proxy - Telegram MTProxy Channel Poster Bot (Auto-Wake Edition)
Framework: pyTelegramBotAPI (telebot) + Flask (Telegram Webhook Auto-Wake)
Host Target: Render.com (Free Tier Hours-Saver) / GitHub / VPS
Exclusively authorized for Admin ID: 6640701495

Aýratynlyklar (Features):
  - 💤 Render Wagtyny Tygşytlaýan Webhook Awto-Oýanma:
      • Hemişelik oýaryjy (Self-Pinger) başlangyçda ÖÇÜRIKI (ENABLE_KEEP_ALIVE=false)
      • Bot boş duranda Render 15 minutdan uka gidip, mugt sagatlaryňyzy tygşytlaýar
      • Telegramda ýazan badyňyza Telegram webhook soragy Render-i awtomatiki oýarýar
      • Lokal ýa-da HTTPS bolmadyk serwerde awtomatiki Polling režimine geçýär
  - 🔒 Hemişelik -100... Kanal ID Baglanyşygy:
      • Köne @username salgylaryna garaşly däl; /setchannel ýa-da Forward arkaly
        kanalyň üýtgemeýän -100... ID-sini barlap ýatda saklaýar
      • Geljekde kanalyň ady ýa-da @username-i üýtgese hem post ugratmak kesilmeýär
        we postdaky kanal salgysy awtomatiki täzelenýär
  - 🎨 Kämil Post Redaktory (Çudo Panel):
      • Galereýadan göni surat ýüklemek (custom_banner.jpg)
      • Tekst şrift stilleri (Monospace, Bold, Italic, Elite Unicode, Clean)
      • 9 sany bezeg çyzygy (Blind Proxy Altyn, Kiber Zolaklar, Neon, Almaz, Galkan)
      • Ýaşyl "Connect ↗" düwme stilleri we 3/2/1/auto sütün tertibi
      • Deslapky syn (Live Preview)
  - 💾 Sazlamalar 'post_config.json' faýlynda saklanýar
  - 🔒 Admin ID goragy (Diňe 6640701495)
  - ⚡ Ygtybarly MTProxy parser (t.me/proxy, tg://proxy we IP:PORT:SECRET)
"""

import os
import re
import hmac
import html
import json
import time
import hashlib
import logging
import threading
from urllib.parse import urlparse, parse_qs
from flask import Flask, jsonify, request
import requests

import telebot
from telebot import types

# ---------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------
logging.basicConfig(
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger("GhostProxy")

# ---------------------------------------------------------
# Environment Variables & Base Paths
# ---------------------------------------------------------
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8643237203:AAF5V_shvCNWoAyKBZkhnE8aOgQVTD8TVV0").strip()
ENV_CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6640701495").strip() or "6640701495")
PORT = int(os.environ.get("PORT", 5000))
RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL", "").strip()

# Render Free Tier wagtyny tygşytlamak üçin:
#   RUN_MODE=auto     -> RENDER_EXTERNAL_URL bar bolsa Webhook (awto-oýanma), ýok bolsa Polling
#   RUN_MODE=webhook  -> Hökman Webhook
#   RUN_MODE=polling  -> Hökman Polling
RUN_MODE = os.environ.get("RUN_MODE", "auto").strip().lower()
ENABLE_KEEP_ALIVE = os.environ.get("ENABLE_KEEP_ALIVE", "false").strip().lower() in ("1", "true", "yes", "on")

# Webhook gizlin açary (Render restartdan soňam üýtgemeýär)
_raw_secret = os.environ.get("WEBHOOK_SECRET", "").strip()
if not _raw_secret:
    _raw_secret = hmac.new(
        BOT_TOKEN.encode("utf-8"),
        b"ghost-proxy-render-webhook-v1",
        hashlib.sha256
    ).hexdigest()[:32]
WEBHOOK_SECRET = re.sub(r"[^A-Za-z0-9_-]", "", _raw_secret)[:64] or "ghost_proxy_hook"

ALLOWED_UPDATES = ["message", "callback_query", "my_chat_member", "channel_post", "edited_channel_post"]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "post_config.json")
CUSTOM_BANNER_PATH = os.path.join(BASE_DIR, "custom_banner.jpg")
WIDE_BANNER_PATH = os.path.join(BASE_DIR, "ghost_banner_wide.jpg")
CLASSIC_BANNER_PATH = os.path.join(BASE_DIR, "ghost_banner_classic.jpg")
LOGO_PATH = os.path.join(BASE_DIR, "ghost_profile_logo.jpg")
LOGO_NEW_YEAR_PATH = os.path.join(BASE_DIR, "ghost_new_year_shield.jpg")
LOGO_CLEAN_PATH = os.path.join(BASE_DIR, "ghost_logo_clean.jpg")
LOGO_BRANDED_PATH = os.path.join(BASE_DIR, "ghost_logo_branded.jpg")

DEFAULT_CHANNEL_LABEL = "Ghost Proxy"

start_time = time.time()
ping_counter = 0
webhook_ready = False
_cached_bot_id = None

def get_active_mode() -> str:
    if RUN_MODE == "polling":
        return "polling"
    if RUN_MODE == "webhook" and RENDER_EXTERNAL_URL:
        return "webhook"
    if RENDER_EXTERNAL_URL.startswith("https://"):
        return "webhook"
    return "polling"

ACTIVE_MODE = get_active_mode()

# ---------------------------------------------------------
# Default Post Configuration & Modern Styles
# ---------------------------------------------------------
DEFAULT_POST_CONFIG = {
    "post_text": "Используйте Telegram без VPN, нажмите кнопку (connect)",
    "target_channel_id": "",
    "channel_mention": DEFAULT_CHANNEL_LABEL,
    "slogan": "Самый быстрый канал прокси в Туркменистане",
    "font_style": "bold",          # bold, monospace, italic, elite, clean
    "ornament_style": "default",   # default, gold_crest, cyber, cyber_matrix, diamond, fleur, glow, tech_dots, laser_shield, none
    "button_style": "green_dot",   # green_dot, green_bolt, shield, classic
    "button_columns": "3",         # 3, 2, 1, auto
    "hashtags": "#ghostproxy #proxy #freeproxy\n#mtproxy #socks5 #vpn #turkmenistan",
    "use_custom_banner": False,
    "banner_type": "wide"
}

ORNAMENT_STYLES = {
    "default": "════════ ◖⚚◗ ════════",
    "gold_crest": "⚜️ ═══ ◖⚚◗ ═══ ⚜️",
    "cyber": "━━━━━━━━━━━━━━━━━━",
    "cyber_matrix": "░▒▓█ 🛡️ GHOST PROXY 🛡️ █▓▒░",
    "diamond": "─── ❖ ─── ❖ ───",
    "fleur": "⚜️ ────────────── ⚜️",
    "glow": "✧･ﾟ: *✧･ﾟ:* ⚡ *:･ﾟ✧*:･ﾟ✧",
    "tech_dots": "• • • ┈┈┈┈┈┈┈┈┈┈ • • •",
    "laser_shield": "╾── 🛡️ SHIELD SECURED 🛡️ ──╼",
    "none": ""
}

ORNAMENT_NAMES = {
    "default": "◖⚚◗ Altyn Gerb (Blind Proxy)",
    "gold_crest": "⚜️ Altyn Şalyk (Luxury Gold)",
    "cyber": "━ Kiber Zolak (Clean Cyber)",
    "cyber_matrix": "▓ Kiber Matrisa (Matrix Grid)",
    "diamond": "❖ Almaz / Diamond",
    "fleur": "⚜️ Patyşalyk / Royal Fleur",
    "glow": "✧ Neon Ýagtylyk (Neon Stars)",
    "tech_dots": "• Inçe Kiber Nokatlar (Tech Dots)",
    "laser_shield": "🛡️ Lazer Galkan (Laser Shield)",
    "none": "🚫 Arakesmesiz (Ýönekeý)"
}

FONT_NAMES = {
    "bold": "𝐁 Galyň (Modern Bold) [Maslahat]",
    "monospace": "📟 Monospace (Kiber Kod)",
    "italic": "𝘐 Ýapgyt (Italic Sleek)",
    "elite": "💎 Elite Unicode (Stilli)",
    "clean": "Aa Ýönekeý (Standard Clean)"
}

BUTTON_STYLE_NAMES = {
    "green_dot": "🟢 Connect ↗ (Ýaşyl Status Nyşanly)",
    "green_bolt": "⚡ Connect ↗ (Kiber Ýyldyrymly)",
    "shield": "🛡️ Connect ↗ (Galkanly)",
    "classic": "Connect ↗ (Klassiki Standart)"
}

COLUMN_NAMES = {
    "3": "3 Sütünli (3 Columns) - [Maslahat]",
    "2": "2 Sütünli (2 Columns) - Giňişleýin",
    "1": "1 Sütünli (1 Column) - Doly Setir",
    "auto": "Awtomatiki (Link sanyna görä)"
}

def to_unicode_bold(text: str) -> str:
    """Tekstdäki latyn harplaryny stilli unicode harplaryna öwürýär."""
    normal_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    bold_chars = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"
    trans = str.maketrans(normal_chars, bold_chars)
    return text.translate(trans)

def load_post_config() -> dict:
    """Sazlamalary JSON faýlyndan okap alýar."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                cfg = DEFAULT_POST_CONFIG.copy()
                cfg.update(saved)
                return cfg
        except Exception as e:
            logger.error(f"Sazlama faýly okalmady: {e}")
    return DEFAULT_POST_CONFIG.copy()

def save_post_config(cfg: dict):
    """Sazlamalary JSON faýlynda ýatda saklaýar."""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"Sazlama faýly ýazylyp bolmady: {e}")

post_config = load_post_config()
pending_posts = {}     # user_id -> list of proxy links
user_states = {}       # user_id -> 'waiting_for_photo' | 'waiting_for_text' | etc.

# ---------------------------------------------------------
# Telebot Instance & Admin Protection
# ---------------------------------------------------------
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML", threaded=False)

def get_bot_id():
    global _cached_bot_id
    if _cached_bot_id is None:
        _cached_bot_id = bot.get_me().id
    return _cached_bot_id

def check_admin(message_or_query) -> bool:
    user_id = message_or_query.from_user.id
    if user_id != ADMIN_ID:
        if isinstance(message_or_query, types.CallbackQuery):
            bot.answer_callback_query(message_or_query.id, "⛔ Giriş gadagan!", show_alert=True)
        else:
            bot.reply_to(message_or_query, "⛔ <b>Giriş gadagan edildi!</b> Bu bot diňe administratoryň özi üçin goralandyr.")
        return False
    return True

# ---------------------------------------------------------
# Channel Normalizer, Live Immutable -100 ID Binding & Rename Sync
# ---------------------------------------------------------
def is_numeric_chat_id(val: str) -> bool:
    if not val:
        return False
    s = val.strip()
    return s.startswith("-100") or (s.startswith("-") and s[1:].isdigit())

def is_invite_link(raw_input: str) -> bool:
    low = (raw_input or "").strip().lower()
    return "t.me/+" in low or "t.me/joinchat/" in low

def normalize_channel(raw_input: str) -> str:
    if not raw_input:
        return ""
    s = raw_input.strip()
    if "t.me/" in s:
        s = s.split("t.me/")[-1].split("/")[0].split("?")[0]
    s = s.strip()
    if not s or s.startswith("+") or s.lower() == "joinchat":
        return ""
    if is_numeric_chat_id(s):
        return s
    if s.isdigit():
        return f"-100{s}" if not s.startswith("100") else f"-{s}"
    s = s.lstrip("@").strip()
    return f"@{s}" if s else ""

def resolve_target_channel(cfg: dict = None) -> str:
    """
    Post ugradyljak hakyky Telegram chat_id/username salgysyny kesgitleýär:
    1. 'target_channel_id' (esasan hemişelik -100... ID)
    2. Render Environment Variable 'CHANNEL_ID' (restartdan soňam ýitmeýär)
    3. 'channel_mention' (diňe @username ýa-da -100... bolsa)
    Köne hardcode edilen salgy hiç wagt ulanylmaýar.
    """
    if cfg is None:
        cfg = load_post_config()
    saved_target = (cfg.get("target_channel_id") or "").strip()
    if saved_target:
        return normalize_channel(saved_target)
    if ENV_CHANNEL_ID:
        return normalize_channel(ENV_CHANNEL_ID)
    mention = (cfg.get("channel_mention") or "").strip()
    if mention.startswith("@") or is_numeric_chat_id(mention):
        return normalize_channel(mention)
    return ""

current_channel = resolve_target_channel(post_config)

def sync_channel_metadata(chat) -> bool:
    """
    DIŇE eýýäm baglanan kanalyň (-100... ID-si deň bolsa) ady ýa-da @username-i
    üýtgände postdaky salgysyny awtomatiki täzeleýär. Täze näbelli kanallary özünden baglamaýar!
    """
    global current_channel
    try:
        if not chat or getattr(chat, "type", None) != "channel":
            return False
        chat_id_str = str(chat.id)
        cfg = load_post_config()
        bound_target = resolve_target_channel(cfg)

        if not bound_target:
            return False

        username = (getattr(chat, "username", None) or "").strip()
        title = (getattr(chat, "title", None) or "").strip()
        matches_bound = (
            bound_target == chat_id_str
            or (username and bound_target.lower() == f"@{username.lower()}")
        )
        if not matches_bound:
            return False

        new_mention = f"@{username}" if username else (title or cfg.get("channel_mention") or DEFAULT_CHANNEL_LABEL)
        changed = False
        if cfg.get("target_channel_id") != chat_id_str:
            cfg["target_channel_id"] = chat_id_str
            current_channel = chat_id_str
            changed = True
        if cfg.get("channel_mention") != new_mention:
            cfg["channel_mention"] = new_mention
            changed = True

        if changed:
            save_post_config(cfg)
            logger.info(f"Kanal maglumaty awtomatiki täzelendi: {chat_id_str} -> {new_mention}")
        return changed
    except Exception as e:
        logger.warning(f"Kanal maglumatyny täzelemekde säwlik: {e}")
        return False

def verify_and_bind_channel(raw_input: str) -> tuple[bool, str, dict]:
    """
    Admin girizen @username, t.me/... ýa-da -100... ID-ni Telegram API arkaly barlaýar,
    botuň admin hukugyny tassyklaýar we üýtgemeýän -100... ID-ni ýatda saklaýar.
    """
    global current_channel
    if is_invite_link(raw_input):
        return (
            False,
            "⚠️ <b>Çakylyk linki (+...) bilen baglap bolmaýar!</b>\n\n"
            "Kanaly baglamak üçin kanalyňyzdan islendik bir habary göni şu bota <b>Forward (Переслать)</b> ediň ýa-da açyk <code>@username</code> / <code>-100...</code> ID ýazyň.",
            {}
        )

    normalized = normalize_channel(raw_input)
    if not normalized:
        return (
            False,
            "⚠️ <b>Nädogry kanal salgysy!</b>\n\n"
            "Mysal: <code>/setchannel @täze_username</code> ýa-da <code>/setchannel -1001234567890</code>\n"
            "Ýa-da kanalyňyzdan bir posty şu bota <b>Forward</b> ediň.",
            {}
        )

    try:
        chat = bot.get_chat(normalized)
    except Exception as e:
        return (
            False,
            f"❌ <b>Telegram bu kanaly tapmady:</b> <code>{html.escape(normalized)}</code>\n"
            f"<i>Säwlik: {html.escape(str(e))}</i>\n\n"
            "🛠️ <b>Çözüw:</b> Botuň kanalyňyzda Administrator bolandygyny barlaň we kanaldan islendik bir habary göni şu bota <b>Forward (Переслать)</b> ediň!",
            {}
        )

    if getattr(chat, "type", None) != "channel":
        return (
            False,
            f"⚠️ <code>{html.escape(normalized)}</code> kanal däl (görnüşi: <b>{html.escape(str(chat.type))}</b>). Haýyş, Telegram kanal saýlaň.",
            {}
        )

    admin_warning = ""
    try:
        member = bot.get_chat_member(chat.id, get_bot_id())
        status = getattr(member, "status", "")
        can_post = getattr(member, "can_post_messages", True)
        if status not in ("administrator", "creator"):
            return (
                False,
                f"⛔ <b>Bot bu kanalda Administrator däl!</b>\n\n"
                f"• Ady: <b>{html.escape(chat.title or 'Kanal')}</b>\n"
                f"• ID: <code>{chat.id}</code>\n\n"
                "Telegram → Kanal → Administrators → boty goşup <b>Post Messages</b> hukugyny açyň, soňra gaýtadan synanyşyň.",
                {}
            )
        if status == "administrator" and can_post is False:
            admin_warning = "\n\n⚠️ <b>Üns beriň:</b> Bot admin, ýöne <i>Post Messages</i> hukugy ýapyk ýaly görünýär!"
    except Exception as e:
        logger.warning(f"Admin hukugy barlanmady: {e}")

    chat_id_str = str(chat.id)
    username = (getattr(chat, "username", None) or "").strip()
    title = (getattr(chat, "title", None) or "").strip()
    display_mention = f"@{username}" if username else (title or DEFAULT_CHANNEL_LABEL)

    cfg = load_post_config()
    cfg["target_channel_id"] = chat_id_str
    cfg["channel_mention"] = display_mention
    save_post_config(cfg)
    current_channel = chat_id_str

    info = {"id": chat_id_str, "username": username, "title": title, "mention": display_mention}
    username_line = f"• Username: <code>@{html.escape(username)}</code>\n" if username else "• Görnüşi: <b>Ýapyk (Private) — ID arkaly baglandy</b>\n"
    msg = (
        f"✅ <b>Kanal hemişelik -100 ID bilen üstünlikli baglandy!</b>\n\n"
        f"• Ady: <b>{html.escape(title or 'Kanal')}</b>\n"
        f"{username_line}"
        f"• Hemişelik ID: <code>{chat_id_str}</code>\n\n"
        f"🔄 <i>Geljekde kanalyň ady ýa-da @username-i üýtgese hem postlar şu <code>{chat_id_str}</code> ID arkaly bökdençsiz gider!</i>\n"
        f"💾 <i>Render täzeden deploy edilende ýitmezligi üçin Render → Environment → <code>CHANNEL_ID</code> = <code>{chat_id_str}</code> goýuň.</i>"
        f"{admin_warning}"
    )
    return True, msg, info

# ---------------------------------------------------------
# Dynamic Post Caption Generator with Fonts & Ornaments
# ---------------------------------------------------------
def generate_channel_caption(channel: str = None) -> str:
    """
    Dinamiki post dizaýny:
    Adminiň saýlan şrift stili, esasy teksti, kanaly, şygary, bezeg çyzygy we heştegleri esasynda.
    """
    cfg = load_post_config()
    mention_val = (channel or cfg.get("channel_mention") or DEFAULT_CHANNEL_LABEL).strip()
    if is_numeric_chat_id(mention_val):
        fallback_mention = (cfg.get("channel_mention") or "").strip()
        mention_val = fallback_mention if (fallback_mention and not is_numeric_chat_id(fallback_mention)) else DEFAULT_CHANNEL_LABEL
    target_channel = html.escape(mention_val)

    ornament_key = cfg.get("ornament_style", "default")
    ornament = ORNAMENT_STYLES.get(ornament_key, ORNAMENT_STYLES["default"])

    raw_text = html.escape(cfg.get("post_text", DEFAULT_POST_CONFIG["post_text"]))
    font_style = cfg.get("font_style", "bold")
    slogan = html.escape(cfg.get("slogan", DEFAULT_POST_CONFIG["slogan"]))
    tags = html.escape(cfg.get("hashtags", DEFAULT_POST_CONFIG["hashtags"]))

    if font_style == "monospace":
        styled_text = f"<code>{raw_text}</code>"
        channel_display = f"💎 <code>{target_channel}</code>"
    elif font_style == "italic":
        styled_text = f"<i>{raw_text}</i>"
        channel_display = f"💎 <b>{target_channel}</b>"
    elif font_style == "elite":
        styled_text = f"<b>{to_unicode_bold(raw_text)}</b>"
        channel_display = f"💎 <b>[ {target_channel} ]</b>"
    elif font_style == "clean":
        styled_text = raw_text
        channel_display = f"💎 {target_channel}"
    else:  # bold
        styled_text = f"<b>{raw_text}</b>"
        channel_display = f"💎 <b>{target_channel}</b>"

    if ornament:
        caption = (
            f"{styled_text}\n"
            f"{ornament}\n"
            f"{channel_display}\n"
            f"{ornament}\n"
            f"🥇 <i>{slogan}</i>\n\n"
            f"{tags}"
        )
    else:
        caption = (
            f"{styled_text}\n\n"
            f"{channel_display}\n\n"
            f"🥇 <i>{slogan}</i>\n\n"
            f"{tags}"
        )
    return caption

def get_active_banner_path():
    """Iň gowy suraty saýlaýar (Custom surat -> 16:9 Banner -> Logo)."""
    cfg = load_post_config()
    if cfg.get("use_custom_banner") and os.path.exists(CUSTOM_BANNER_PATH):
        return CUSTOM_BANNER_PATH

    btype = cfg.get("banner_type", "wide")
    if btype == "classic_wide" and os.path.exists(CLASSIC_BANNER_PATH):
        return CLASSIC_BANNER_PATH
    if btype == "new_year" and os.path.exists(LOGO_NEW_YEAR_PATH):
        return LOGO_NEW_YEAR_PATH
    if btype == "clean" and os.path.exists(LOGO_CLEAN_PATH):
        return LOGO_CLEAN_PATH
    if (btype == "square" or btype == "branded") and os.path.exists(LOGO_BRANDED_PATH):
        return LOGO_BRANDED_PATH
    if btype == "wide" and os.path.exists(WIDE_BANNER_PATH):
        return WIDE_BANNER_PATH

    for p in [WIDE_BANNER_PATH, LOGO_NEW_YEAR_PATH, LOGO_BRANDED_PATH, LOGO_CLEAN_PATH, LOGO_PATH]:
        if os.path.exists(p):
            return p
    return None

# ---------------------------------------------------------
# Flask Web Server & Telegram Webhook Auto-Wake Endpoint
# ---------------------------------------------------------
app = Flask(__name__)

def _process_update_safe(update):
    try:
        bot.process_new_updates([update])
    except Exception as e:
        logger.error(f"Update işlemekde säwlik: {e}")

@app.route("/webhook/<secret>", methods=["POST"])
def telegram_webhook(secret: str):
    """Telegram-dan gelen soraglar arkaly Render-i awtomatiki oýarýar (boş duranda sagat sarp etmeýär)."""
    if not hmac.compare_digest(secret, WEBHOOK_SECRET):
        return jsonify({"ok": False, "error": "forbidden"}), 403
    header_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not header_secret or not hmac.compare_digest(header_secret, WEBHOOK_SECRET):
        return jsonify({"ok": False, "error": "unauthorized"}), 403

    try:
        raw_body = request.get_data(as_text=True)
        if not raw_body:
            return jsonify({"ok": True}), 200
        update = types.Update.de_json(raw_body)
        if update is not None:
            threading.Thread(target=_process_update_safe, args=(update,), daemon=True).start()
    except Exception as e:
        logger.error(f"Webhook parse säwligi: {e}")
    return jsonify({"ok": True}), 200

@app.route("/")
def index():
    uptime_seconds = int(time.time() - start_time)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    cfg = load_post_config()
    has_custom = cfg.get("use_custom_banner") and os.path.exists(CUSTOM_BANNER_PATH)
    active_target = resolve_target_channel(cfg) or "Baglanmadyk"
    mode_label = "Webhook Awto-Oýanma (Wagty Tygşytlaýar)" if ACTIVE_MODE == "webhook" else "Polling"
    keep_alive_label = "Açyk (24/7)" if ENABLE_KEEP_ALIVE else "Öçüriki (Render uklaýar)"

    return f"""
    <html><body style="background:#080c14;color:#10b981;font-family:sans-serif;text-align:center;padding:50px;">
        <div style="background:#0f172a;border:1px solid #10b981;border-radius:16px;padding:30px;display:inline-block;max-width:560px;box-shadow:0 0 30px rgba(16,185,129,0.2);">
            <h1 style="color:#34d399;">🛡️ Ghost Proxy Bot</h1>
            <p style="color:#10b981;font-weight:bold;">Režim: {mode_label}</p>
            <p style="color:#94a3b8;">Keep-Alive: <b>{keep_alive_label}</b></p>
            <p style="color:#94a3b8;">Admin ID: <b>{ADMIN_ID}</b></p>
            <p style="color:#94a3b8;">Kanal ID (Target): <b>{html.escape(active_target)}</b></p>
            <p style="color:#94a3b8;">Postdaky Salgy: <b>{html.escape(cfg.get('channel_mention', DEFAULT_CHANNEL_LABEL))}</b></p>
            <p style="color:#94a3b8;">Şrift: <b>{cfg.get('font_style', 'bold').upper()}</b> | Düwme: <b>{cfg.get('button_columns')} sütünli ({cfg.get('button_style')})</b></p>
            <p style="color:#94a3b8;">Post Suraty: <b>{'Galereýa Suraty' if has_custom else '16:9 Kiber Banner'}</b></p>
            <p style="color:#94a3b8;">Şu wagtky uptime: <b>{hours}h {minutes}m {seconds}s</b></p>
        </div>
    </body></html>
    """, 200

@app.route("/healthz")
def healthz():
    return jsonify({
        "status": "healthy",
        "service": "Ghost Proxy MTProxy Bot",
        "mode": ACTIVE_MODE,
        "keep_alive": ENABLE_KEEP_ALIVE,
        "webhook_ready": webhook_ready,
        "admin_id": ADMIN_ID,
        "uptime": int(time.time() - start_time),
        "channel_id": resolve_target_channel() or None,
        "self_pings": ping_counter
    }), 200

def optional_keep_alive_pinger():
    """Diňe ENABLE_KEEP_ALIVE=true edilse işleýär. Başlangyçda ÖÇÜRIKI (Render wagtyny tygşytlaýar)."""
    global ping_counter
    time.sleep(15)
    while True:
        try:
            urls = []
            if RENDER_EXTERNAL_URL:
                urls.append(f"{RENDER_EXTERNAL_URL.rstrip('/')}/healthz")
            urls.append(f"http://127.0.0.1:{PORT}/healthz")

            for u in urls:
                try:
                    res = requests.get(u, timeout=10)
                    if res.status_code == 200:
                        ping_counter += 1
                        break
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"Oýaryjy säwligi: {e}")
        time.sleep(240)

def register_webhook_and_commands():
    """Flask porta baglanandan soň webhook we bot buýruklaryny belleýär."""
    global webhook_ready
    time.sleep(1.5)
    try:
        bot.set_my_commands([
            types.BotCommand("start", "Baş menýuny we düwmeleri açmak"),
            types.BotCommand("post", "Kanala MTProxy postuny ugratmak"),
            types.BotCommand("editor", "Post redaktory (şrift, düwme, nagş, surat)"),
            types.BotCommand("setchannel", "Post iberiljek kanaly baglamak (-100 ýa-da @user)"),
            types.BotCommand("status", "Iş režimi, kanal ID we serwer ýagdaýy"),
            types.BotCommand("ping", "Botuň jogap tizligini barlamak"),
        ])
    except Exception as e:
        logger.warning(f"Buýruklar bellenip bilmedi: {e}")

    if ACTIVE_MODE == "webhook":
        webhook_url = f"{RENDER_EXTERNAL_URL.rstrip('/')}/webhook/{WEBHOOK_SECRET}"
        for attempt in range(1, 4):
            try:
                bot.set_webhook(
                    url=webhook_url,
                    secret_token=WEBHOOK_SECRET,
                    allowed_updates=ALLOWED_UPDATES,
                    drop_pending_updates=False,
                    max_connections=5
                )
                webhook_ready = True
                logger.info(f"Telegram Webhook awto-oýanma üstünlikli goýuldy: {RENDER_EXTERNAL_URL.rstrip('/')}/webhook/***")
                return
            except Exception as e:
                logger.error(f"Webhook goýmakda säwlik ({attempt}/3): {e}")
                time.sleep(3)

# ---------------------------------------------------------
# Universal MTProxy Parser
# ---------------------------------------------------------
def parse_mtproxy_links(text: str) -> list[str]:
    valid_links = []
    # 1. Telegram Proxy URLs (https://t.me/proxy?... or tg://proxy?...)
    url_pattern = re.compile(r'(?:https?://t\.me/proxy\?|tg://proxy\?)\S+', re.IGNORECASE)
    for raw in url_pattern.findall(text):
        clean_url = re.sub(r'[\s"\'<>()\[\],;].*$', '', raw)
        clean_url = clean_url.replace("tg://proxy?", "https://t.me/proxy?")
        parsed = urlparse(clean_url)
        params = parse_qs(parsed.query)
        s = params.get("server", [""])[0]
        p = params.get("port", [""])[0]
        sec = params.get("secret", [""])[0]
        if s and p and sec:
            norm = f"https://t.me/proxy?server={s}&port={p}&secret={sec}"
            if norm not in valid_links:
                valid_links.append(norm)

    # 2. Raw IP:PORT:SECRET format
    raw_pattern = re.compile(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d{2,5}):([a-fA-F0-9]{32,64}|ee[a-fA-F0-9]+|dd[a-fA-F0-9]+)', re.IGNORECASE)
    for s, p, sec in raw_pattern.findall(text):
        norm = f"https://t.me/proxy?server={s}&port={p}&secret={sec}"
        if norm not in valid_links:
            valid_links.append(norm)

    return valid_links

# ---------------------------------------------------------
# Modern Dynamic Connect Düwmeler Tertibi
# ---------------------------------------------------------
def build_channel_keyboard(links: list[str]) -> types.InlineKeyboardMarkup:
    cfg = load_post_config()
    b_style = cfg.get("button_style", "green_dot")
    col_setting = cfg.get("button_columns", "3")

    def get_btn_label(index: int) -> str:
        if b_style == "green_bolt":
            return "⚡ Connect ↗"
        elif b_style == "shield":
            return "🛡️ Connect ↗"
        elif b_style == "classic":
            return "Connect ↗"
        else:
            return "🟢 Connect ↗"

    count = len(links)
    if col_setting == "1":
        row_size = 1
    elif col_setting == "2":
        row_size = 2
    elif col_setting == "3":
        row_size = 3
    else:
        row_size = 3 if count >= 3 else (2 if count == 2 else 1)

    markup = types.InlineKeyboardMarkup()
    buttons = [types.InlineKeyboardButton(text=get_btn_label(i + 1), url=l) for i, l in enumerate(links)]
    for i in range(0, count, row_size):
        markup.row(*buttons[i:i + row_size])
    return markup

def get_main_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(types.KeyboardButton("📢 Kanala Post Ibermek"), types.KeyboardButton("🎨 Post Redaktory"))
    markup.add(types.KeyboardButton("⚡ Tizlik (Ping)"), types.KeyboardButton("⚙️ Kanaly Sazlamak"))
    markup.add(types.KeyboardButton("📊 Status"), types.KeyboardButton("ℹ️ Gollanma"))
    return markup

# ---------------------------------------------------------
# Editor Markup Generator
# ---------------------------------------------------------
def build_editor_markup():
    cfg = load_post_config()
    has_custom = cfg.get("use_custom_banner") and os.path.exists(CUSTOM_BANNER_PATH)
    markup = types.InlineKeyboardMarkup()

    markup.row(types.InlineKeyboardButton("🖼 Galereýadan Täze Surat Ýüklemek", callback_data="ed_upload_photo"))
    markup.row(
        types.InlineKeyboardButton("🔤 Şrift Stili", callback_data="ed_choose_font"),
        types.InlineKeyboardButton("🟢 Connect Düwmesi", callback_data="ed_choose_buttons")
    )
    markup.row(
        types.InlineKeyboardButton("✏️ Esasy Tekst", callback_data="ed_edit_text"),
        types.InlineKeyboardButton("💎 Kanal Baglamak", callback_data="ed_edit_channel")
    )
    markup.row(
        types.InlineKeyboardButton("🥇 Aşaky Şygar", callback_data="ed_edit_slogan"),
        types.InlineKeyboardButton("🏷 Heştegler", callback_data="ed_edit_hashtags")
    )
    markup.row(types.InlineKeyboardButton("💠 Bezeg Çyzygy (Ornaments)", callback_data="ed_choose_ornament"))
    markup.row(
        types.InlineKeyboardButton("👁 Posty Syn Etmek (Preview)", callback_data="ed_preview_post"),
        types.InlineKeyboardButton("🔄 Standarta Gaýtar", callback_data="ed_reset_defaults")
    )
    if has_custom:
        markup.row(types.InlineKeyboardButton("🗑 Ýüklenen Suraty Aýyr (Standarta Gaýt)", callback_data="ed_remove_custom_photo"))

    return markup

def send_editor_panel(chat_id, message_id=None):
    cfg = load_post_config()
    ornament_key = cfg.get("ornament_style", "default")
    ornament_preview = ORNAMENT_STYLES.get(ornament_key, "════════ ◖⚚◗ ════════")
    if not ornament_preview:
        ornament_preview = "(Arakesmesiz / Ýönekeý)"

    has_custom = cfg.get("use_custom_banner") and os.path.exists(CUSTOM_BANNER_PATH)
    photo_status = "🟢 Galereýaňyzdan Ýüklenen Surat" if has_custom else "🔵 16:9 Kiber Banner"
    font_name = FONT_NAMES.get(cfg.get("font_style", "bold"), "Galyň (Modern Bold)")
    btn_name = BUTTON_STYLE_NAMES.get(cfg.get("button_style", "green_dot"), "🟢 Connect ↗")
    col_name = COLUMN_NAMES.get(cfg.get("button_columns", "3"), "3 Sütünli")
    active_target = resolve_target_channel(cfg) or "Baglanmadyk"

    text = (
        "🎨 <b>Ghost Proxy Post Redaktory (Modern Çudo Panel)</b>\n\n"
        "Şu wagtky bellenen post sazlamalary:\n"
        f"• <b>Surat:</b> {photo_status}\n"
        f"• <b>Şrift Stili:</b> <code>{html.escape(font_name)}</code>\n"
        f"• <b>Connect Düwmesi:</b> <code>{html.escape(btn_name)}</code> ({html.escape(col_name)})\n"
        f"• <b>Esasy Tekst:</b> <i>{html.escape(cfg.get('post_text', ''))}</i>\n"
        f"• <b>Kanal ID (Target):</b> <code>{html.escape(active_target)}</code>\n"
        f"• <b>Postdaky Salgy:</b> <code>{html.escape(cfg.get('channel_mention', DEFAULT_CHANNEL_LABEL))}</code>\n"
        f"• <b>Aşaky Şygar:</b> <i>{html.escape(cfg.get('slogan', ''))}</i>\n"
        f"• <b>Bezeg Çyzygy:</b> <code>{html.escape(ornament_preview)}</code>\n"
        f"• <b>Heştegler:</b> <code>{len(cfg.get('hashtags', '').split())} sany heşteg</code>\n\n"
        "👇 <i>Üýtgetmek isleýän zadyňyzyň düwmesine basyň:</i>"
    )

    markup = build_editor_markup()
    if message_id:
        try:
            bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text, reply_markup=markup, parse_mode="HTML")
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")

# ---------------------------------------------------------
# Command Handlers
# ---------------------------------------------------------
@bot.message_handler(commands=["start", "menu"])
def cmd_start(message: types.Message):
    if not check_admin(message):
        return
    cfg = load_post_config()
    active_target = resolve_target_channel(cfg) or "Baglanmadyk — ⚙️ Kanaly Sazlamak"
    mode_text = "💤 Webhook Awto-Oýanma (Wagty tygşytlaýar)" if ACTIVE_MODE == "webhook" else "🔄 Polling"
    welcome_text = (
        "🛡️ <b>Ghost Proxy Dolandyryş Paneli</b>\n\n"
        f"• <b>Režim:</b> {mode_text}\n"
        f"• <b>Ugradyljak Kanal ID:</b> <code>{html.escape(active_target)}</code>\n"
        f"• <b>Postdaky Salgy:</b> <code>{html.escape(cfg.get('channel_mention', DEFAULT_CHANNEL_LABEL))}</code>\n"
        f"• <b>Admin ID:</b> <code>{ADMIN_ID}</code>\n\n"
        "💡 <i>Kanaly baglamak üçin «⚙️ Kanaly Sazlamak» basyp täze @username ýazyň ýa-da kanalyňyzdan bir posty göni şu bota Forward ediň. Bot -100 ID-sini ýatda saklap, ady üýtgese hem işlär!</i>"
    )
    bot.reply_to(message, welcome_text, reply_markup=get_main_menu_keyboard())

@bot.message_handler(func=lambda msg: msg.text in ["🎨 Post Redaktory", "/editor"])
def handle_editor_command(message: types.Message):
    if not check_admin(message):
        return
    send_editor_panel(message.chat.id)

@bot.message_handler(func=lambda msg: msg.text == "⚡ Tizlik (Ping)" or msg.text == "/ping")
def handle_ping(message: types.Message):
    if not check_admin(message):
        return
    t0 = time.time()
    msg = bot.reply_to(message, "⚡ <i>Barlanýar...</i>")
    dt = round((time.time() - t0) * 1000, 1)
    mode_text = "Webhook Awto-Oýanma" if ACTIVE_MODE == "webhook" else "Polling"
    bot.edit_message_text(
        chat_id=message.chat.id,
        message_id=msg.message_id,
        text=f"⚡ <b>Bot Oýa we Tiz Jogap Berýär!</b>\n\n• Jogap tizligi: <b>{dt} ms</b>\n• Režim: <b>{mode_text}</b>",
        parse_mode="HTML"
    )

@bot.message_handler(func=lambda msg: msg.text in ["📊 Status", "📊 24/7 Status", "/status"])
def handle_status(message: types.Message):
    if not check_admin(message):
        return
    uptime = int(time.time() - start_time)
    h, rem = divmod(uptime, 3600)
    m, s = divmod(rem, 60)
    cfg = load_post_config()
    active_target = resolve_target_channel(cfg) or "Baglanmadyk"
    mode_text = "Webhook Awto-Oýanma (Render wagtyny tygşytlaýar)" if ACTIVE_MODE == "webhook" else "Polling"
    keep_alive_text = "Açyk (24/7)" if ENABLE_KEEP_ALIVE else "Öçüriki (15 min boş bolsa uklaýar)"
    bot.reply_to(
        message,
        f"📊 <b>Ghost Proxy Status</b>\n\n"
        f"• <b>Režim:</b> {mode_text}\n"
        f"• <b>Keep-Alive:</b> {keep_alive_text}\n"
        f"• <b>Admin:</b> <code>{ADMIN_ID}</code>\n"
        f"• <b>Soňky oýanmadan iş wagty:</b> {h}s {m}m {s}sek\n"
        f"• <b>Kanal ID (Target):</b> <code>{html.escape(active_target)}</code>\n"
        f"• <b>Postdaky Salgy:</b> <code>{html.escape(cfg.get('channel_mention', DEFAULT_CHANNEL_LABEL))}</code>\n"
        f"• <b>Şrift:</b> {cfg.get('font_style', 'bold').upper()} | <b>Düwme:</b> {cfg.get('button_columns')} sütün ({cfg.get('button_style')})",
        reply_markup=get_main_menu_keyboard()
    )

@bot.message_handler(func=lambda msg: msg.text == "⚙️ Kanaly Sazlamak")
def handle_channel_menu(message: types.Message):
    if not check_admin(message):
        return
    cfg = load_post_config()
    active_target = resolve_target_channel(cfg) or "Baglanmadyk"
    bot.reply_to(
        message,
        f"📢 <b>Kanal Sazlamalary</b>\n\n"
        f"• <b>Hemişelik ID (Target):</b> <code>{html.escape(active_target)}</code>\n"
        f"• <b>Postdaky Salgy:</b> <code>{html.escape(cfg.get('channel_mention', DEFAULT_CHANNEL_LABEL))}</code>\n\n"
        "Kanaly baglamagyň 2 ýoly (bot <code>-100...</code> ID-ni barlap saklaýar):\n"
        "1. Kanalyňyzdan islendik bir habary göni şu bota <b>Forward (Переслать)</b> ediň.\n"
        "2. Ýa-da buýruk ýazyň: <code>/setchannel @täze_username</code> ýa-da <code>/setchannel -1001234567890</code>\n\n"
        "💡 <i>Kanalyň ady ýa-da @username-i soň üýtgese hem bot şu <code>-100...</code> ID boýunça işlär we salgysyny awtomatiki täzelär.</i>",
        reply_markup=get_main_menu_keyboard()
    )

@bot.message_handler(commands=["setchannel"])
def cmd_set_channel(message: types.Message):
    if not check_admin(message):
        return
    parts = message.text.strip().split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(
            message,
            "⚠️ Mysal: <code>/setchannel @täze_username</code> ýa-da <code>/setchannel -1001234567890</code>\n"
            "Ýa-da kanalyňyzdan bir habary göni şu bota <b>Forward</b> ediň."
        )
        return
    ok, reply_text, _ = verify_and_bind_channel(parts[1].strip())
    reply_markup = get_main_menu_keyboard()
    if ok and pending_posts.get(message.from_user.id):
        inline = types.InlineKeyboardMarkup()
        inline.row(types.InlineKeyboardButton("🚀 Taýýar Posty Şu Kanala Ugrat", callback_data="do_post_channel"))
        reply_markup = inline
    bot.reply_to(message, reply_text, reply_markup=reply_markup)

def extract_forwarded_chat(message: types.Message):
    """Telegram Bot API 6.x we 7.x+ forward edilen kanaly tapýar."""
    if getattr(message, "forward_from_chat", None):
        return message.forward_from_chat
    origin = getattr(message, "forward_origin", None)
    if origin and getattr(origin, "chat", None):
        return origin.chat
    return None

@bot.message_handler(func=lambda msg: extract_forwarded_chat(msg) is not None)
def handle_forwarded_post(message: types.Message):
    """Admin kanaldan habar Forward edende, şol kanalyň hemişelik -100... ID-sini baglaýar."""
    global current_channel
    if not check_admin(message):
        return
    chat = extract_forwarded_chat(message)
    if getattr(chat, "type", None) != "channel":
        bot.reply_to(message, "⚠️ Bu habar Telegram kanaldan däl. Kanalyňyzdan bir posty Forward ediň.")
        return

    user_states.pop(message.from_user.id, None)
    chat_id_str = str(chat.id)
    username = (getattr(chat, "username", None) or "").strip()
    title = (getattr(chat, "title", None) or "").strip()
    display_mention = f"@{username}" if username else (title or DEFAULT_CHANNEL_LABEL)

    admin_warning = ""
    try:
        member = bot.get_chat_member(chat.id, get_bot_id())
        status = getattr(member, "status", "")
        can_post = getattr(member, "can_post_messages", True)
        if status not in ("administrator", "creator"):
            admin_warning = "\n\n⛔ <b>Üns beriň:</b> Bot häzir bu kanalda Administrator däl! Post ugratmazdan ozal admin ediň."
        elif status == "administrator" and can_post is False:
            admin_warning = "\n\n⚠️ <b>Üns beriň:</b> Botuň <i>Post Messages</i> hukugy açyk däl!"
    except Exception as e:
        admin_warning = f"\n\n⚠️ <b>Admin barlagy:</b> Botuň bu kanalda Administrator bolandygyny barlaň ({html.escape(str(e))})."

    current_channel = chat_id_str
    cfg = load_post_config()
    cfg["target_channel_id"] = chat_id_str
    cfg["channel_mention"] = display_mention
    save_post_config(cfg)

    reply_markup = get_main_menu_keyboard()
    if pending_posts.get(message.from_user.id):
        inline = types.InlineKeyboardMarkup()
        inline.row(types.InlineKeyboardButton("🚀 Taýýar Posty Şu Kanala Ugrat", callback_data="do_post_channel"))
        reply_markup = inline

    username_line = f"• Username: <code>@{html.escape(username)}</code>\n" if username else "• Görnüşi: <b>Ýapyk (Private) ýa-da ID arkaly</b>\n"
    bot.reply_to(
        message,
        f"🎉 <b>Kanal hemişelik -100 ID bilen baglandy!</b>\n\n"
        f"• Ady: <b>{html.escape(title or 'Kanal')}</b>\n"
        f"{username_line}"
        f"• Hemişelik ID: <code>{chat_id_str}</code>\n\n"
        f"🔄 <i>Geljekde kanalyň ady ýa-da @username-i üýtgese hem bot şu ID bilen awtomatiki işlär!</i>\n"
        f"💾 <i>Render restartdan soň ýitmezligi üçin Render → Environment → <code>CHANNEL_ID</code> = <code>{chat_id_str}</code> goýuň.</i>"
        f"{admin_warning}",
        reply_markup=reply_markup
    )

# --- Strictly sync name/username ONLY for the already-bound -100 channel ---
@bot.channel_post_handler(func=lambda msg: True)
@bot.edited_channel_post_handler(func=lambda msg: True)
def handle_bound_channel_metadata(message: types.Message):
    sync_channel_metadata(message.chat)

@bot.my_chat_member_handler()
def handle_bound_channel_member_update(event: types.ChatMemberUpdated):
    sync_channel_metadata(event.chat)

@bot.message_handler(func=lambda msg: msg.text == "ℹ️ Gollanma")
def handle_help(message: types.Message):
    if not check_admin(message):
        return
    bot.reply_to(
        message,
        "ℹ️ <b>Ghost Proxy Bot Gollanmasy</b>\n\n"
        "1. <b>Kanaly baglamak:</b> Boty kanalyňyzda admin ediň, soňra «⚙️ Kanaly Sazlamak» arkaly @username ýazyň ýa-da kanaldan bir habary şu bota Forward ediň. Bot üýtgemeýän <code>-100...</code> ID-ni saklar.\n"
        "2. <b>Surat ýüklemek:</b> Galereýaňyzdan suraty bota ugratsaňyz, ol post suraty bolar.\n"
        "3. <b>Post Redaktory:</b> Şriftleri, 9 bezeg çyzygyny we ýaşyl Connect düwmelerini sazlaň.\n"
        "4. <b>Kanala Post Ibermek:</b> MTProxy linklerini şu ýere ugradyň, bot «🚀 Kanala Göni Ugrat» düwmesini berer.\n"
        "5. <b>Render Wagtyny Tygşytlamak:</b> Webhook režiminde bot boş duranda Render uklaýar; siz ýazan badyňyza Telegram ony awtomatiki oýarýar (~20–50 sekunt).",
        reply_markup=get_main_menu_keyboard()
    )

@bot.message_handler(func=lambda msg: msg.text == "📢 Kanala Post Ibermek" or msg.text == "/post")
def handle_post_prompt(message: types.Message):
    if not check_admin(message):
        return
    bot.reply_to(message, "📥 <b>MTProxy linkleriňizi şu ýere ugradyň:</b>\n(Islendik format: https://t.me/proxy, tg://, ýa-da IP:PORT:SECRET)", reply_markup=get_main_menu_keyboard())

# ---------------------------------------------------------
# DIRECT PHOTO UPLOAD HANDLER (From phone gallery / files)
# ---------------------------------------------------------
@bot.message_handler(content_types=["photo"])
def handle_photo_upload(message: types.Message):
    if not check_admin(message):
        return

    try:
        photo_info = message.photo[-1]
        file_info = bot.get_file(photo_info.file_id)
        downloaded_bytes = bot.download_file(file_info.file_path)

        with open(CUSTOM_BANNER_PATH, "wb") as f:
            f.write(downloaded_bytes)

        cfg = load_post_config()
        cfg["use_custom_banner"] = True
        save_post_config(cfg)

        user_states.pop(message.from_user.id, None)

        preview_markup = types.InlineKeyboardMarkup()
        preview_markup.row(
            types.InlineKeyboardButton("👁 Posty Syn Etmek (Preview)", callback_data="ed_preview_post"),
            types.InlineKeyboardButton("🎨 Post Redaktoryna Gaýt", callback_data="ed_open_panel")
        )

        bot.reply_to(
            message,
            "🎉 <b>Täze surat galereýadan üstünlikli ýüklenildi!</b>\n\n"
            "Indi kanala ugradyljak ähli MTProxy postlaryňyzda şu surat peýdalanylar.",
            reply_markup=preview_markup
        )
    except Exception as e:
        logger.error(f"Surat ýüklemekde säwlik: {e}")
        bot.reply_to(message, f"❌ <b>Suraty ýükläp bolmady:</b> <code>{html.escape(str(e))}</code>")

# ---------------------------------------------------------
# Universal Text Listener & State Machine
# ---------------------------------------------------------
@bot.message_handler(func=lambda msg: True, content_types=["text"])
def handle_any_text(message: types.Message):
    if not check_admin(message):
        return

    user_id = message.from_user.id
    current_state = user_states.get(user_id)
    text = message.text.strip()

    if current_state:
        cfg = load_post_config()

        if current_state == "waiting_for_text":
            cfg["post_text"] = text
            save_post_config(cfg)
            user_states.pop(user_id, None)
            bot.reply_to(message, f"✅ <b>Esasy tekst üstünlikli üýtgedildi!</b>\n\nTäze tekst: <i>{html.escape(text)}</i>")
            send_editor_panel(message.chat.id)
            return

        elif current_state == "waiting_for_channel":
            ok, reply_text, _ = verify_and_bind_channel(text)
            if ok:
                user_states.pop(user_id, None)
                bot.reply_to(message, reply_text)
                send_editor_panel(message.chat.id)
            else:
                cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
                bot.reply_to(message, reply_text, reply_markup=cancel_markup)
            return

        elif current_state == "waiting_for_slogan":
            cfg["slogan"] = text
            save_post_config(cfg)
            user_states.pop(user_id, None)
            bot.reply_to(message, f"✅ <b>Aşaky şygar üstünlikli üýtgedildi!</b>\n\nTäze şygar: <i>{html.escape(text)}</i>")
            send_editor_panel(message.chat.id)
            return

        elif current_state == "waiting_for_hashtags":
            cfg["hashtags"] = text
            save_post_config(cfg)
            user_states.pop(user_id, None)
            bot.reply_to(message, "✅ <b>Heştegler üstünlikli üýtgedildi!</b>")
            send_editor_panel(message.chat.id)
            return

        elif current_state == "waiting_for_photo":
            bot.reply_to(
                message,
                "⚠️ <b>Siz tekst däl-de, SURAT ibermeli!</b>\n"
                "Galereýaňyzdan suraty saýlap iberiň ýa-da ýatyrmak üçin aşakdaky düwmä basyň.",
                reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
            )
            return

    links = parse_mtproxy_links(text)
    if not links:
        bot.reply_to(
            message,
            "⚠️ <b>Hiç hili MTProxy tapylmady!</b>\n"
            "Linkiňizde <code>server</code>, <code>port</code> we <code>secret</code> barlygyny barlaň ýa-da aşakdaky menýudan peýdalanyň.",
            reply_markup=get_main_menu_keyboard()
        )
        return

    pending_posts[user_id] = links
    cfg = load_post_config()
    target_channel = resolve_target_channel(cfg) or "Baglanmadyk — ⚙️ Kanaly Sazlamak"
    btn_style_name = BUTTON_STYLE_NAMES.get(cfg.get("button_style", "green_dot"), "🟢 Connect ↗")
    col_name = COLUMN_NAMES.get(cfg.get("button_columns", "3"), "3 Sütünli")

    confirm_markup = types.InlineKeyboardMarkup()
    confirm_markup.row(
        types.InlineKeyboardButton("🚀 Kanala Göni Ugrat", callback_data="do_post_channel"),
        types.InlineKeyboardButton("❌ Ýatyr", callback_data="do_cancel_post")
    )
    confirm_markup.row(
        types.InlineKeyboardButton("🎨 Post Dizaýnyny Redaktirle", callback_data="ed_open_panel")
    )

    bot.reply_to(
        message,
        f"✅ <b>{len(links)} sany MTProxy üstünlikli tapyldy!</b>\n\n"
        f"📢 <b>Ugradyljak Kanal ID:</b> <code>{html.escape(target_channel)}</code>\n"
        f"🔘 Düwmeler: <b>{btn_style_name} ({len(links)} sany, {col_name})</b>\n\n"
        "Posty kanala paýlaşmak üçin aşakdaky düwmä basyň:",
        reply_markup=confirm_markup
    )

# ---------------------------------------------------------
# Callback Query Handlers (Editor & Posting)
# ---------------------------------------------------------
@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call: types.CallbackQuery):
    if not check_admin(call):
        return

    user_id = call.from_user.id
    data = call.data

    if data == "do_cancel_post":
        pending_posts.pop(user_id, None)
        bot.edit_message_text("❌ <b>Post ugratmak ýatyryldy.</b>", chat_id=call.message.chat.id, message_id=call.message.message_id)
        bot.answer_callback_query(call.id, "Ýatyryldy")
        return

    if data == "ed_open_panel":
        send_editor_panel(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id)
        return

    if data == "ed_cancel":
        user_states.pop(user_id, None)
        send_editor_panel(call.message.chat.id, call.message.message_id)
        bot.answer_callback_query(call.id, "Ýatyryldy")
        return

    if data == "ed_upload_photo":
        user_states[user_id] = "waiting_for_photo"
        cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
        bot.edit_message_text(
            "📸 <b>Galereýaňyzdan täze suraty saýlap şu söhbete ugradyň!</b>\n\n"
            "Bot ony derrew kabul edip, indiki postlaryňyz üçin esasy banner edip beller.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=cancel_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data == "ed_remove_custom_photo":
        cfg = load_post_config()
        cfg["use_custom_banner"] = False
        save_post_config(cfg)
        bot.answer_callback_query(call.id, "Standart bannere geçildi!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data == "ed_choose_font":
        font_markup = types.InlineKeyboardMarkup()
        for key, name in FONT_NAMES.items():
            font_markup.row(types.InlineKeyboardButton(name, callback_data=f"set_font_{key}"))
        font_markup.row(types.InlineKeyboardButton("⬅️ Yza (Redaktora)", callback_data="ed_open_panel"))

        bot.edit_message_text(
            "🔤 <b>Postuň şrift stilini saýlaň:</b>\n\n"
            "• <b>Galyň:</b> Standart bold harplar (ýokary okalşyk)\n"
            "• <b>Monospace:</b> Kiber tehnologik kod srifti\n"
            "• <b>Ýapgyt:</b> Inçe döwrebap stil\n"
            "• <b>Elite:</b> Gözelleşdirilen unicode harplar",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=font_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("set_font_"):
        f_key = data.replace("set_font_", "")
        cfg = load_post_config()
        cfg["font_style"] = f_key
        save_post_config(cfg)
        bot.answer_callback_query(call.id, "Şrift stili bellenildi!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data == "ed_choose_buttons":
        btn_markup = types.InlineKeyboardMarkup()
        btn_markup.row(types.InlineKeyboardButton("--- DÜWME NYŞANY SAÝLAŇ ---", callback_data="noop"))
        for key, name in BUTTON_STYLE_NAMES.items():
            btn_markup.row(types.InlineKeyboardButton(name, callback_data=f"set_btnstyle_{key}"))

        btn_markup.row(types.InlineKeyboardButton("--- SÜTÜNLER SANY ---", callback_data="noop"))
        btn_markup.row(
            types.InlineKeyboardButton("3 Sütün", callback_data="set_cols_3"),
            types.InlineKeyboardButton("2 Sütün", callback_data="set_cols_2"),
            types.InlineKeyboardButton("1 Sütün", callback_data="set_cols_1")
        )
        btn_markup.row(types.InlineKeyboardButton("Awtomatiki Sütün", callback_data="set_cols_auto"))
        btn_markup.row(types.InlineKeyboardButton("⬅️ Yza (Redaktora)", callback_data="ed_open_panel"))

        bot.edit_message_text(
            "🟢 <b>Connect Düwmeleriniň Stilini we Tertibini Saýlaň:</b>\n\n"
            "• <b>Nyşanlar:</b> Ýaşyl status (🟢), Ýyldyrym (⚡), Galkan (🛡️) ýa-da arassa (Connect ↗)\n"
            "• <b>Sütünler:</b> 3 sütünli, 2 sütünli ýa-da 1 sütünli",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=btn_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("set_btnstyle_"):
        b_key = data.replace("set_btnstyle_", "")
        cfg = load_post_config()
        cfg["button_style"] = b_key
        save_post_config(cfg)
        bot.answer_callback_query(call.id, "Düwme stili bellenildi!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data.startswith("set_cols_"):
        c_key = data.replace("set_cols_", "")
        cfg = load_post_config()
        cfg["button_columns"] = c_key
        save_post_config(cfg)
        bot.answer_callback_query(call.id, f"{c_key} sütün bellenildi!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data == "ed_edit_text":
        user_states[user_id] = "waiting_for_text"
        cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
        bot.edit_message_text(
            "✏️ <b>Postuň esasy tekstini täze görnüşde ýazyp ugradyň:</b>\n\n"
            "<i>Häzirki mysal: Используйте Telegram без VPN, нажмите кнопку (connect)</i>",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=cancel_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data == "ed_edit_channel":
        user_states[user_id] = "waiting_for_channel"
        cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
        bot.edit_message_text(
            "💎 <b>Kanalyňyzy baglamak üçin aşakdakylaryň birini iberiň:</b>\n\n"
            "• Açyk <code>@username</code> ýa-da <code>https://t.me/username</code>\n"
            "• Ýa-da <code>-100...</code> kanal ID-si\n"
            "• Ýa-da kanalyňyzdan islendik bir habary göni şu bota <b>Forward</b> ediň!\n\n"
            "<i>Bot üýtgemeýän -100 ID-ni barlap saklaýar we ady üýtgese hem awtomatiki täzeleýär.</i>",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=cancel_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data == "ed_edit_slogan":
        user_states[user_id] = "waiting_for_slogan"
        cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
        bot.edit_message_text(
            "🥇 <b>Aşaky şygary ýazyp ugradyň:</b>\n\n"
            "<i>Häzirki mysal: Самый быстрый канал прокси в Туркменистане</i>",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=cancel_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data == "ed_edit_hashtags":
        user_states[user_id] = "waiting_for_hashtags"
        cancel_markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("❌ Ýatyr", callback_data="ed_cancel"))
        bot.edit_message_text(
            "🏷 <b>Postuň aşagyndaky heştegleri ugradyň:</b>\n\n"
            "<i>Mysal: #ghostproxy #proxy #freeproxy #mtproxy #socks5 #vpn #turkmenistan</i>",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=cancel_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data == "ed_choose_ornament":
        ornament_markup = types.InlineKeyboardMarkup()
        for key, name in ORNAMENT_NAMES.items():
            ornament_markup.row(types.InlineKeyboardButton(name, callback_data=f"set_orn_{key}"))
        ornament_markup.row(types.InlineKeyboardButton("⬅️ Yza (Redaktora)", callback_data="ed_open_panel"))

        bot.edit_message_text(
            "💠 <b>Postdaky bezeg çyzygynyň (Ornament) stilini saýlaň:</b>\n\n"
            "Bu çyzyk kanalyň adynyň ýokarsynda we aşagynda döwrebap bolup görünýär.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=ornament_markup
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("set_orn_"):
        orn_key = data.replace("set_orn_", "")
        cfg = load_post_config()
        cfg["ornament_style"] = orn_key
        save_post_config(cfg)
        bot.answer_callback_query(call.id, "Bezeg stili bellenildi!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data == "ed_reset_defaults":
        old_cfg = load_post_config()
        fresh = DEFAULT_POST_CONFIG.copy()
        # Kanal baglanyşygyny öçürmezden diňe dizaýny standarta gaýtarýar
        fresh["target_channel_id"] = old_cfg.get("target_channel_id", "")
        fresh["channel_mention"] = old_cfg.get("channel_mention", DEFAULT_CHANNEL_LABEL)
        save_post_config(fresh)
        bot.answer_callback_query(call.id, "Dizaýn standarta gaýtaryldy!")
        send_editor_panel(call.message.chat.id, call.message.message_id)
        return

    if data == "ed_preview_post":
        caption = generate_channel_caption()
        banner_path = get_active_banner_path()
        dummy_links = [
            "https://t.me/proxy?server=127.0.0.1&port=443&secret=ee00",
            "https://t.me/proxy?server=127.0.0.1&port=443&secret=ee01",
            "https://t.me/proxy?server=127.0.0.1&port=443&secret=ee02"
        ]
        dummy_markup = build_channel_keyboard(dummy_links)

        try:
            if banner_path and os.path.exists(banner_path):
                with open(banner_path, "rb") as photo:
                    bot.send_photo(
                        chat_id=call.message.chat.id,
                        photo=photo,
                        caption=f"👁 <b>[DESLAPKY SYN / PREVIEW]</b>\n\n{caption}",
                        reply_markup=dummy_markup,
                        parse_mode="HTML"
                    )
            else:
                bot.send_message(
                    chat_id=call.message.chat.id,
                    text=f"👁 <b>[DESLAPKY SYN / PREVIEW]</b>\n\n{caption}",
                    reply_markup=dummy_markup,
                    parse_mode="HTML"
                )
            bot.answer_callback_query(call.id, "Syn ugradyldy!")
        except Exception as e:
            bot.answer_callback_query(call.id, f"Syn säwligi: {e}", show_alert=True)
        return

    if data == "do_post_channel":
        links = pending_posts.get(user_id, [])
        if not links:
            bot.answer_callback_query(call.id, "⚠️ Linkler tapylmady! Täzeden iberiň.", show_alert=True)
            return

        cfg = load_post_config()
        target = resolve_target_channel(cfg)
        if not target:
            bot.answer_callback_query(call.id, "Ilki kanalyňyzy baglaň!", show_alert=True)
            bot.send_message(
                call.message.chat.id,
                "⚠️ <b>Heniz hiç hili kanal baglanmandyr!</b>\n\n"
                "Kanaly baglamak üçin:\n"
                "1. Kanalyňyzdan islendik bir habary göni şu bota <b>Forward (Переслать)</b> ediň,\n"
                "2. Ýa-da <code>/setchannel @täze_username</code> ýa-da <code>/setchannel -100...</code> ýazyň.\n\n"
                "<i>Baglanyşykdan soň şu taýýar posty 1 basyşda ugradyp bilersiňiz!</i>"
            )
            return

        keyboard = build_channel_keyboard(links)
        caption = generate_channel_caption()
        banner_path = get_active_banner_path()

        try:
            if banner_path and os.path.exists(banner_path):
                with open(banner_path, "rb") as photo:
                    sent_msg = bot.send_photo(
                        chat_id=target,
                        photo=photo,
                        caption=caption,
                        reply_markup=keyboard,
                        parse_mode="HTML"
                    )
            else:
                sent_msg = bot.send_message(
                    chat_id=target,
                    text=caption,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )

            # Eger kanalyň ady/@username-i üýtgän bolsa, derrew täzele we -100 ID-ni ýatda sakla
            if sent_msg and getattr(sent_msg, "chat", None):
                sync_channel_metadata(sent_msg.chat)
                updated_id = str(sent_msg.chat.id)
                if target != updated_id:
                    target = updated_id

            col_name = COLUMN_NAMES.get(cfg.get("button_columns", "3"), "3 Sütünli")
            btn_style_name = BUTTON_STYLE_NAMES.get(cfg.get("button_style", "green_dot"), "🟢 Connect ↗")

            bot.edit_message_text(
                f"🚀 <b>Post üstünlikli kanala ugradyldy!</b>\n\n"
                f"• Kanal ID: <code>{html.escape(target)}</code>\n"
                f"• Goşulan düwmeler: <b>{len(links)} sany ({col_name}, {btn_style_name})</b>\n"
                f"• Ulanylan surat: <b>{'Ýüklenen Surat' if cfg.get('use_custom_banner') else '16:9 Kiber Banner'}</b>",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id
            )
            bot.answer_callback_query(call.id, "🚀 Ugradyldy!")
            pending_posts.pop(user_id, None)

        except Exception as e:
            err_str = str(e)
            bot.answer_callback_query(call.id, "Post ugradylyp bilmedi!", show_alert=True)
            if "chat not found" in err_str.lower():
                hint = (
                    f"⚠️ <b>Sebäbi:</b> Telegram <code>{html.escape(target)}</code> salgysyny tapmady.\n\n"
                    "🛠️ <b>Çözüw:</b>\n"
                    "1. Kanalyňyzdan islendik bir habary göni şu bota <b>Forward (Переслать)</b> ediň — bot üýtgemeýän <code>-100...</code> ID-ni saklap şu taýýar posty ugradar.\n"
                    "2. Ýa-da <code>/setchannel @täze_username</code> ýazyň.\n"
                    "3. Render restartdan soňam ýitmezligi üçin Render → Environment → <code>CHANNEL_ID</code> içine şol <code>-100...</code> ID-ni goýuň."
                )
            else:
                hint = f"<i>Bellik: Botuň <code>{html.escape(target)}</code> kanalyňyzda «Post Messages» hukukly Administrator bolmagy hökmanydyr!</i>"

            bot.send_message(
                call.message.chat.id,
                f"❌ <b>Post ugradyp bolmady:</b> <code>{html.escape(err_str)}</code>\n\n{hint}"
            )

# ---------------------------------------------------------
# Main Execution Entrypoint
# ---------------------------------------------------------
def main():
    logger.info(f"Ghost Proxy Bot işe girizilýär... (Režim: {ACTIVE_MODE}, Keep-Alive: {ENABLE_KEEP_ALIVE})")

    if ENABLE_KEEP_ALIVE:
        logger.info("ENABLE_KEEP_ALIVE=true — arka fondaky pinger işjeňleşdirildi.")
        threading.Thread(target=optional_keep_alive_pinger, daemon=True).start()

    if ACTIVE_MODE == "webhook":
        threading.Thread(target=register_webhook_and_commands, daemon=True).start()
        logger.info(f"Flask Webhook serweri 0.0.0.0:{PORT} portunda başlaýar...")
        app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False, threaded=True)
    else:
        try:
            bot.remove_webhook()
        except Exception as e:
            logger.warning(f"Webhook arassalamakda säwlik: {e}")

        threading.Thread(target=register_webhook_and_commands, daemon=True).start()
        threading.Thread(
            target=lambda: app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False, threaded=True),
            daemon=True
        ).start()

        while True:
            try:
                bot.infinity_polling(
                    timeout=20,
                    long_polling_timeout=20,
                    skip_pending=False,
                    allowed_updates=ALLOWED_UPDATES
                )
            except Exception as exc:
                logger.error(f"Polling säwligi: {exc}")
                time.sleep(5)

if __name__ == "__main__":
    main()
