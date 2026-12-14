import os
import sys
import asyncio
import asyncpg
import re
import shutil
import logging
import zipfile
import io
import csv
import uuid
import hashlib
import socket
import json
import html
from decimal import Decimal, InvalidOperation
from typing import Callable, Dict, Any, Awaitable, List, Optional, Tuple

if os.getcwd() not in sys.path:
  sys.path.insert(0, os.getcwd())


def _load_local_env():
  try:
    from dotenv import load_dotenv
    load_dotenv()
  except ImportError:
    env_path = os.path.join(os.getcwd(), ".env")
    if os.path.exists(env_path):
      try:
        with open(env_path, "r", encoding="utf-8") as f:
          for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
              k, v = line.split("=", 1)
              os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
      except Exception:
        pass


_load_local_env()

# Render نىڭ IPv6 مەسىلىسىنى ھەل قىلىش ئۈچۈن مەجبۇرىي IPv4 غا ئۆزگەرتىش
old_getaddrinfo = socket.getaddrinfo


def new_getaddrinfo(*args, **kwargs):
  responses = old_getaddrinfo(*args, **kwargs)
  return [r for r in responses if r[0] == socket.AF_INET]


socket.getaddrinfo = new_getaddrinfo

from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, Router, F, BaseMiddleware
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    CallbackQuery,
    TelegramObject,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    BufferedInputFile,
    CopyTextButton,
    ReplyKeyboardRemove,
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError
import aiohttp
from aiohttp import web

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ====== سىزنىڭ تەڭشەكلىرىڭىز تولدۇرۇلدى ======
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8938550149:AAHD4OlGc4xVzeGglulgDseMgo6emnGoTFs").strip()
ADMIN_IDS = [7875653665]
API_ID = 37171071
API_HASH = "b36f73444855dc87595d2757279b9409"
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://neondb_owner:npg_JTmqd1v6hDjH@ep-blue-queen-bdh0y14l-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
)
SESSIONS_DIR = "sessions"
TEMP_DIR = "temp"
NOTIFICATION_CHANNEL = "-1004358421968"
ACTIVATIONS_CHANNEL_URL = "https://t.me/numberhattab"
UPDATES_CHANNEL_URL = "https://t.me/hattap2024"
UPDATES_CHANNEL_ID = -1002733413221
AUDIT_GROUP_ID = "-1005671293746"
AUDIT_GROUP_URL = "https://t.me/+1yWJjRaUu-I5Mjg0"
MANUAL_WALLET = "e340fa5d9713c087f3803ae2f6d9b9c5"

# ====== Source 1 (Shark TG Integration) ======
SHARKTG_API_URL = "https://sharktg.com/sub/api/"
SHARKTG_API_KEY = os.environ.get("SHARKTG_API_KEY", "f1tds4m56f49lzk5uc4v").strip()
SOURCE_1_KEY = "source_1"
SOURCE_1_LABEL = "مصدر اول"

# ====== Source 2 (Tartuosi Numbers Store Integration) ======
TARTUOSI_BASE_URL = "https://tartuosi-number-api-b522.alo983154.workers.dev"
TARTUOSI_API_TOKEN = os.environ.get("TARTUOSI_API_TOKEN", "tn_atXWqBvMCUQJ5EHI9z6QwEKVOVWlRfhA3fljrhUc").strip()
SOURCE_2_LABEL = "مصدر ثاني"

# ====== Source 3 (TG-Lion Integration) ======
TGLION_BASE_URL = "https://TG-Lion.net"
TGLION_API_KEY = os.environ.get("TGLION_API_KEY", "5gD31xzyl7dCSicbw8").strip()
TGLION_YOUR_ID = os.environ.get("TGLION_YOUR_ID", "7875653665").strip()
SOURCE_3_LABEL = "مصدر ثالث ارقام تلجرام"

ARABIC_COUNTRY_INFO: Dict[str, Tuple[str, str]] = {
    "AM": ("🇦🇲", "أرمينيا"), "AR": ("🇦🇷", "الأرجنتين"), "BW": ("🇧🇼", "بوتسوانا"),
    "CG": ("🇨🇬", "الكونغو"), "CH": ("🇨🇭", "سويسرا"), "CM": ("🇨🇲", "الكاميرون"),
    "CO": ("🇨🇴", "كولومبيا"), "CW": ("🇨🇼", "كوراساو"), "CZ": ("🇨🇿", "التشيك"),
    "DZ": ("🇩🇿", "الجزائر"), "EC": ("🇪🇨", "الإكوادور"), "FJ": ("🇫🇯", "فيجي"),
    "GE": ("🇬🇪", "جورجيا"), "GF": ("🇬🇫", "غويانا الفرنسية"), "GN": ("🇬🇳", "غينيا"),
    "GR": ("🇬🇷", "اليونان"), "GT": ("🇬🇹", "غواتيمالا"), "HK": ("🇭🇰", "هونغ كونغ"),
    "HR": ("🇭🇷", "كرواتيا"), "HT": ("🇭🇹", "هايتي"), "ID": ("🇮🇩", "إندونيسيا"),
    "IL": ("🇮🇱", "إسرائيل"), "IN": ("🇮🇳", "الهند"), "IT": ("🇮🇹", "إيطاليا"),
    "JO": ("🇯🇴", "الأردن"), "JP": ("🇯🇵", "اليابان"), "KG": ("🇰🇬", "قيرغيزستان"),
    "KH": ("🇰🇭", "كمبوديا"), "KW": ("🇰🇼", "الكويت"), "LB": ("🇱🇧", "لبنان"),
    "LT": ("🇱🇹", "ليتوانيا"), "MV": ("🇲🇻", "المالديف"), "NG": ("🇳🇬", "نيجيريا"),
    "NI": ("🇳🇮", "نيكاراغوا"), "OM": ("🇴🇲", "عُمان"), "PT": ("🇵🇹", "البرتغال"),
    "QA": ("🇶🇦", "قطر"), "RO": ("🇷🇴", "رومانيا"), "SA": ("🇸🇦", "السعودية"),
    "SB": ("🇸🇧", "جزر سليمان"), "SY": ("🇸🇾", "سوريا"), "TR": ("🇹🇷", "تركيا"),
    "AE": ("🇦🇪", "الإمارات"), "EG": ("🇪🇬", "مصر"), "IQ": ("🇮🇶", "العراق"),
    "YE": ("🇾🇪", "اليمن"), "LY": ("🇱🇾", "ليبيا"), "TN": ("🇹🇳", "تونس"),
    "MA": ("🇲🇦", "المغرب"), "SD": ("🇸🇩", "السودان"), "PS": ("🇵🇸", "فلسطين"),
    "BH": ("🇧🇭", "البحرين"), "US": ("🇺🇸", "الولايات المتحدة"), "GB": ("🇬🇧", "المملكة المتحدة"),
    "DE": ("🇩🇪", "ألمانيا"), "FR": ("🇫🇷", "فرنسا"), "RU": ("🇷🇺", "روسيا"),
    "CA": ("🇨🇦", "كندا"), "AU": ("🇦🇺", "أستراليا"), "BR": ("🇧🇷", "البرازيل"), "MX": ("🇲🇽", "المكسيك"),
    "1": ("🇺🇸", "الولايات المتحدة"), "7": ("🇷🇺", "روسيا"), "20": ("🇪🇬", "مصر"),
    "27": ("🇿🇦", "جنوب أفريقيا"), "30": ("🇬🇷", "اليونان"), "31": ("🇳🇱", "هولندا"),
    "32": ("🇧🇪", "بلجيكا"), "33": ("🇫🇷", "فرنسا"), "34": ("🇪🇸", "إسبانيا"),
    "36": ("🇭🇺", "المجر"), "39": ("🇮🇹", "إيطاليا"), "40": ("🇷🇴", "رومانيا"),
    "41": ("🇨🇭", "سويسرا"), "43": ("🇦🇹", "النمسا"), "44": ("🇬🇧", "المملكة المتحدة"),
    "45": ("🇩🇰", "الدنمارك"), "46": ("🇸🇪", "السويد"), "47": ("🇳🇴", "النرويج"),
    "48": ("🇵🇱", "بولندا"), "49": ("🇩🇪", "ألمانيا"), "51": ("🇵🇪", "بيرو"),
    "52": ("🇲🇽", "المكسيك"), "53": ("🇨🇺", "كوبا"), "54": ("🇦🇷", "الأرجنتين"),
    "55": ("🇧🇷", "البرازيل"), "56": ("🇨🇱", "تشيلي"), "57": ("🇨🇴", "كولومبيا"),
    "58": ("🇻🇪", "فنزويلا"), "60": ("🇲🇾", "ماليزيا"), "61": ("🇦🇺", "أستراليا"),
    "62": ("🇮🇩", "إندونيسيا"), "63": ("🇵🇭", "الفلبين"), "64": ("🇳🇿", "نيوزيلندا"),
    "65": ("🇸🇬", "سنغافورة"), "66": ("🇹🇭", "تايلاند"), "81": ("🇯🇵", "اليابان"),
    "82": ("🇰🇷", "كوريا الجنوبية"), "84": ("🇻🇳", "فيتنام"), "86": ("🇨🇳", "الصين"),
    "88": ("🇧🇩", "بنغلاديش"), "90": ("🇹🇷", "تركيا"), "91": ("🇮🇳", "الهند"),
    "92": ("🇵🇰", "باكستان"), "93": ("🇦🇫", "أفغانستان"), "94": ("🇱🇰", "سريلانكا"),
    "95": ("🇲🇲", "ميانمار"), "98": ("🇮🇷", "إيران"), "211": ("🇸🇸", "جنوب السودان"),
    "212": ("🇲🇦", "المغرب"), "213": ("🇩🇿", "الجزائر"), "216": ("🇹🇳", "تونس"),
    "218": ("🇱🇾", "ليبيا"), "220": ("🇬🇲", "غامبيا"), "221": ("🇸🇳", "السنغال"),
    "222": ("🇲🇷", "موريتانيا"), "223": ("🇲🇱", "مالي"), "224": ("🇬🇳", "غينيا"),
    "225": ("🇨🇮", "ساحل العاج"), "226": ("🇧🇫", "بوركينا فاسو"), "227": ("🇳🇪", "النيجر"),
    "228": ("🇹🇬", "توغو"), "229": ("🇧🇯", "بنين"), "230": ("🇲🇺", "موريشيوس"),
    "231": ("🇱🇷", "ليبيريا"), "232": ("🇸🇱", "سيراليون"), "233": ("🇬🇭", "غانا"),
    "234": ("🇳🇬", "نيجيريا"), "235": ("🇹🇩", "تشاد"), "236": ("🇨🇫", "أفريقيا الوسطى"),
    "237": ("🇨🇲", "الكاميرون"), "238": ("🇨🇻", "الرأس الأخضر"), "239": ("🇸🇹", "ساو تومي وبرينسيب"),
    "240": ("🇬🇶", "غينيا الاستوائية"), "241": ("🇬🇦", "الغابون"), "242": ("🇨🇬", "الكونغو"),
    "243": ("🇨🇩", "الكونغو الديمقراطية"), "244": ("🇦🇴", "أنغولا"), "245": ("🇬🇼", "غينيا بيساو"),
    "248": ("🇸🇨", "سيشل"), "249": ("🇸🇩", "السودان"), "250": ("🇷🇼", "رواندا"),
    "251": ("🇪🇹", "إثيوبيا"), "252": ("🇸🇴", "الصومال"), "253": ("🇩🇯", "جيبوتي"),
    "254": ("🇰🇪", "كينيا"), "255": ("🇹🇿", "تنزانيا"), "256": ("🇺🇬", "أوغندا"),
    "257": ("🇧🇮", "بوروندي"), "258": ("🇲🇿", "موزمبيق"), "260": ("🇿🇲", "زامبيا"),
    "261": ("🇲🇬", "مدغشقر"), "263": ("🇿🇼", "زيمبابوي"), "264": ("🇳🇦", "ناميبيا"),
    "265": ("🇲🇼", "مالاوي"), "266": ("🇱🇸", "ليسوتو"), "267": ("🇧🇼", "بوتسوانا"),
    "268": ("🇸🇿", "إسواتيني"), "351": ("🇵🇹", "البرتغال"), "352": ("🇱🇺", "لوكسمبورغ"),
    "353": ("🇮🇪", "أيرلندا"), "354": ("🇮🇸", "آيسلندا"), "355": ("🇦🇱", "ألبانيا"),
    "356": ("🇲🇹", "مالطا"), "357": ("🇨🇾", "قبرص"), "358": ("🇫🇮", "فنلندا"),
    "359": ("🇧🇬", "بلغاريا"), "370": ("🇱🇹", "ليتوانيا"), "371": ("🇱🇻", "لاتفيا"),
    "372": ("🇪🇪", "إستونيا"), "373": ("🇲🇩", "مولدوفا"), "374": ("🇦🇲", "أرمينيا"),
    "375": ("🇧🇾", "بيلاروسيا"), "376": ("🇦🇩", "أندورا"), "380": ("🇺🇦", "أوكرانيا"),
    "381": ("🇷🇸", "صربيا"), "382": ("🇲🇪", "الجبل الأسود"), "385": ("🇭🇷", "كرواتيا"),
    "386": ("🇸🇮", "سلوفينيا"), "387": ("🇧🇦", "البوسنة والهرسك"), "389": ("🇲🇰", "مقدونيا الشمالية"),
    "420": ("🇨🇿", "التشيك"), "421": ("🇸🇰", "سلوفاكيا"), "423": ("🇱🇮", "ليختنشتاين"),
    "501": ("🇧🇿", "بليز"), "502": ("🇬🇹", "غواتيمالا"), "503": ("🇸🇻", "السلفادور"),
    "504": ("🇭🇳", "هندوراس"), "505": ("🇳🇮", "نيكاراغوا"), "506": ("🇨🇷", "كوستاريكا"),
    "507": ("🇵🇦", "بنما"), "509": ("🇭🇹", "هايتي"), "591": ("🇧🇴", "بوليفيا"),
    "592": ("🇬🇾", "غيانا"), "593": ("🇪🇨", "الإكوادور"), "594": ("🇬🇫", "غويانا الفرنسية"),
    "595": ("🇵🇾", "باراغواي"), "597": ("🇸🇷", "سورينام"), "598": ("🇺🇾", "أوروغواي"),
    "599": ("🇨🇼", "كوراساو"), "670": ("🇹🇱", "تيمور الشرقية"), "673": ("🇧🇳", "بروناي"),
    "675": ("🇵🇬", "بابوا غينيا الجديدة"), "676": ("🇹🇴", "تونغا"), "677": ("🇸🇧", "جزر سليمان"),
    "678": ("🇻🇺", "فانواتو"), "679": ("🇫🇯", "فيجي"), "685": ("🇼🇸", "ساموا"),
    "852": ("🇭🇰", "هونغ كونغ"), "853": ("🇲🇴", "ماكاو"), "855": ("🇰🇭", "كمبوديا"),
    "856": ("🇱🇦", "لاوس"), "880": ("🇧🇩", "بنغلاديش"), "886": ("🇹🇼", "تايوان"),
    "960": ("🇲🇻", "المالديف"), "961": ("🇱🇧", "لبنان"), "962": ("🇯🇴", "الأردن"),
    "963": ("🇸🇾", "سوريا"), "964": ("🇮🇶", "العراق"), "965": ("🇰🇼", "الكويت"),
    "966": ("🇸🇦", "السعودية"), "967": ("🇾🇪", "اليمن"), "968": ("🇴🇲", "عُمان"),
    "970": ("🇵🇸", "فلسطين"), "971": ("🇦🇪", "الإمارات"), "972": ("🇮🇱", "إسرائيل"),
    "973": ("🇧🇭", "البحرين"), "974": ("🇶🇦", "قطر"), "975": ("🇧🇹", "بوتان"),
    "976": ("🇲🇳", "منغوليا"), "977": ("🇳🇵", "نيبال"), "992": ("🇹🇯", "طاجيكستان"),
    "993": ("🇹🇲", "تركمانستان"), "994": ("🇦🇿", "أذربيجان"), "995": ("🇬🇪", "جورجيا"),
    "996": ("🇰🇬", "قيرغيزستان"), "998": ("🇺🇿", "أوزبكستان"),
}


def format_country_display_ar(country_code: str) -> str:
  code_clean = (country_code or "").strip().upper()
  if not code_clean:
    return "🌍 دولة غير معروفة"
  flag, ar_name = ARABIC_COUNTRY_INFO.get(code_clean, ("🌍", code_clean))
  return f"{flag} {code_clean}" if ar_name == code_clean else f"{flag} {ar_name} ({code_clean})"


SRC2_COUNTRY_FALLBACK: Dict[str, Tuple[str, str]] = {
    **{k: v for k, v in ARABIC_COUNTRY_INFO.items() if not k.isdigit()},
    "AF": ("🇦🇫", "أفغانستان"), "AL": ("🇦🇱", "ألبانيا"), "AO": ("🇦🇴", "أنغولا"), "AT": ("🇦🇹", "النمسا"),
    "AZ": ("🇦🇿", "أذربيجان"), "BA": ("🇧🇦", "البوسنة والهرسك"), "BD": ("🇧🇩", "بنغلاديش"), "BE": ("🇧🇪", "بلجيكا"),
    "BF": ("🇧🇫", "بوركينا فاسو"), "BG": ("🇧🇬", "بلغاريا"), "BI": ("🇧🇮", "بوروندي"), "BJ": ("🇧🇯", "بنين"),
    "BN": ("🇧🇳", "بروناي"), "BO": ("🇧🇴", "بوليفيا"), "BT": ("🇧🇹", "بوتان"), "BY": ("🇧🇾", "بيلاروسيا"),
    "BZ": ("🇧🇿", "بليز"), "CD": ("🇨🇩", "الكونغو الديمقراطية"), "CF": ("🇨🇫", "أفريقيا الوسطى"), "CI": ("🇨🇮", "ساحل العاج"),
    "CL": ("🇨🇱", "تشيلي"), "CN": ("🇨🇳", "الصين"), "CR": ("🇨🇷", "كوستاريكا"), "CU": ("🇨🇺", "كوبا"),
    "CV": ("🇨🇻", "الرأس الأخضر"), "CY": ("🇨🇾", "قبرص"), "DJ": ("🇩🇯", "جيبوتي"), "DK": ("🇩🇰", "الدنمارك"),
    "DO": ("🇩🇴", "الدومينيكان"), "EE": ("🇪🇪", "إستونيا"), "ES": ("🇪🇸", "إسبانيا"), "ET": ("🇪🇹", "إثيوبيا"),
    "FI": ("🇫🇮", "فنلندا"), "GA": ("🇬🇦", "الغابون"), "GH": ("🇬🇭", "غانا"), "GM": ("🇬🇲", "غامبيا"),
    "GQ": ("🇬🇶", "غينيا الاستوائية"), "GW": ("🇬🇼", "غينيا بيساو"), "GY": ("🇬🇾", "غيانا"), "HN": ("🇭🇳", "هندوراس"),
    "HU": ("🇭🇺", "المجر"), "IE": ("🇮🇪", "أيرلندا"), "IR": ("🇮🇷", "إيران"), "IS": ("🇮🇸", "آيسلندا"),
    "JM": ("🇯🇲", "جامايكا"), "KE": ("🇰🇪", "كينيا"), "KR": ("🇰🇷", "كوريا الجنوبية"), "KZ": ("🇰🇿", "كازاخستان"),
    "LA": ("🇱🇦", "لاوس"), "LK": ("🇱🇰", "سريلانكا"), "LR": ("🇱🇷", "ليبيريا"), "LS": ("🇱🇸", "ليسوتو"),
    "LU": ("🇱🇺", "لوكسمبورغ"), "LV": ("🇱🇻", "لاتفيا"), "MD": ("🇲🇩", "مولدوفا"), "ME": ("🇲🇪", "الجبل الأسود"),
    "MG": ("🇲🇬", "مدغشقر"), "MK": ("🇲🇰", "مقدونيا الشمالية"), "ML": ("🇲🇱", "مالي"), "MM": ("🇲🇲", "ميانمار"),
    "MN": ("🇲🇳", "منغوليا"), "MO": ("🇲🇴", "ماكاو"), "MR": ("🇲🇷", "موريتانيا"), "MT": ("🇲🇹", "مالطا"),
    "MU": ("🇲🇺", "موريشيوس"), "MW": ("🇲🇼", "مالاوي"), "MY": ("🇲🇾", "ماليزيا"), "MZ": ("🇲🇿", "موزمبيق"),
    "NA": ("🇳🇦", "ناميبيا"), "NE": ("🇳🇪", "النيجر"), "NL": ("🇳🇱", "هولندا"), "NO": ("🇳🇴", "النرويج"),
    "NP": ("🇳🇵", "نيبال"), "NZ": ("🇳🇿", "نيوزيلندا"), "PA": ("🇵🇦", "بنما"), "PE": ("🇵🇪", "بيرو"),
    "PG": ("🇵🇬", "بابوا غينيا الجديدة"), "PH": ("🇵🇭", "الفلبين"), "PK": ("🇵🇰", "باكستان"), "PL": ("🇵🇱", "بولندا"),
    "PY": ("🇵🇾", "باراغواي"), "RS": ("🇷🇸", "صربيا"), "RW": ("🇷🇼", "رواندا"), "SC": ("🇸🇨", "سيشل"),
    "SE": ("🇸🇪", "السويد"), "SG": ("🇸🇬", "سنغافورة"), "SI": ("🇸🇮", "سلوفينيا"), "SK": ("🇸🇰", "سلوفاكيا"),
    "SL": ("🇸🇱", "سيراليون"), "SN": ("🇸🇳", "السنغال"), "SO": ("🇸🇴", "الصومال"), "SR": ("🇸🇷", "سورينام"),
    "SS": ("🇸🇸", "جنوب السودان"), "ST": ("🇸🇹", "ساو تومي وبرينسيب"), "SV": ("🇸🇻", "السلفادور"), "SZ": ("🇸🇿", "إسواتيني"),
    "TD": ("🇹🇩", "تشاد"), "TG": ("🇹🇬", "توغو"), "TH": ("🇹🇭", "تايلاند"), "TJ": ("🇹🇯", "طاجيكستان"),
    "TL": ("🇹🇱", "تيمور الشرقية"), "TM": ("🇹🇲", "تركمانستان"), "TO": ("🇹🇴", "تونغا"), "TW": ("🇹🇼", "تايوان"),
    "TZ": ("🇹🇿", "تنزانيا"), "UA": ("🇺🇦", "أوكرانيا"), "UG": ("🇺🇬", "أوغندا"), "UK": ("🇬🇧", "المملكة المتحدة"),
    "UY": ("🇺🇾", "أوروغواي"), "UZ": ("🇺🇿", "أوزبكستان"), "VE": ("🇻🇪", "فنزويلا"), "VN": ("🇻🇳", "فيتنام"),
    "VU": ("🇻🇺", "فانواتو"), "WS": ("🇼🇸", "ساموا"), "ZA": ("🇿🇦", "جنوب أفريقيا"), "ZM": ("🇿🇲", "زامبيا"), "ZW": ("🇿🇼", "زيمبابوي"),
}

SRC2_SERVICE_FALLBACK: Dict[str, Tuple[str, str]] = {
    "tg": ("✈️", "تيليجرام"), "telegram": ("✈️", "تيليجرام"), "wa": ("💬", "واتساب"), "whatsapp": ("💬", "واتساب"),
    "ig": ("📸", "إنستغرام"), "instagram": ("📸", "إنستغرام"), "fb": ("📘", "فيسبوك"), "facebook": ("📘", "فيسبوك"),
    "tt": ("🎵", "تيك توك"), "tiktok": ("🎵", "تيك توك"), "go": ("🔍", "جوجل / يوتيوب"), "google": ("🔍", "جوجل / يوتيوب"),
    "tw": ("🐦", "تويتر / X"), "twitter": ("🐦", "تويتر / X"), "sn": ("👻", "سناب شات"), "snapchat": ("👻", "سناب شات"),
    "dc": ("🎮", "ديسكورد"), "discord": ("🎮", "ديسكورد"), "am": ("📦", "أمازون"), "amazon": ("📦", "أمازون"),
    "al": ("🛒", "علي بابا / أيرتل"), "be": ("📱", "بي جيت / بيت"), "vi": ("🟣", "فايبر"), "li": ("💚", "لاين"),
    "vk": ("🔵", "فكونتاكتي"), "ok": ("🟠", "أودنوكلاسنيكي"), "ub": ("🚗", "أوبر"), "ap": ("🍏", "آبل"),
    "wx": ("🍏", "آبل / آيكلاود"), "ms": ("🪟", "مايكروسوفت"), "ya": ("🔴", "ياندكس"), "ma": ("📧", "مايل رو"),
    "mb": ("📧", "ياهو"), "nf": ("🎬", "نتفليكس"), "sp": ("🎧", "سبوتيفاي"), "st": ("🎮", "ستيم"),
    "pp": ("💳", "باي بال"), "bn": ("🟡", "بينانس"), "oi": ("💘", "تيندر"), "av": ("🛍️", "أفيتو"),
    "wb": ("💚", "وي شات"), "im": ("💬", "إيمو"), "sg": ("🔒", "سيجنال"), "zm": ("📹", "زوم"),
    "ai": ("🤖", "ChatGPT / OpenAI"), "dr": ("🤖", "ChatGPT / OpenAI"), "tm": ("🛍️", "تيمو"),
    "sh": ("🛍️", "شي إن"), "ln": ("💼", "لينكدإن"), "rd": ("👽", "ريديت"), "ot": ("🌐", "خدمات أخرى"),
}

SRC2_POPULAR_ORDER = [
    "tg", "telegram", "wa", "whatsapp", "ig", "instagram", "fb", "facebook",
    "tt", "tiktok", "go", "google", "tw", "twitter", "sn", "snapchat",
    "dc", "discord", "am", "amazon", "ap", "wx", "ms", "pp", "bn", "nf",
    "sp", "st", "vi", "li", "vk", "ok", "ub", "al", "be", "ya", "ma", "ot",
]

MAINTENANCE_MESSAGE = (
    "🌹 السلام عليكم ورحمة الله وبركاته\n\nعملاءنا الكرام ❤️\n\n"
    "نود إعلامكم بأن البوت متوقف مؤقتًا حاليًا، وذلك لإجراء بعض التحديثات"
    " والتحسينات التقنية، بهدف تقديم خدمة أفضل وأسرع لكم.\n\n"
    "💎 نعمل دائمًا على تطوير خدماتنا لنكون عند حسن ظنكم.\n\n"
    "🙏 نشكركم على صبركم وثقتكم الغالية، ونعتذر عن أي إزعاج قد يسببه هذا التوقف المؤقت.\n\n"
    "🔔 سنكون سعداء بعودتكم إلينا فور استئناف الخدمة.\n\nشكرًا لثقتكم بنا، ونسعد دائمًا بخدمتكم ❤️"
)

FORCE_CHANNELS = [
    {"title": "القناة الأولى", "username": "hattap2024", "url": "https://t.me/hattap2024", "chat_id": -1002733413221},
    {"title": "القناة الثانية", "username": "numberhattab", "url": "https://t.me/numberhattab", "chat_id": -1004358421968},
]

for d in [SESSIONS_DIR, TEMP_DIR]:
  os.makedirs(d, exist_ok=True)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

pending_logouts = {}
bot_paused_cache: bool = False
balance_notify_cache: bool = True
admin_perms_cache: Dict[int, set] = {}
db_pool: Optional[asyncpg.Pool] = None
src2_active_order_locks: Dict[int, asyncio.Lock] = {}
src3_active_order_locks: Dict[int, asyncio.Lock] = {}

CALLBACK_LABELS = {
    "main_menu": "🏠 القائمة الرئيسية", "buy_menu": "🛒 شراء حساب", "buy_sessions_zip": "📦 شراء جلسات",
    "sms_menu": "📨 SMS & Services", "charge_menu": "💳 شحن رصيد", "shark_buy_menu": "🛍 شراء حسابات جاهز 2",
    "src1_preview": "📋 عرض دول وأسعار مصدر اول ارقام تلجرام", "src2_menu": "🛍 مصدر ثاني متوفر ارقام",
    "src2_buy_start": "🛒 متجر الأرقام (شراء رقم - مصدر ثاني)", "src2_search_svc": "🔍 بحث عن خدمة (مصدر ثاني)",
    "src2_orders_list": "📋 طلباتي السابقة (مصدر ثاني)", "src3_menu": "📲 مصدر ثالث ارقام تلجرام",
    "src3_buy_list": "📱 عرض الدول المتاحة (المصدر الثالث)", "src3_search": "🔍 بحث عن دولة (المصدر الثالث)",
    "src3_orders": "📋 طلباتي (المصدر الثالث)", "adm_src1_menu": "⚙️ إدارة مصدر اول",
    "adm_src1_toggle": "🔄 تبديل حالة مصدر اول", "adm_src1_balance": "💰 عرض رصيد مصدر اول",
    "adm_src1_catalog": "🌍 جلب وعرض كتالوج مصدر اول", "adm_src1_set_price_menu": "🏷️ تحديد سعر البيع لمصدر اول",
    "adm_src1_products": "📦 إدارة المنتجات المحددة (مصدر اول)", "adm_src1_cancel": "❌ إلغاء إدخال السعر",
    "adm_src2_menu": "⚙️ إدارة المصدر الثاني", "adm_src2_toggle": "🔄 تشغيل / إيقاف المصدر الثاني",
    "adm_src2_check": "🔌 فحص اتصال API (المصدر الثاني)", "adm_src2_balance": "💰 عرض رصيد API (المصدر الثاني)",
    "adm_src2_sync": "🔄 مزامنة الخدمات والمنتجات (المصدر الثاني)", "adm_src2_services": "📋 عرض الخدمات (المصدر الثاني)",
    "adm_src2_products": "📦 إدارة المنتجات والأسعار (المصدر الثاني)", "adm_src2_ps": "🔍 بحث عن خدمة (إدارة المصدر الثاني)",
    "adm_src2_pct_menu": "📊 تعديل الأسعار بنسبة مئوية (المصدر الثاني)", "adm_src2_orders": "🧾 عرض جميع الطلبات (المصدر الثاني)",
    "adm_src2_api_orders": "🌐 عرض طلبات API المباشرة (المصدر الثاني)", "adm_src2_stats": "📈 إحصائيات المبيعات والأرباح (المصدر الثاني)",
    "adm_src2_raw": "🔬 فحص رد API الخام (المصدر الثاني)", "adm_src3_menu": "⚙️ إدارة المصدر الثالث",
    "adm_src3_toggle": "🔄 تشغيل / إيقاف المصدر الثالث", "adm_src3_bal": "💰 عرض رصيد API (المصدر الثالث)",
    "adm_src3_sync": "🔄 مزامنة الدول والأسعار (المصدر الثالث)", "adm_src3_ps": "🔍 بحث عن دولة (إدارة المصدر الثالث)",
    "settings_menu": "⚖️ شروط الاستخدام والإعدادات", "terms_of_use": "📜 نص شروط الاستخدام",
    "contact_us": "📞 تواصل معنا", "start_support_chat": "📩 إرسال رسالة دعم للإدارة",
    "manual_deposit_start": "🟢 شحن عبر شامكەش (يدوي)", "ton_charge_info": "💎 شحن عبر الرقمية TON",
    "ton_sent_amount": "💸 ارسلت مبلغي (TON)",
    "search_country_start": "🔍 بحث عن دولة", "admin_panel": "👑 لوحة الإدارة",
    "adm_gc_menu": "🔍 فحص عام", "adm_gc_search": "🔍 بحث عن عميل (فحص عام)",
    "adm_gc_reports": "📊 التقارير اليومية والشهرية والسنوية", "adm_gc_top": "🏆 أكثر العملاء تداولاً",
    "adm_gc_export": "📥 تصدير Excel و CSV", "adm_gc_finance": "🧮 تحليل الإيرادات والمصروفات",
    "adm_gc_bal_notify": "🔔 تبديل إشعار تغير الرصيد", "adm_gc_admins": "👨‍💼 إدارة المشرفين والصلاحيات",
    "admin_bulk_zip": "📂 رفع ZIP جماعي", "admin_users_manage": "👥 إدارة المستخدمين",
    "admin_countries_manage": "🌍 إدارة الأقسام والأسعار", "admin_broadcast": "📢 إرسال رسالة للكل",
    "admin_dm_start": "✉️ مراسلة مستخدم بـ ID", "admin_toggle_maintenance": "⏸️/▶️ إيقاف أو تشغيل البوت مؤقتاً",
    "new_country": "➕ قسم جديد", "skip_2fa_confirm": "⏭️ تخطي (بدون كلمة مرور 2FA)",
    "verify_force_sub": "✅ تم الاشتراك (تحقق الآن)",
}

STATE_LABELS = {
    "BuySessionStates:select_country": "البحث عن دولة لشراء حساب", "BuySessionStates:enter_count": "إدخال عدد الجلسات (ZIP)",
    "ManualDepositStates:waiting_for_txid": "إدخال رقم عملية شامكەش (9 أرقام)", "ManualDepositStates:waiting_for_amount": "إدخال مبلغ شحن شامكەش",
    "TonDepositStates:waiting_for_amount": "إدخال مبلغ الشحن عبر TON",
    "AdminGeneralCheckStates:waiting_for_search": "البحث عن عميل بالـ ID أو الاسم أو الهاتف",
    "AdminGeneralCheckStates:waiting_for_add_admin": "إضافة مشرف جديد بالـ ID",
    "AdminUploadStates:waiting_for_zip": "رفع ملف ZIP للجلسات", "AdminUploadStates:waiting_for_country": "إدخال اسم قسم جديد",
    "AdminUploadStates:waiting_for_price": "إدخال سعر الجلسات", "AdminUploadStates:waiting_for_2fa_input": "إدخال كلمة مرور 2FA",
    "AdminUserStates:search_uid": "البحث عن مستخدم بالـ ID", "AdminUserStates:edit_balance": "تعديل رصيد مستخدم",
    "AdminBroadcastStates:waiting_for_broadcast": "كتابة رسالة جماعية لجميع المستخدمين",
    "AdminDirectMessageStates:waiting_for_target_id": "إدخال ID المستخدم لمراسلته", "AdminDirectMessageStates:waiting_for_message": "كتابة رسالة خاصة لمستخدم",
    "UserReplyToAdminStates:waiting_for_reply": "كتابة رد للمستخدم على رسالة الإدارة", "SupportStates:waiting_for_message": "كتابة رسالة دعم فني",
    "AdminReplyStates:waiting_for_reply_text": "كتابة رد الإدارة على مستخدم", "AdminSource1States:waiting_for_retail_price": "إدخال سعر البيع للعميل (مصدر اول)",
    "AdminSource1States:waiting_for_edit_price": "تعديل سعر بيع منتج (مصدر اول)", "AdminSource2States:waiting_for_edit_price": "تعديل سعر بيع منتج (المصدر الثاني)",
    "AdminSource2States:waiting_for_service_search": "البحث عن خدمة (إدارة المصدر الثاني)", "Source2SearchStates:waiting_for_service_query": "البحث عن خدمة (مصدر ثاني)",
    "Source2SearchStates:waiting_for_country_query": "البحث عن دولة (مصدر ثاني)", "Source3CustomerStates:waiting_for_country_search": "البحث عن دولة (المصدر الثالث)",
    "Source3AdminStates:waiting_for_retail_price": "تعديل سعر بيع دولة (إدارة المصدر الثالث)", "Source3AdminStates:waiting_for_country_search": "البحث عن دولة (إدارة المصدر الثالث)",
}


def describe_callback(cb_data: str) -> str:
  if not cb_data:
    return "زر غير محدد"
  if cb_data in CALLBACK_LABELS:
    return CALLBACK_LABELS[cb_data]
  if cb_data.startswith("adm_src1_cat_page:"):
    return f"📄 التنقل في كتالوج مصدر اول (الصفحة {int(cb_data.split(':', 1)[1]) + 1})"
  if cb_data.startswith("adm_src1_manage:"):
    return f"📦 إدارة منتج مصدر اول: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("adm_src1_edit:"):
    return f"✏️ تعديل سعر منتج مصدر اول: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("adm_src1_del:"):
    return f"🗑️ إزالة منتج مصدر اول: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("src1_buy:"):
    return f"🛍 شراء رقم من مصدر اول للدولة: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("src1_code:"):
    return f"🔑 طلب كود مصدر اول للطلب: <code>{cb_data.split(':', 1)[1]}</code>"
  if cb_data.startswith("src1_refund:"):
    return f"↩️ طلب استرجاع رصيد مصدر اول للطلب: <code>{cb_data.split(':', 1)[1]}</code>"
  if cb_data.startswith("src2_"):
    return f"🛍 مصدر ثاني: <code>{cb_data}</code>"
  if cb_data.startswith("adm_src2_"):
    return f"⚙️ إدارة المصدر الثاني: <code>{cb_data}</code>"
  if cb_data.startswith("src3_"):
    return f"📲 المصدر الثالث: <code>{cb_data}</code>"
  if cb_data.startswith("adm_src3_"):
    return f"⚙️ إدارة المصدر الثالث: <code>{cb_data}</code>"
  if cb_data.startswith("adm_gc_"):
    return f"🔍 فحص عام: <code>{cb_data}</code>"
  if cb_data.startswith("ton_acc:"):
    return f"✅ قرار الإدارة: قبول شحن TON للطلب #{cb_data.split(':', 1)[1]}"
  if cb_data.startswith("ton_rej:"):
    return f"❌ قرار الإدارة: رفض شحن TON للطلب #{cb_data.split(':', 1)[1]}"
  if cb_data.startswith("reply_to_admin:"):
    return f"💬 المستخدم يرد على رسالة الإدارة (الأدمن: <code>{cb_data.split(':', 1)[1]}</code>)"
  if cb_data.startswith("view_accs:"):
    return f"🌍 فتح حسابات دولة: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("buy_acc:"):
    return f"🛒 ضغط على شراء حساب (رقم الحساب في القاعدة: <code>{cb_data.split(':', 1)[1]}</code>)"
  if cb_data.startswith("req:"):
    return f"🔑 طلب جلب كود التفعيل (رقم الحساب: <code>{cb_data.split(':', 1)[1]}</code>)"
  if cb_data.startswith("logout:"):
    return f"🚪 تسجيل الخروج من الجلسة (رقم الحساب: <code>{cb_data.split(':', 1)[1]}</code>)"
  if cb_data.startswith("sess_cat:"):
    return f"📦 اختيار قسم لشراء حزمة ZIP: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("countries_page:"):
    return f"📄 التنقل بين صفحات الدول (الصفحة {int(cb_data.split(':', 1)[1]) + 1})"
  if cb_data.startswith("dep_acc:"):
    parts = cb_data.split(":")
    return f"✅ قرار الإدارة: قبول شحن بمبلغ {parts[2]}$ للعملية {parts[-1]}"
  if cb_data.startswith("dep_rej:"):
    parts = cb_data.split(":")
    return f"❌ قرار الإدارة: رفض شحن للعملية {parts[-1]}"
  if cb_data.startswith("bal_add:"):
    return f"➕ الأدمن اختار زيادة رصيد للمستخدم <code>{cb_data.split(':', 1)[1]}</code>"
  if cb_data.startswith("bal_sub:"):
    return f"➖ الأدمن اختار إنقاص رصيد للمستخدم <code>{cb_data.split(':', 1)[1]}</code>"
  if cb_data.startswith("bal_zero:"):
    return f"🔄 الأدمن اختار تصفير رصيد المستخدم <code>{cb_data.split(':', 1)[1]}</code>"
  if cb_data.startswith("sel_country:"):
    return f"🌍 الأدمن اختار قسم الرفع: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("edit_country:"):
    return f"🌍 الأدمن اختار تعديل القسم: <b>{cb_data.split(':', 1)[1]}</b>"
  if cb_data.startswith("reply_user:"):
    return f"💬 الأدمن بدأ الرد على المستخدم <code>{cb_data.split(':', 1)[1]}</code>"
  return f"🔘 الزر: <code>{cb_data}</code>"


def find_button_text_in_markup(markup: InlineKeyboardMarkup, target_data: str) -> str:
  if not markup or not getattr(markup, "inline_keyboard", None):
    return ""
  for row in markup.inline_keyboard:
    for btn in row:
      if getattr(btn, "callback_data", None) == target_data:
        return btn.text or ""
  return ""


class BuySessionStates(StatesGroup):
  select_country = State()
  enter_count = State()


class ManualDepositStates(StatesGroup):
  waiting_for_txid = State()
  waiting_for_amount = State()


class TonDepositStates(StatesGroup):
  waiting_for_amount = State()


class AdminGeneralCheckStates(StatesGroup):
  waiting_for_search = State()
  waiting_for_add_admin = State()


class AdminUploadStates(StatesGroup):
  waiting_for_zip = State()
  waiting_for_country = State()
  waiting_for_price = State()
  waiting_for_2fa_input = State()


class AdminUserStates(StatesGroup):
  search_uid = State()
  edit_balance = State()


class AdminBroadcastStates(StatesGroup):
  waiting_for_broadcast = State()


class AdminDirectMessageStates(StatesGroup):
  waiting_for_target_id = State()
  waiting_for_message = State()


class UserReplyToAdminStates(StatesGroup):
  waiting_for_reply = State()


class SupportStates(StatesGroup):
  waiting_for_message = State()


class AdminReplyStates(StatesGroup):
  waiting_for_reply_text = State()


class AdminSource1States(StatesGroup):
  waiting_for_retail_price = State()
  waiting_for_edit_price = State()


class AdminSource2States(StatesGroup):
  waiting_for_edit_price = State()
  waiting_for_service_search = State()


class Source2SearchStates(StatesGroup):
  waiting_for_service_query = State()
  waiting_for_country_query = State()


class Source3CustomerStates(StatesGroup):
  waiting_for_country_search = State()


class Source3AdminStates(StatesGroup):
  waiting_for_retail_price = State()
  waiting_for_country_search = State()


# ====== Admin Permissions Helpers ======
def is_admin(uid: int) -> bool:
  return uid in ADMIN_IDS or uid in admin_perms_cache


def has_admin_perm(uid: int, perm: str) -> bool:
  if uid in ADMIN_IDS:
    return True
  perms = admin_perms_cache.get(uid)
  if not perms:
    return False
  return "all" in perms or perm in perms


def get_all_admin_ids() -> List[int]:
  return sorted(list(set(ADMIN_IDS) | set(admin_perms_cache.keys())))


async def load_admins_from_db():
  global admin_perms_cache
  rows = await db_fetchall("SELECT user_id, permissions FROM bot_admins")
  new_cache: Dict[int, set] = {}
  for r in rows:
    p_set = {p.strip() for p in (r["permissions"] or "").split(",") if p.strip()}
    new_cache[int(r["user_id"])] = p_set or {"view_stats"}
  for owner_id in ADMIN_IDS:
    new_cache[owner_id] = {"all"}
  admin_perms_cache = new_cache


async def notify_balance_change(uid: int, delta: float, reason: str, old_bal: Optional[float] = None, new_bal: Optional[float] = None):
  if not balance_notify_cache:
    return
  try:
    if new_bal is None:
      row = await db_fetchone("SELECT balance, username, full_name FROM users WHERE user_id=$1", (uid,))
      new_bal = float(row["balance"]) if row and row["balance"] is not None else 0.0
      uname = (row["username"] or "") if row else ""
      fname = (row["full_name"] or "") if row else ""
    else:
      row = await db_fetchone("SELECT username, full_name FROM users WHERE user_id=$1", (uid,))
      uname = (row["username"] or "") if row else ""
      fname = (row["full_name"] or "") if row else ""
    if old_bal is None:
      old_bal = new_bal - delta
    sign = "+" if delta >= 0 else ""
    u_tag = f"@{uname}" if uname else (fname or "بدون معرف")
    msg_txt = (
        f"🔔 <b>إشعار تغير رصيد</b>\n\n"
        f"👤 العميل: <b>{html.escape(str(u_tag))}</b> (<code>{uid}</code>)\n"
        f"📌 السبب: <b>{html.escape(reason)}</b>\n"
        f"💱 التغيير: <b>{sign}{delta:.2f}$</b>\n"
        f"💰 الرصيد السابق: <b>{old_bal:.2f}$</b> ⬅️ الحالي: <b>{new_bal:.2f}$</b>"
    )
    for adm in get_all_admin_ids():
      if has_admin_perm(adm, "view_stats") or has_admin_perm(adm, "manage_users"):
        try:
          await bot.send_message(adm, msg_txt, parse_mode=ParseMode.HTML)
        except Exception:
          pass
  except Exception as e:
    logger.error(f"Balance notify error: {e}")


# ====== Common Helpers ======
def _format_decimal_2(val: Any) -> Optional[Decimal]:
  if val is None or isinstance(val, bool):
    return None
  try:
    dec = Decimal(str(val).strip())
    return dec.quantize(Decimal("0.01")) if dec.is_finite() else None
  except (InvalidOperation, ValueError):
    return None


def _format_decimal_4(val: Any) -> Optional[Decimal]:
  if val is None or isinstance(val, bool):
    return None
  try:
    dec = Decimal(str(val).strip())
    return dec.quantize(Decimal("0.0001")) if dec.is_finite() else None
  except (InvalidOperation, ValueError):
    return None


def _parse_retail_price_input(raw_text: str) -> Optional[Decimal]:
  try:
    dec = Decimal(raw_text.strip().replace(",", "."))
    return dec.quantize(Decimal("0.01")) if (dec.is_finite() and dec > Decimal("0.00")) else None
  except (InvalidOperation, ValueError):
    return None


def _extract_nested_dict(payload: Dict[str, Any]) -> Dict[str, Any]:
  merged: Dict[str, Any] = dict(payload)
  for nested_key in ["result", "data"]:
    sub = payload.get(nested_key)
    if isinstance(sub, dict):
      for k, v in sub.items():
        if k not in merged or merged[k] is None:
          merged[k] = v
      merged[nested_key] = sub
  return merged


def _extract_first_str(container: Dict[str, Any], keys: List[str]) -> str:
  for k in keys:
    v = container.get(k)
    if v is not None and not isinstance(v, (dict, list, bool)):
      s = str(v).strip()
      if s and s.lower() not in {"none", "null", "false"}:
        return s
  for nested_key in ["result", "data", "order"]:
    sub = container.get(nested_key)
    if isinstance(sub, dict):
      found = _extract_first_str(sub, keys)
      if found:
        return found
  return ""


def _extract_otp_code_from_data(data: Dict[str, Any]) -> str:
  direct = _extract_first_str(data, ["code", "otp", "sms_code", "sms", "activation_code", "message", "text"])
  if direct:
    match = re.search(r"\b(\d{4,8})\b", direct)
    if match:
      return match.group(1)
    if direct.lower() not in {"wait", "waiting", "pending", "no code", "not_ready"}:
      return direct
  for nested_key in ["result", "data", "order"]:
    sub = data.get(nested_key)
    if isinstance(sub, dict):
      found = _extract_otp_code_from_data(sub)
      if found:
        return found
  return ""


# ====== Source 1 Helpers ======
def _is_api_error_response(raw_payload: Dict[str, Any], data: Dict[str, Any]) -> Tuple[bool, str]:
  status_val = str(raw_payload.get("status") or data.get("status") or "").strip().lower()
  ok_val = raw_payload.get("ok") if "ok" in raw_payload else data.get("ok")
  if ok_val is False or status_val in {"error", "fail", "failed", "false"}:
    err_code = _extract_first_str(data, ["error"]) or _extract_first_str(raw_payload, ["error"])
    err_msg = _extract_first_str(data, ["msg", "message", "detail", "reason"]) or _extract_first_str(raw_payload, ["msg", "message", "detail", "reason"])
    wallet_val, wait_val, err_upper = _extract_first_str(data, ["wallet"]), _extract_first_str(data, ["wait"]), err_code.upper()
    if err_upper == "THIS_NOT_FOUND":
      return True, "لا توجد أرقام متاحة لهذه الدولة حالياً (THIS_NOT_FOUND)."
    if err_upper == "BALANCE_INSUFFICIENT":
      return True, f"المزود أعاد BALANCE_INSUFFICIENT{f' | رصيد API: {wallet_val}' if wallet_val else ''}."
    if err_upper == "MANY_ATTEMPTS":
      return True, f"تم إرسال طلبات متكررة بسرعة (MANY_ATTEMPTS{f' | انتظار: {wait_val}' if wait_val else ''})."
    combined = err_msg or err_code or "رفض المزود طلب العملية."
    return True, (f"{combined} ({err_code})" if (err_code and err_code not in combined) else combined)
  return False, ""


async def _sharktg_get_json(params: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
  if not SHARKTG_API_KEY:
    return False, {}, "مفتاح API غير مضبوط في متغير البيئة SHARKTG_API_KEY."
  query_params = {"apiKay": SHARKTG_API_KEY, **params}
  try:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
      async with session.get(SHARKTG_API_URL, params=query_params) as resp:
        raw_text = await resp.text()
        if resp.status != 200:
          return False, {}, f"تعذر الاتصال بالخدمة (رمز الحالة: {resp.status})."
        try:
          payload = await resp.json(content_type=None)
        except Exception:
          return False, {}, f"رد غير متوقع من المزود: {raw_text[:200]}"
  except Exception as e:
    return False, {}, f"حدث خطأ أثناء الاتصال بالخدمة: {e}"
  if not isinstance(payload, dict):
    return False, {}, f"تنسيق الاستجابة غير متوقع: {str(payload)[:200]}"
  merged = _extract_nested_dict(payload)
  is_err, err_msg = _is_api_error_response(payload, merged)
  return (False, merged, err_msg) if is_err else (True, merged, "")


async def fetch_source1_balance() -> Tuple[bool, str, str]:
  ok, data, err = await _sharktg_get_json({"action": "getBalance"})
  raw_preview = str(data)[:600] if data else ""
  if not ok:
    return False, "", (f"{err}\n\n<code>{html.escape(raw_preview)}</code>" if raw_preview else err)
  raw_wallet = data.get("wallet") if data.get("wallet") is not None else data.get(" wallet")
  currency = str(data.get("currency") or "USD").strip() or "USD"
  amount = _format_decimal_2(raw_wallet)
  if amount is not None:
    return True, f"{amount:.2f}", f"{currency}\n\n<code>{html.escape(raw_preview)}</code>"
  if raw_wallet is not None:
    return True, f"{str(raw_wallet).strip()}", f"{currency}\n\n<code>{html.escape(raw_preview)}</code>"
  return False, "", f"لم يتم العثور على قيمة الرصيد.\n\n<code>{html.escape(raw_preview)}</code>"


def _collect_countries_from_container(container: Any, price_map: Dict[str, Optional[Decimal]]) -> None:
  if not isinstance(container, dict):
    return
  for key, val in container.items():
    key_str = str(key).strip()
    if not key_str:
      continue
    if isinstance(val, dict):
      _collect_countries_from_container(val, price_map)
    else:
      code_str, parsed_price = key_str.upper(), _format_decimal_2(val)
      if parsed_price is not None:
        if price_map.get(code_str) is None or parsed_price < price_map[code_str]:
          price_map[code_str] = parsed_price
      elif code_str not in price_map:
        price_map[code_str] = None


async def fetch_source1_countries() -> Tuple[bool, List[Tuple[str, Optional[Decimal]]], str]:
  ok, data, err = await _sharktg_get_json({"action": "getCountrys"})
  if not ok:
    return False, [], err
  price_map: Dict[str, Optional[Decimal]] = {}
  if isinstance(data.get("countries"), dict):
    _collect_countries_from_container(data["countries"], price_map)
  else:
    for k, v in data.items():
      if k not in {"ok", "status", "msg", "message", "error", "result", "data"} and isinstance(v, dict):
        _collect_countries_from_container(v, price_map)
  if not price_map:
    return False, [], "لم يتم العثور على قائمة الدول في الاستجابة."
  return True, sorted(price_map.items(), key=lambda x: x[0]), ""


async def request_source1_number(country_code: str, server: int = 1) -> Tuple[bool, str, str, str]:
  normalized = country_code.strip().upper()
  ok, data, err = await _sharktg_get_json({"action": "getNumber", "country": normalized, "server": server})
  if ok:
    phone = _extract_first_str(data, ["number", "phone", "mobile", "tel", "msisdn", "activation_number"])
    hash_code = _extract_first_str(data, ["hash_code", "hash", "id", "order_id", "activation_id", "tzid", "request_id"])
    if phone and hash_code:
      clean_phone = re.sub(r"[^\d+]", "", phone)
      return True, (clean_phone if clean_phone.startswith("+") else f"+{clean_phone}"), hash_code, ""
    return False, "", "", "لم يقم المزود بإرجاع رقم أو معرف طلب (hash_code) صالح."
  return False, "", "", ((err or "").strip() or "رفض المزود طلب الرقم.")


async def request_source1_code(hash_code: str, auto_logout: Optional[str] = None) -> Tuple[bool, str, str]:
  params: Dict[str, Any] = {"action": "getCode", "hash_code": hash_code}
  if auto_logout:
    params["auto_logout"] = auto_logout
  ok, data, err = await _sharktg_get_json(params)
  if not ok:
    return False, "", err or "تعذر جلب رمز التحقق من المزود."
  code = _extract_otp_code_from_data(data)
  return (True, code, "") if code else (False, "", "لم يصل رمز التحقق بعد، يرجى المحاولة مرة أخرى.")


async def is_source1_enabled() -> bool:
  row = await db_fetchone("SELECT is_enabled FROM provider_source_config WHERE source_key = $1", (SOURCE_1_KEY,))
  return bool(row and row["is_enabled"])


async def set_source1_enabled(enabled: bool) -> bool:
  await db_execute("INSERT INTO provider_source_config (source_key, is_enabled, updated_at) VALUES ($1, $2, NOW()::TEXT) ON CONFLICT (source_key) DO UPDATE SET is_enabled = EXCLUDED.is_enabled, updated_at = NOW()::TEXT", (SOURCE_1_KEY, bool(enabled)))
  return bool(enabled)


async def sync_source1_catalog_prices(items: List[Tuple[str, Optional[Decimal]]]) -> int:
  for code_str, src_price in items:
    await db_execute("INSERT INTO provider_source_catalog (source_key, country_code, source_price, retail_price, is_active, updated_at) VALUES ($1, $2, $3, NULL, TRUE, NOW()::TEXT) ON CONFLICT (source_key, country_code) DO UPDATE SET source_price = EXCLUDED.source_price, updated_at = NOW()::TEXT", (SOURCE_1_KEY, code_str, src_price))
  return len(items)


async def set_source1_retail_price(country_code: str, retail_price: Decimal) -> None:
  await db_execute("INSERT INTO provider_source_catalog (source_key, country_code, source_price, retail_price, is_active, updated_at) VALUES ($1, $2, NULL, $3, TRUE, NOW()::TEXT) ON CONFLICT (source_key, country_code) DO UPDATE SET retail_price = EXCLUDED.retail_price, is_active = TRUE, updated_at = NOW()::TEXT", (SOURCE_1_KEY, country_code.strip().upper(), retail_price))


async def remove_source1_product_from_store(country_code: str) -> None:
  await db_execute("UPDATE provider_source_catalog SET retail_price = NULL, is_active = FALSE, updated_at = NOW()::TEXT WHERE source_key = $1 AND country_code = $2", (SOURCE_1_KEY, country_code.strip().upper()))


async def get_configured_source1_products() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT country_code, source_price, retail_price, is_active FROM provider_source_catalog WHERE source_key = $1 AND is_active = TRUE AND retail_price IS NOT NULL AND retail_price > 0 ORDER BY country_code ASC", (SOURCE_1_KEY,))]


async def get_admin_source1_catalog() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT country_code, source_price, retail_price, is_active FROM provider_source_catalog WHERE source_key = $1 ORDER BY country_code ASC", (SOURCE_1_KEY,))]


async def get_customer_source1_preview_items() -> List[Dict[str, Any]]:
  return await get_configured_source1_products()


async def get_source1_country_item(country_code: str) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT country_code, source_price, retail_price, is_active FROM provider_source_catalog WHERE source_key = $1 AND country_code = $2 AND is_active = TRUE AND retail_price IS NOT NULL AND retail_price > 0", (SOURCE_1_KEY, country_code.strip().upper()))
  return dict(row) if row else None


async def create_source1_order(user_id: int, country_code: str, phone: str, hash_code: str, price: Decimal) -> Optional[int]:
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    row = await conn.fetchrow("INSERT INTO provider_source_orders (source_key, user_id, country_code, phone, hash_code, price, status, created_at) VALUES ($1, $2, $3, $4, $5, $6, 'waiting_code', NOW()::TEXT) RETURNING id", SOURCE_1_KEY, user_id, country_code.strip().upper(), phone, hash_code, price)
    return int(row["id"]) if row else None
  finally:
    await conn.close()


async def get_source1_order(order_id: int) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT id, source_key, user_id, country_code, phone, hash_code, price, status, otp_code FROM provider_source_orders WHERE id = $1 AND source_key = $2", (order_id, SOURCE_1_KEY))
  return dict(row) if row else None


# ====== Source 2 (Tartuosi) API & DB ======
TARTUOSI_KNOWN_ERRORS = {"NO_TOKEN", "BAD_TOKEN", "NO_BALANCE", "OUT_OF_STOCK", "PRICE_CHANGED", "ORDER_FAILED", "RATE_LIMIT", "MAINTENANCE"}


def _short_hash(val: str) -> str:
  return hashlib.md5(val.strip().lower().encode("utf-8")).hexdigest()[:10]


def _get_src2_order_lock(order_id: int) -> asyncio.Lock:
  if order_id not in src2_active_order_locks:
    src2_active_order_locks[order_id] = asyncio.Lock()
  return src2_active_order_locks[order_id]


def _detect_tartuosi_error(http_status: int, payload: Any) -> Tuple[bool, str, str]:
  if isinstance(payload, dict):
    raw_err = next((str(payload[k]).strip() for k in ["error", "code", "error_code", "err"] if isinstance(payload.get(k), str) and payload.get(k).strip()), "")
    if not raw_err and isinstance(payload.get("data"), dict):
      raw_err = next((str(payload["data"][k]).strip() for k in ["error", "code", "error_code", "err"] if isinstance(payload["data"].get(k), str) and payload["data"].get(k).strip()), "")
    raw_msg = next((str(payload[k]).strip() for k in ["message", "msg", "detail", "reason"] if isinstance(payload.get(k), str) and payload.get(k).strip()), "")
    if not raw_msg and isinstance(payload.get("data"), dict):
      raw_msg = next((str(payload["data"][k]).strip() for k in ["message", "msg", "detail", "reason"] if isinstance(payload["data"].get(k), str) and payload["data"].get(k).strip()), "")
    ok_flag = payload.get("ok") if payload.get("ok") is not None else payload.get("success")
    status_str = str(payload.get("status") or "").strip().lower()
    err_upper = raw_err.upper()
    if http_status >= 400 or ok_flag is False or status_str in {"error", "fail", "failed", "false"} or err_upper in TARTUOSI_KNOWN_ERRORS:
      if not err_upper:
        err_upper = "BAD_TOKEN" if http_status == 401 else ("RATE_LIMIT" if http_status == 429 else ("MAINTENANCE" if http_status == 503 else (f"HTTP_{http_status}" if http_status >= 400 else "ORDER_FAILED")))
      return True, err_upper, raw_msg or raw_err or f"HTTP {http_status}"
  elif http_status >= 400:
    return True, f"HTTP_{http_status}", f"HTTP {http_status}"
  return False, "", ""


def _tartuosi_admin_error_text(err_code: str, err_msg: str) -> str:
  code_u = (err_code or "").upper()
  explanations = {
      "NO_TOKEN": "التوكن غير موجود أو لم يتم إرساله (NO_TOKEN).", "BAD_TOKEN": "التوكن غير صالح أو منتهي الصلاحية (BAD_TOKEN).",
      "NO_BALANCE": "رصيد حساب API غير كافٍ لإتمام العملية (NO_BALANCE).", "OUT_OF_STOCK": "لا توجد أرقام متوفرة حالياً لهذا المنتج (OUT_OF_STOCK).",
      "PRICE_CHANGED": "تغير سعر المنتج لدى المصدر (PRICE_CHANGED).", "ORDER_FAILED": "فشل إنشاء الطلب لدى المصدر (ORDER_FAILED).",
      "RATE_LIMIT": "تم تجاوز الحد المسموح للطلبات، يرجى الانتظار (RATE_LIMIT).", "MAINTENANCE": "الخدمة قيد الصيانة حالياً لدى المصدر (MAINTENANCE).",
  }
  base = explanations.get(code_u, f"خطأ من المصدر ({code_u or 'UNKNOWN'})")
  return f"{base} — التفاصيل: {err_msg}" if (err_msg and err_msg.upper() != code_u) else base


def _tartuosi_customer_error_text(err_code: str) -> str:
  code_u = (err_code or "").upper()
  if code_u == "NO_BALANCE":
    return "لايتوفر الآن سيتم قريبا ان شاء الله"
  if code_u == "OUT_OF_STOCK":
    return "⚠️ عذراً، لا تتوفر أرقام لهذا المنتج في الوقت الحالي."
  if code_u == "PRICE_CHANGED":
    return "⚠️ تم تحديث السعر مؤقتاً، يرجى تحديث القائمة وإعادة المحاولة."
  if code_u == "RATE_LIMIT":
    return "⏳ هناك ضغط حالياً، يرجى المحاولة بعد قليل."
  if code_u == "MAINTENANCE":
    return "🔧 الخدمة قيد الصيانة المؤقتة حالياً، يرجى المحاولة لاحقاً."
  return "⚠️ تعذر تنفيذ الطلب حالياً، يرجى المحاولة لاحقاً."


async def _notify_admins_src2_error(context_title: str, err_code: str, err_msg: str):
  text = f"⚠️ <b>تنبيه {SOURCE_2_LABEL}: {html.escape(context_title)}</b>\nالخطأ: <code>{html.escape(_tartuosi_admin_error_text(err_code, err_msg))}</code>"
  for adm in get_all_admin_ids():
    try:
      await bot.send_message(adm, text, parse_mode=ParseMode.HTML)
    except Exception:
      pass


async def _tartuosi_request(method: str, path: str, params: Optional[Dict[str, Any]] = None, json_body: Optional[Dict[str, Any]] = None) -> Tuple[bool, Any, str, str]:
  token = TARTUOSI_API_TOKEN or os.environ.get("TARTUOSI_API_TOKEN", "").strip()
  if not token:
    return False, {}, "NO_TOKEN", "لم يتم ضبط متغير البيئة TARTUOSI_API_TOKEN."
  url = f"{TARTUOSI_BASE_URL.rstrip('/')}{path}"
  headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
  if json_body is not None:
    headers["Content-Type"] = "application/json"
  try:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
      async with session.request(method.upper(), url, headers=headers, params=params, json=json_body) as resp:
        raw_text = await resp.text()
        try:
          payload = json.loads(raw_text) if raw_text.strip() else {}
        except Exception:
          return False, {}, (f"HTTP_{resp.status}" if resp.status >= 400 else "INVALID_JSON"), raw_text[:250]
  except asyncio.TimeoutError:
    return False, {}, "TIMEOUT", "انتهت مهلة الاتصال بالخادم."
  except Exception as e:
    return False, {}, "CONNECTION_ERROR", str(e)
  is_err, err_code, err_msg = _detect_tartuosi_error(resp.status, payload)
  return (False, payload, err_code, err_msg) if is_err else (True, payload, "", "")


def _unwrap_tartuosi_payload(payload: Any) -> Any:
  cur = payload
  for _ in range(2):
    if isinstance(cur, dict):
      if cur.get("data") is not None:
        cur = cur["data"]
        continue
      if cur.get("result") is not None:
        cur = cur["result"]
        continue
    break
  return cur


async def tartuosi_get_me() -> Tuple[bool, Dict[str, Any], str, str]:
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/me")
  if not ok:
    return False, {}, err_code, err_msg
  data = _unwrap_tartuosi_payload(payload)
  return True, (data if isinstance(data, dict) else {"raw": data}), "", ""


async def tartuosi_get_balance() -> Tuple[bool, Optional[Decimal], str, Dict[str, Any], str, str]:
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/balance")
  if not ok:
    return False, None, "USD", {}, err_code, err_msg
  data = _unwrap_tartuosi_payload(payload)
  if isinstance(data, (int, float, str)):
    return True, _format_decimal_4(data), "USD", {"balance": str(data)}, "", ""
  if not isinstance(data, dict):
    return False, None, "USD", {}, "INVALID_RESPONSE", str(data)
  bal_val = next((_format_decimal_4(data[k]) for k in ["balance", "wallet", "amount", "credit", "available", "funds"] if data.get(k) is not None and _format_decimal_4(data[k]) is not None), None)
  return True, bal_val, (str(data.get("currency") or "USD").strip() or "USD"), data, "", ""


def _parse_tartuosi_services(payload: Any) -> List[Dict[str, Any]]:
  data = _unwrap_tartuosi_payload(payload)
  if isinstance(data, dict):
    for k in ["services", "items", "list"]:
      if data.get(k) is not None:
        data = data[k]
        break
  parsed, seen = [], set()

  def _ext(item: Dict[str, Any], fb: str = "") -> Optional[Dict[str, Any]]:
    code = next((str(item[k]).strip() for k in ["service", "code", "slug", "id", "key", "service_code"] if item.get(k) is not None and str(item.get(k)).strip()), fb)
    if not code:
      return None
    name = next((str(item[k]).strip() for k in ["name_ar", "ar_name", "arabic_name", "title_ar", "service_name_ar", "service_name", "display_name", "title", "label", "name"] if item.get(k) is not None and str(item.get(k)).strip()), "")
    emoji = next((str(item[k]).strip() for k in ["emoji", "icon", "service_emoji", "service_icon", "symbol", "badge"] if item.get(k) is not None and str(item.get(k)).strip()), "")
    cnt = item.get("count") if item.get("count") is not None else item.get("available")
    return {"code": code, "name": name or code, "emoji": emoji, "count": cnt, "raw_json": json.dumps(item, ensure_ascii=False)[:600]}

  if isinstance(data, list):
    for item in data:
      if isinstance(item, str) and item.strip() and item.strip().lower() not in seen:
        seen.add(item.strip().lower())
        parsed.append({"code": item.strip(), "name": item.strip(), "emoji": "", "count": None, "raw_json": json.dumps(item)})
      elif isinstance(item, dict):
        svc = _ext(item)
        if svc and svc["code"].lower() not in seen:
          seen.add(svc["code"].lower())
          parsed.append(svc)
  elif isinstance(data, dict):
    for k, v in data.items():
      if k in {"ok", "success", "status", "message", "msg", "total", "page", "pages"}:
        continue
      code = str(k).strip()
      if not code or code.lower() in seen:
        continue
      seen.add(code.lower())
      if isinstance(v, dict):
        svc = _ext(v, fb=code)
        if svc:
          parsed.append(svc)
      else:
        parsed.append({"code": code, "name": (v.strip() or code) if isinstance(v, str) else code, "emoji": "", "count": v if isinstance(v, int) else None, "raw_json": json.dumps({code: v}, ensure_ascii=False)})
  return parsed


async def tartuosi_get_services() -> Tuple[bool, List[Dict[str, Any]], str, str, Any]:
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/numbers/services")
  return (True, _parse_tartuosi_services(payload), "", "", payload) if ok else (False, [], err_code, err_msg, payload)


def _parse_tartuosi_products(payload: Any) -> List[Dict[str, Any]]:
  data = _unwrap_tartuosi_payload(payload)
  if isinstance(data, dict):
    for k in ["products", "items", "list", "catalog"]:
      if data.get(k) is not None:
        data = data[k]
        break
  results: List[Dict[str, Any]] = []

  def _app(d: Dict[str, Any], f_s: str = "", f_c: str = ""):
    sc = next((str(d[k]).strip() for k in ["service", "service_code", "service_slug", "app"] if d.get(k) is not None and str(d.get(k)).strip()), f_s)
    sn = next((str(d[k]).strip() for k in ["service_name_ar", "service_ar", "name_ar", "service_name", "serviceName", "app_name", "service_title", "title", "name"] if d.get(k) is not None and str(d.get(k)).strip()), sc)
    se = next((str(d[k]).strip() for k in ["service_emoji", "service_icon", "emoji", "icon"] if d.get(k) is not None and str(d.get(k)).strip()), "")
    cc = next((str(d[k]).strip() for k in ["country", "country_code", "country_slug", "iso"] if d.get(k) is not None and str(d.get(k)).strip()), f_c)
    cn = next((str(d[k]).strip() for k in ["country_name_ar", "country_ar", "ar_country", "country_name", "countryName", "country_title", "country_label"] if d.get(k) is not None and str(d.get(k)).strip()), cc)
    cf = next((str(d[k]).strip() for k in ["country_flag", "flag", "country_emoji"] if d.get(k) is not None and str(d.get(k)).strip()), "")
    rp = next((_format_decimal_4(d[k]) for k in ["price", "cost", "amount", "rate"] if d.get(k) is not None and _format_decimal_4(d[k]) is not None), None)
    if not sc or not cc or rp is None:
      return
    apid = next((str(d[k]).strip() for k in ["id", "product_id", "productId", "sku"] if d.get(k) is not None and str(d.get(k)).strip()), "")
    stk = None
    for k in ["stock", "count", "available", "quantity", "qty"]:
      if d.get(k) is not None and not isinstance(d.get(k), bool):
        try:
          stk = int(d[k])
          break
        except (ValueError, TypeError):
          pass
    results.append({"product_key": f"{sc.lower()}::{cc.lower()}", "api_product_id": apid, "service_code": sc, "service_name": sn, "service_emoji": se, "country_code": cc, "country_name": cn, "country_flag": cf, "base_price": rp, "stock_count": stk, "raw_json": json.dumps(d, ensure_ascii=False)[:1000]})

  if isinstance(data, list):
    for item in data:
      if isinstance(item, dict):
        _app(item)
  elif isinstance(data, dict):
    for k1, v1 in data.items():
      if k1 in {"ok", "success", "status", "message", "msg", "total", "page", "pages", "total_pages", "totalPages", "limit", "has_more", "hasMore", "next"}:
        continue
      if isinstance(v1, list):
        for item in v1:
          if isinstance(item, dict):
            _app(item, f_s=str(k1))
      elif isinstance(v1, dict):
        if any(pk in v1 for pk in ("price", "cost", "amount", "service", "country")):
          _app(v1, f_s=str(k1))
        else:
          for k2, v2 in v1.items():
            if isinstance(v2, dict):
              _app(v2, f_s=str(k1), f_c=str(k2))
            else:
              p_dec = _format_decimal_4(v2)
              if p_dec is not None:
                results.append({"product_key": f"{str(k1).lower()}::{str(k2).lower()}", "api_product_id": "", "service_code": str(k1), "service_name": str(k1), "service_emoji": "", "country_code": str(k2), "country_name": str(k2), "country_flag": "", "base_price": p_dec, "stock_count": None, "raw_json": json.dumps({str(k2): str(v2)}, ensure_ascii=False)})
  return results


def _extract_pagination_info(payload: Any) -> Dict[str, Any]:
  info: Dict[str, Any] = {}
  if not isinstance(payload, dict):
    return info
  for c in [payload] + [payload[sk] for sk in ["pagination", "meta", "data", "result"] if isinstance(payload.get(sk), dict)]:
    for k in ["total_pages", "totalPages", "pages", "last_page", "lastPage"]:
      if isinstance(c.get(k), int):
        info["total_pages"] = c[k]
    for k in ["total", "total_items", "totalItems"]:
      if isinstance(c.get(k), int):
        info["total"] = c[k]
    for k in ["has_more", "hasMore", "next_page", "nextPage"]:
      if c.get(k) is not None:
        info["has_more"] = bool(c[k])
  return info


async def tartuosi_get_products(service: Optional[str] = None, country: Optional[str] = None, page: Optional[int] = None, limit: Optional[int] = None, offset: Optional[int] = None) -> Tuple[bool, List[Dict[str, Any]], str, str, Any]:
  params: Dict[str, Any] = {k: v for k, v in [("service", service), ("country", country), ("page", page), ("limit", limit), ("offset", offset)] if v is not None}
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/numbers/products", params=params or None)
  return (True, _parse_tartuosi_products(payload), "", "", payload) if ok else (False, [], err_code, err_msg, payload)


async def tartuosi_get_all_products_full(services: Optional[List[Dict[str, Any]]] = None) -> Tuple[bool, List[Dict[str, Any]], str, str, Any]:
  ok, page1_items, err_code, err_msg, raw_p1 = await tartuosi_get_products()
  if not ok:
    return False, [], err_code, err_msg, raw_p1
  merged: Dict[str, Dict[str, Any]] = {it["product_key"]: it for it in page1_items}
  pg = _extract_pagination_info(raw_p1)
  total_pages, has_more, total_expected = pg.get("total_pages"), pg.get("has_more"), pg.get("total")
  if len(page1_items) == 20 or (total_expected and total_expected > len(page1_items)):
    ok_lim, lim_items, _, _, _ = await tartuosi_get_products(limit=1000)
    if ok_lim and len(lim_items) > len(merged):
      for it in lim_items:
        merged[it["product_key"]] = it
  if (total_pages is not None and total_pages > 1 and (total_expected is None or len(merged) < total_expected)) or bool(has_more) or len(merged) == 20:
    for p_num in range(2, min(total_pages or 50, 50) + 1):
      ok_n, items_n, _, _, _ = await tartuosi_get_products(page=p_num)
      if not ok_n or not items_n:
        break
      added_here = sum(1 for it in items_n if it["product_key"] not in merged and not merged.__setitem__(it["product_key"], it))
      if added_here == 0 or (total_pages is not None and p_num >= total_pages):
        break
  if len(merged) == 20:
    ok_off, off_items, _, _, _ = await tartuosi_get_products(offset=20)
    if ok_off and off_items and any(it["product_key"] not in merged for it in off_items):
      for it in off_items:
        merged[it["product_key"]] = it
      for step in range(40, 2000, 20):
        ok_s, step_items, _, _, _ = await tartuosi_get_products(offset=step)
        if not ok_s or not step_items:
          break
        added_s = sum(1 for it in step_items if it["product_key"] not in merged and not merged.__setitem__(it["product_key"], it))
        if added_s == 0:
          break
  if services:
    existing_svcs = {v["service_code"].lower() for v in merged.values()}
    missing_svcs = [s["code"] for s in services if s["code"].lower() not in existing_svcs]
    if missing_svcs:
      ok_t, test_items, _, _, _ = await tartuosi_get_products(service=missing_svcs[0])
      if ok_t and test_items and any(it["product_key"] not in merged for it in test_items):
        for it in test_items:
          merged[it["product_key"]] = it
        sem = asyncio.Semaphore(5)

        async def _f(sc: str):
          async with sem:
            await asyncio.sleep(0.08)
            o_s, its, _, _, _ = await tartuosi_get_products(service=sc)
            return its if o_s else []

        for batch in await asyncio.gather(*[_f(sc) for sc in missing_svcs[1:80]]):
          for it in batch:
            merged[it["product_key"]] = it
  return True, list(merged.values()), "", "", raw_p1


def _parse_tartuosi_order_obj(payload: Any) -> Dict[str, Any]:
  data = _unwrap_tartuosi_payload(payload)
  if isinstance(data, dict) and isinstance(data.get("order"), dict):
    od = dict(data["order"])
    for k, v in data.items():
      if k != "order" and k not in od:
        od[k] = v
    data = od
  if not isinstance(data, dict):
    return {}
  phone = _extract_first_str(data, ["phone", "number", "phone_number", "tel", "msisdn", "mobile"])
  if phone:
    cp = re.sub(r"[^\d+]", "", phone)
    phone = f"+{cp}" if (cp and not cp.startswith("+")) else cp
  otp_code = _extract_otp_code_from_data(data)
  if not otp_code and isinstance(data.get("messages"), list):
    for m_it in data["messages"]:
      otp_code = _extract_otp_code_from_data(m_it) if isinstance(m_it, dict) else (re.search(r"\b(\d{4,8})\b", m_it).group(1) if isinstance(m_it, str) and re.search(r"\b(\d{4,8})\b", m_it) else "")
      if otp_code:
        break
  return {
      "api_order_id": _extract_first_str(data, ["id", "order_id", "orderId", "activation_id"]),
      "phone": phone, "status": _extract_first_str(data, ["status", "state"]).lower(), "otp_code": otp_code,
      "price": next((_format_decimal_4(data[k]) for k in ["price", "cost", "amount"] if data.get(k) is not None and _format_decimal_4(data[k]) is not None), None),
      "can_cancel": next((data[k] for k in ["can_cancel", "cancelable", "cancellable", "allow_cancel"] if isinstance(data.get(k), bool)), None),
      "ref": _extract_first_str(data, ["ref", "reference"]), "service": _extract_first_str(data, ["service", "service_code"]),
      "country": _extract_first_str(data, ["country", "country_code"]), "raw": data,
  }


async def tartuosi_buy_number(service: str, country: str, order_ref: str) -> Tuple[bool, Dict[str, Any], str, str]:
  ok, payload, err_code, err_msg = await _tartuosi_request("POST", "/api/v1/numbers/buy", json_body={"service": service, "country": country, "ref": order_ref})
  if not ok:
    return False, {}, err_code, err_msg
  parsed = _parse_tartuosi_order_obj(payload)
  return (True, parsed, "", "") if (parsed.get("api_order_id") and parsed.get("phone")) else (False, parsed, "ORDER_FAILED", f"استجابة غير مكتملة من API عند الشراء: {str(payload)[:300]}")


async def tartuosi_get_order(api_order_id: str) -> Tuple[bool, Dict[str, Any], str, str]:
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/numbers/order", params={"id": str(api_order_id)})
  return (True, _parse_tartuosi_order_obj(payload), "", "") if ok else (False, {}, err_code, err_msg)


async def tartuosi_cancel_order(api_order_id: str) -> Tuple[bool, Dict[str, Any], str, str]:
  oid_val: Any = int(api_order_id) if str(api_order_id).strip().isdigit() else str(api_order_id)
  ok, payload, err_code, err_msg = await _tartuosi_request("POST", "/api/v1/numbers/cancel", json_body={"id": oid_val})
  return (True, _parse_tartuosi_order_obj(payload), "", "") if ok else (False, {}, err_code, err_msg)


async def tartuosi_get_orders() -> Tuple[bool, List[Dict[str, Any]], str, str]:
  ok, payload, err_code, err_msg = await _tartuosi_request("GET", "/api/v1/numbers/orders")
  if not ok:
    return False, [], err_code, err_msg
  data = _unwrap_tartuosi_payload(payload)
  if isinstance(data, dict):
    for k in ["orders", "items", "list"]:
      if data.get(k) is not None:
        data = data[k]
        break
  return True, ([_parse_tartuosi_order_obj(o) for o in data if isinstance(o, dict)] if isinstance(data, list) else []), "", ""


def _src2_service_sort_key(service_code: str, display_name: str) -> Tuple[int, str]:
  try:
    idx = SRC2_POPULAR_ORDER.index((service_code or "").strip().lower())
  except ValueError:
    idx = 999
  return (idx, display_name.lower())


def _get_src2_service_parts(service_code: str, service_name: str = "", service_emoji: str = "") -> Tuple[str, str]:
  code_c = (service_code or "").strip()
  code_l = code_c.lower()
  fb_emoji, fb_name = SRC2_SERVICE_FALLBACK.get(code_l, ("📱", code_c))
  final_name = service_name.strip() if (service_name and service_name.strip().lower() != code_l) else fb_name
  final_emoji = service_emoji.strip() if (service_emoji and service_emoji.strip()) else fb_emoji
  return ("", final_name) if (final_name and ord(final_name[0]) > 0x2000) else (final_emoji, final_name)


def _format_src2_service_label(service_code: str, service_name: str = "", service_emoji: str = "", show_code: bool = False) -> str:
  emoji, name = _get_src2_service_parts(service_code, service_name, service_emoji)
  prefix = f"{emoji} " if emoji else ""
  return f"{prefix}{name} ({service_code})" if (show_code and name.lower() != (service_code or "").strip().lower()) else f"{prefix}{name}"


def _format_src2_country_label(country_code: str, country_name: str = "", country_flag: str = "", include_code: bool = False) -> str:
  c_up = (country_code or "").strip().upper()
  fb_flag, fb_ar = SRC2_COUNTRY_FALLBACK.get(c_up, ("🌍", ""))
  final_flag = country_flag.strip() if (country_flag and country_flag.strip()) else fb_flag
  if fb_ar:
    return f"{final_flag} {fb_ar} ({c_up})" if include_code else f"{final_flag} {fb_ar}"
  if country_name and country_name.strip().upper() != c_up:
    return f"{final_flag} {country_name.strip()} ({c_up})" if include_code else f"{final_flag} {country_name.strip()}"
  return f"{final_flag} {c_up or 'غير معروف'}"


def _format_src2_status_ar(status: str) -> str:
  return {"pending": "⏳ قيد المعالجة", "waiting_code": "⏳ بانتظار وصول رمز التحقق...", "completed": "✅ مكتمل (تم استلام الكود)", "cancelled": "❌ ملغي", "failed": "⚠️ فشل الطلب"}.get((status or "").lower(), status)


async def _acquire_conn():
  return (await db_pool.acquire(), True) if db_pool is not None else (await asyncpg.connect(DATABASE_URL), False)


async def _release_conn(conn, from_pool: bool):
  if from_pool and db_pool is not None:
    await db_pool.release(conn)
  else:
    await conn.close()


async def is_source2_enabled() -> bool:
  row = await db_fetchone("SELECT is_enabled FROM tartuosi_s2_config WHERE id = 1")
  return True if row is None else bool(row["is_enabled"])


async def set_source2_enabled(enabled: bool) -> bool:
  await db_execute("INSERT INTO tartuosi_s2_config (id, is_enabled, updated_at) VALUES (1, $1, NOW()::TEXT) ON CONFLICT (id) DO UPDATE SET is_enabled = EXCLUDED.is_enabled, updated_at = NOW()::TEXT", (bool(enabled),))
  return bool(enabled)


async def sync_source2_services_to_db(services: List[Dict[str, Any]]) -> int:
  if not services:
    return 0
  conn, fp = await _acquire_conn()
  try:
    async with conn.transaction():
      for s in services:
        await conn.execute("INSERT INTO tartuosi_s2_services (service_code, service_name, service_emoji, available_count, raw_json, updated_at) VALUES ($1, $2, $3, $4, $5, NOW()::TEXT) ON CONFLICT (service_code) DO UPDATE SET service_name = EXCLUDED.service_name, service_emoji = EXCLUDED.service_emoji, available_count = EXCLUDED.available_count, raw_json = EXCLUDED.raw_json, updated_at = NOW()::TEXT", s["code"], s["name"], s.get("emoji") or "", s.get("count"), s.get("raw_json") or "")
  finally:
    await _release_conn(conn, fp)
  return len(services)


async def sync_source2_products_to_db(products: List[Dict[str, Any]], services_map: Optional[Dict[str, Dict[str, str]]] = None) -> Tuple[int, int]:
  inserted, updated, services_map = 0, 0, services_map or {}
  conn, fp = await _acquire_conn()
  try:
    async with conn.transaction():
      for p in products:
        sc = p["service_code"]
        sm = services_map.get(sc.lower(), {})
        sn, se = sm.get("name") or p["service_name"] or sc, sm.get("emoji") or p.get("service_emoji") or ""
        cc, cn, cf, bp = p["country_code"], p["country_name"] or p["country_code"], p.get("country_flag") or "", p["base_price"]
        ex = await conn.fetchrow("SELECT id FROM tartuosi_s2_products WHERE product_key = $1", p["product_key"])
        if ex:
          await conn.execute("UPDATE tartuosi_s2_products SET api_product_id=$1, service_code=$2, service_name=$3, service_emoji=$4, country_code=$5, country_name=$6, country_flag=$7, base_price=$8, stock_count=$9, raw_json=$10, updated_at=NOW()::TEXT WHERE id=$11", p["api_product_id"], sc, sn, se, cc, cn, cf, bp, p["stock_count"], p["raw_json"], ex["id"])
          updated += 1
        else:
          dr = max(Decimal("0.01"), bp.quantize(Decimal("0.01")))
          await conn.execute("INSERT INTO tartuosi_s2_products (product_key, api_product_id, service_code, service_name, service_emoji, country_code, country_name, country_flag, base_price, retail_price, is_custom_price, stock_count, is_paused, is_hidden, raw_json, updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,FALSE,$11,FALSE,FALSE,$12,NOW()::TEXT)", p["product_key"], p["api_product_id"], sc, sn, se, cc, cn, cf, bp, dr, p["stock_count"], p["raw_json"])
          inserted += 1
  finally:
    await _release_conn(conn, fp)
  return inserted, updated


async def sync_source2_from_api(force: bool = True) -> Tuple[bool, str]:
  ok_s, services, _, _, _ = await tartuosi_get_services()
  services_map = {}
  svc_count = 0
  if ok_s and services:
    svc_count = await sync_source2_services_to_db(services)
    services_map = {s["code"].lower(): {"name": s["name"], "emoji": s.get("emoji") or ""} for s in services}
  ok_p, products, err_code_p, err_msg_p, _ = await tartuosi_get_all_products_full(services)
  if not ok_p:
    return False, _tartuosi_admin_error_text(err_code_p, err_msg_p)
  ins, upd = await sync_source2_products_to_db(products, services_map)
  return True, f"تمت المزامنة بنجاح: {svc_count} خدمة، {ins} منتج جديد، {upd} منتج محدث."


async def ensure_source2_catalog_populated() -> Tuple[bool, str]:
  cnt_p = await db_fetchone("SELECT COUNT(*) FROM tartuosi_s2_products")
  cnt_s = await db_fetchone("SELECT COUNT(*) FROM tartuosi_s2_services")
  return (True, "") if (cnt_p and cnt_p[0] > 0 and cnt_s and cnt_s[0] > 0) else await sync_source2_from_api()


async def get_source2_customer_services() -> List[Dict[str, Any]]:
  svc_rows = await db_fetchall("SELECT service_code, service_name, service_emoji FROM tartuosi_s2_services")
  prod_rows = await db_fetchall("SELECT service_code, MAX(service_name) AS service_name, MAX(COALESCE(service_emoji, '')) AS service_emoji, COUNT(*) AS total_p, SUM(CASE WHEN is_paused=FALSE AND is_hidden=FALSE AND retail_price>0 THEN 1 ELSE 0 END) AS active_p FROM tartuosi_s2_products GROUP BY service_code")
  prod_by_code = {r["service_code"].lower(): dict(r) for r in prod_rows}
  merged: Dict[str, Dict[str, Any]] = {}
  for r in svc_rows:
    sc = r["service_code"]
    pi = prod_by_code.get(sc.lower())
    if pi and pi["total_p"] > 0 and pi["active_p"] == 0:
      continue
    merged[sc.lower()] = {"service_code": sc, "service_name": r["service_name"] or sc, "service_emoji": r["service_emoji"] or "", "active_count": int(pi["active_p"]) if pi else 0, "hash": _short_hash(sc)}
  for sc_l, pi in prod_by_code.items():
    if pi["active_p"] > 0 and sc_l not in merged:
      merged[sc_l] = {"service_code": pi["service_code"], "service_name": pi["service_name"] or pi["service_code"], "service_emoji": pi["service_emoji"] or "", "active_count": int(pi["active_p"]), "hash": _short_hash(pi["service_code"])}
  out = list(merged.values())
  out.sort(key=lambda x: _src2_service_sort_key(x["service_code"], _get_src2_service_parts(x["service_code"], x["service_name"], x["service_emoji"])[1]))
  return out


async def get_source2_admin_service_categories() -> List[Dict[str, Any]]:
  rows = await db_fetchall("SELECT service_code, MAX(service_name) AS service_name, MAX(COALESCE(service_emoji, '')) AS service_emoji, COUNT(*) AS total_p, SUM(CASE WHEN is_paused=FALSE AND is_hidden=FALSE THEN 1 ELSE 0 END) AS active_p FROM tartuosi_s2_products GROUP BY service_code")
  out = [{"service_code": r["service_code"], "service_name": r["service_name"] or r["service_code"], "service_emoji": r["service_emoji"] or "", "total_count": int(r["total_p"]), "active_count": int(r["active_p"]), "hash": _short_hash(r["service_code"])} for r in rows]
  out.sort(key=lambda x: _src2_service_sort_key(x["service_code"], _get_src2_service_parts(x["service_code"], x["service_name"], x["service_emoji"])[1]))
  return out


async def resolve_source2_service_by_hash(svc_hash: str) -> Optional[Tuple[str, str, str]]:
  for s in (await get_source2_customer_services()) + (await get_source2_admin_service_categories()):
    if s["hash"] == svc_hash:
      return s["service_code"], s["service_name"], s["service_emoji"]
  return None


async def get_source2_customer_countries_for_service(service_code: str) -> List[Dict[str, Any]]:
  q = "SELECT id, country_code, COALESCE(NULLIF(country_name, ''), country_code) AS country_name, COALESCE(country_flag, '') AS country_flag, retail_price, stock_count FROM tartuosi_s2_products WHERE LOWER(service_code)=LOWER($1) AND is_paused=FALSE AND is_hidden=FALSE AND retail_price>0 ORDER BY retail_price ASC, country_name ASC"
  rows = await db_fetchall(q, (service_code,))
  if not rows:
    ok_p, api_prods, _, _, _ = await tartuosi_get_products(service=service_code)
    if ok_p and api_prods:
      filtered = [p for p in api_prods if p["service_code"].lower() == service_code.lower()]
      if filtered:
        await sync_source2_products_to_db(filtered)
        rows = await db_fetchall(q, (service_code,))
  return [{**dict(r), "country_hash": _short_hash(r["country_code"])} for r in rows]


async def get_source2_admin_products_for_service(service_code: str) -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM tartuosi_s2_products WHERE LOWER(service_code)=LOWER($1) ORDER BY retail_price ASC, country_code ASC", (service_code,))]


async def get_source2_product_by_id(prod_id: int) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT * FROM tartuosi_s2_products WHERE id = $1", (prod_id,))
  return dict(row) if row else None


async def get_all_source2_products() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM tartuosi_s2_products ORDER BY service_code ASC, retail_price ASC, country_code ASC")]


async def apply_source2_percentage_adjustment(percent: int) -> int:
  mult = Decimal("1") + (Decimal(str(percent)) / Decimal("100"))
  conn, fp = await _acquire_conn()
  updated = 0
  try:
    async with conn.transaction():
      for r in await conn.fetch("SELECT id, retail_price FROM tartuosi_s2_products"):
        new_p = max(Decimal("0.01"), (Decimal(str(r["retail_price"])) * mult).quantize(Decimal("0.01")))
        await conn.execute("UPDATE tartuosi_s2_products SET retail_price=$1, is_custom_price=TRUE, updated_at=NOW()::TEXT WHERE id=$2", new_p, r["id"])
        updated += 1
      await conn.execute("INSERT INTO tartuosi_s2_config (id, is_enabled, global_markup_percent, updated_at) VALUES (1, TRUE, $1, NOW()::TEXT) ON CONFLICT (id) DO UPDATE SET global_markup_percent = EXCLUDED.global_markup_percent, updated_at = NOW()::TEXT", Decimal(str(percent)))
  finally:
    await _release_conn(conn, fp)
  return updated


async def update_source2_product_retail_price(prod_id: int, new_price: Decimal) -> None:
  await db_execute("UPDATE tartuosi_s2_products SET retail_price=$1, is_custom_price=TRUE, updated_at=NOW()::TEXT WHERE id=$2", (new_price, prod_id))


async def toggle_source2_product_paused(prod_id: int) -> Optional[bool]:
  row = await db_fetchone("SELECT is_paused FROM tartuosi_s2_products WHERE id=$1", (prod_id,))
  if not row:
    return None
  nv = not bool(row["is_paused"])
  await db_execute("UPDATE tartuosi_s2_products SET is_paused=$1, updated_at=NOW()::TEXT WHERE id=$2", (nv, prod_id))
  return nv


async def toggle_source2_product_hidden(prod_id: int) -> Optional[bool]:
  row = await db_fetchone("SELECT is_hidden FROM tartuosi_s2_products WHERE id=$1", (prod_id,))
  if not row:
    return None
  nv = not bool(row["is_hidden"])
  await db_execute("UPDATE tartuosi_s2_products SET is_hidden=$1, updated_at=NOW()::TEXT WHERE id=$2", (nv, prod_id))
  return nv


async def toggle_source2_service_paused(service_code: str) -> bool:
  row = await db_fetchone("SELECT COUNT(*) AS cnt FROM tartuosi_s2_products WHERE LOWER(service_code)=LOWER($1) AND is_paused=FALSE", (service_code,))
  np = bool(row and row["cnt"] > 0)
  await db_execute("UPDATE tartuosi_s2_products SET is_paused=$1, updated_at=NOW()::TEXT WHERE LOWER(service_code)=LOWER($2)", (np, service_code))
  return np


async def toggle_source2_service_hidden(service_code: str) -> bool:
  row = await db_fetchone("SELECT COUNT(*) AS cnt FROM tartuosi_s2_products WHERE LOWER(service_code)=LOWER($1) AND is_hidden=FALSE", (service_code,))
  nh = bool(row and row["cnt"] > 0)
  await db_execute("UPDATE tartuosi_s2_products SET is_hidden=$1, updated_at=NOW()::TEXT WHERE LOWER(service_code)=LOWER($2)", (nh, service_code))
  return nh


async def get_source2_order_by_id(order_id: int) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT * FROM tartuosi_s2_orders WHERE id=$1", (order_id,))
  return dict(row) if row else None


async def get_user_source2_orders(user_id: int) -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM tartuosi_s2_orders WHERE user_id=$1 ORDER BY id DESC", (user_id,))]


async def get_all_source2_orders() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM tartuosi_s2_orders ORDER BY id DESC")]


async def get_source2_sales_stats() -> Dict[str, Any]:
  tp = datetime.now().strftime("%Y-%m-%d") + "%"
  tr = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price),0) AS revenue, COALESCE(SUM(profit),0) AS profit FROM tartuosi_s2_orders WHERE status='completed' AND charge_status='charged' AND refund_status='none'")
  dr = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price),0) AS revenue, COALESCE(SUM(profit),0) AS profit FROM tartuosi_s2_orders WHERE status='completed' AND charge_status='charged' AND refund_status='none' AND created_at LIKE $1", (tp,))
  cr = await db_fetchone("SELECT COUNT(*) AS cnt FROM tartuosi_s2_orders WHERE status IN ('cancelled','failed') OR refund_status='refunded'")
  wr = await db_fetchone("SELECT COUNT(*) AS cnt FROM tartuosi_s2_orders WHERE status='waiting_code'")
  return {
      "total_count": int(tr["cnt"]) if tr else 0, "total_revenue": _format_decimal_2(tr["revenue"]) if tr else Decimal("0.00"), "total_profit": _format_decimal_2(tr["profit"]) if tr else Decimal("0.00"),
      "today_count": int(dr["cnt"]) if dr else 0, "today_revenue": _format_decimal_2(dr["revenue"]) if dr else Decimal("0.00"), "today_profit": _format_decimal_2(dr["profit"]) if dr else Decimal("0.00"),
      "cancelled_count": int(cr["cnt"]) if cr else 0, "waiting_count": int(wr["cnt"]) if wr else 0,
  }


# ====== Source 3 (TG-Lion) API & DB ======
def _get_src3_order_lock(order_id: int) -> asyncio.Lock:
  if order_id not in src3_active_order_locks:
    src3_active_order_locks[order_id] = asyncio.Lock()
  return src3_active_order_locks[order_id]


def get_tglion_missing_env_fields() -> List[str]:
  missing = []
  if not TGLION_API_KEY or TGLION_API_KEY == "YOUR_API_KEY_HERE":
    missing.append("TGLION_API_KEY")
  if not TGLION_YOUR_ID or TGLION_YOUR_ID == "YOUR_ID_HERE":
    missing.append("TGLION_YOUR_ID")
  return missing


async def check_tglion_env_and_notify_admins() -> bool:
  missing = get_tglion_missing_env_fields()
  if not missing:
    return True
  logger.error(f"[TG-Lion] Missing env vars: {', '.join(missing)}")
  missing_text = "</code>\n• <code>".join(missing)
  msg_text = f"⚠️ <b>تنبيه إعدادات {SOURCE_3_LABEL}:</b>\n\nالقيم التالية غير مضبوطة:\n• <code>{missing_text}</code>"
  for adm in get_all_admin_ids():
    try:
      await bot.send_message(adm, msg_text, parse_mode=ParseMode.HTML)
    except Exception:
      pass
  return False


async def _tglion_get(action: str, extra_params: Optional[Dict[str, Any]] = None) -> Tuple[bool, Dict[str, Any], str]:
  missing = get_tglion_missing_env_fields()
  if missing:
    return False, {}, f"بيانات الاتصال ناقصة في .env: {', '.join(missing)}"
  params: Dict[str, Any] = {"action": action, "apiKey": TGLION_API_KEY, "YourID": TGLION_YOUR_ID}
  if extra_params:
    for k, v in extra_params.items():
      if v is not None and str(v).strip() != "":
        params[k] = v
  try:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25)) as session:
      async with session.get(TGLION_BASE_URL, params=params) as resp:
        raw_text = await resp.text()
        if resp.status >= 400:
          return False, {}, f"خطأ HTTP {resp.status} من الخادم."
        try:
          payload = json.loads(raw_text) if raw_text.strip() else {}
        except Exception:
          return False, {}, f"رد غير بصيغة JSON: {raw_text[:200]}"
  except asyncio.TimeoutError:
    return False, {}, "انتهت مهلة الاتصال بـ API."
  except Exception as e:
    return False, {}, f"تعذر الاتصال بـ API: {e}"
  if not isinstance(payload, dict):
    return False, {}, f"تنسيق استجابة غير متوقع: {str(payload)[:200]}"
  st = str(payload.get("status") or "").strip().lower()
  if st in {"error", "fail", "failed", "false"} or payload.get("error"):
    return False, payload, str(payload.get("message") or payload.get("msg") or payload.get("error") or "فشل الطلب").strip()
  return True, payload, ""


async def tglion_get_balance() -> Tuple[bool, Optional[Decimal], str, str]:
  ok, data, err = await _tglion_get("get_balance")
  if not ok:
    return False, None, "USD", err
  raw_bal = str(data.get("balance") or "").strip()
  m = re.search(r"[-+]?\d+(?:\.\d+)?", raw_bal)
  cm = re.search(r"[A-Za-z]+", raw_bal)
  bal_num = _format_decimal_4(m.group(0)) if m else None
  curr = cm.group(0).upper() if cm else "USD"
  return (True, bal_num, curr, "") if bal_num is not None else (False, None, curr, f"قيمة رصيد غير صالحة: {raw_bal}")


def _parse_tglion_country_item(code_hint: str, obj: Dict[str, Any]) -> Optional[Dict[str, Any]]:
  code = str(obj.get("code") or code_hint or "").strip().upper()
  if not code:
    return None
  try:
    qty = max(0, int(obj.get("qty") or 0))
  except (ValueError, TypeError):
    qty = 0
  price = _format_decimal_4(obj.get("price"))
  if price is None or price < Decimal("0.0000"):
    price = Decimal("0.0000")
  return {"country_code": code, "country_name": str(obj.get("name") or code).strip(), "code_num": str(obj.get("code_Num") or "").strip(), "qty": qty, "base_price": price}


async def tglion_get_available_countries() -> Tuple[bool, List[Dict[str, Any]], str]:
  ok, data, err = await _tglion_get("available_countries")
  if not ok:
    return False, [], err
  items: List[Dict[str, Any]] = []
  cr = data.get("countries")
  if isinstance(cr, dict):
    for k, v in cr.items():
      if isinstance(v, dict):
        p = _parse_tglion_country_item(str(k), v)
        if p:
          items.append(p)
  elif isinstance(cr, list):
    for v in cr:
      if isinstance(v, dict):
        p = _parse_tglion_country_item("", v)
        if p:
          items.append(p)
  if not items:
    ok_ci, data_ci, err_ci = await _tglion_get("country_info")
    if not ok_ci:
      return False, [], err or err_ci
    cc = data_ci.get("countries") if isinstance(data_ci.get("countries"), (dict, list)) else data_ci
    if isinstance(cc, dict):
      if "code" in cc and "name" in cc:
        p = _parse_tglion_country_item("", cc)
        if p:
          items.append(p)
      else:
        for k, v in cc.items():
          if isinstance(v, dict):
            p = _parse_tglion_country_item(str(k), v)
            if p:
              items.append(p)
    elif isinstance(cc, list):
      for v in cc:
        if isinstance(v, dict):
          p = _parse_tglion_country_item("", v)
          if p:
            items.append(p)
  return True, items, ""


async def tglion_get_country_info(country_code: str) -> Tuple[bool, Optional[Dict[str, Any]], str]:
  ok, data, err = await _tglion_get("country_info", {"country_code": country_code.strip().lower()})
  if not ok:
    return False, None, err
  parsed = _parse_tglion_country_item(country_code, data)
  return (True, parsed, "") if parsed else (False, None, "لم يتم العثور على بيانات الدولة في الرد.")


async def tglion_buy_number(country_code: str, max_price: Optional[Decimal] = None) -> Tuple[bool, Dict[str, Any], str]:
  params: Dict[str, Any] = {"country_code": country_code.strip().lower()}
  if max_price is not None and max_price > Decimal("0"):
    params["maxPrice"] = str(max_price)
  ok, data, err = await _tglion_get("getNumber", params)
  if not ok:
    return False, {}, err
  number = str(data.get("Number") or data.get("number") or "").strip()
  if not number:
    return False, {}, f"لم يتم إرجاع رقم صالح من الخادم: {str(data)[:200]}"
  cn = re.sub(r"[^\d+]", "", number)
  return True, {"phone": (cn if cn.startswith("+") else f"+{cn}"), "name": str(data.get("name") or country_code).strip(), "price": _format_decimal_4(data.get("price"))}, ""


async def tglion_get_code(phone_number: str) -> Tuple[bool, str, str, str]:
  ok, data, err = await _tglion_get("getCode", {"number": phone_number})
  if not ok:
    return False, "", "", err
  code = str(data.get("code") or "").strip()
  twofa = str(data.get("pass") or "").strip()
  if not code or code.lower() in {"none", "null", "wait", "waiting"}:
    return False, "", twofa, "بانتظار وصول رمز التحقق..."
  return True, code, twofa, ""


async def is_source3_enabled() -> bool:
  row = await db_fetchone("SELECT is_enabled FROM source3_tglion_config WHERE id = 1")
  return True if row is None else bool(row["is_enabled"])


async def set_source3_enabled(enabled: bool) -> bool:
  await db_execute("INSERT INTO source3_tglion_config (id, is_enabled, updated_at) VALUES (1, $1, NOW()::TEXT) ON CONFLICT (id) DO UPDATE SET is_enabled = EXCLUDED.is_enabled, updated_at = NOW()::TEXT", (bool(enabled),))
  return bool(enabled)


async def sync_source3_countries() -> Tuple[bool, str]:
  ok, items, err = await tglion_get_available_countries()
  if not ok:
    return False, err
  deduped = {it["country_code"]: it for it in items}
  conn, fp = await _acquire_conn()
  inserted, updated = 0, 0
  try:
    async with conn.transaction():
      codes = list(deduped.keys())
      if codes:
        await conn.execute("UPDATE source3_tglion_products SET qty = 0, updated_at = NOW()::TEXT WHERE NOT (country_code = ANY($1::text[]))", codes)
      for code, item in deduped.items():
        ex = await conn.fetchrow("SELECT id, retail_price, is_custom_price FROM source3_tglion_products WHERE country_code = $1", code)
        bp = item["base_price"]
        if ex:
          cur_r = Decimal(str(ex["retail_price"] or 0))
          new_r = cur_r if (ex["is_custom_price"] or cur_r > 0) else bp.quantize(Decimal("0.01"))
          await conn.execute("UPDATE source3_tglion_products SET country_name=$1, code_num=$2, qty=$3, base_price=$4, retail_price=$5, updated_at=NOW()::TEXT WHERE country_code=$6", item["country_name"], item["code_num"], item["qty"], bp, new_r, code)
          updated += 1
        else:
          dr = max(Decimal("0.01"), bp.quantize(Decimal("0.01")))
          await conn.execute("INSERT INTO source3_tglion_products (country_code, country_name, code_num, qty, base_price, retail_price, is_custom_price, is_paused, is_hidden, updated_at) VALUES ($1,$2,$3,$4,$5,$6,FALSE,FALSE,FALSE,NOW()::TEXT)", code, item["country_name"], item["code_num"], item["qty"], bp, dr)
          inserted += 1
  finally:
    await _release_conn(conn, fp)
  return True, f"تمت المزامنة بنجاح: {inserted} دولة جديدة، {updated} دولة محدثة."


async def ensure_source3_populated() -> Tuple[bool, str]:
  row = await db_fetchone("SELECT COUNT(*) AS cnt FROM source3_tglion_products")
  return (True, "") if (row and row["cnt"] > 0) else await sync_source3_countries()


async def get_source3_customer_products() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM source3_tglion_products WHERE is_paused=FALSE AND is_hidden=FALSE AND retail_price>0 AND qty>0 ORDER BY retail_price ASC, country_name ASC")]


async def get_source3_admin_products() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM source3_tglion_products ORDER BY qty DESC, country_code ASC")]


async def get_source3_product_by_id(prod_id: int) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT * FROM source3_tglion_products WHERE id=$1", (prod_id,))
  return dict(row) if row else None


async def get_source3_order_by_id(order_id: int) -> Optional[Dict[str, Any]]:
  row = await db_fetchone("SELECT * FROM source3_tglion_orders WHERE id=$1", (order_id,))
  return dict(row) if row else None


async def get_user_source3_orders(user_id: int) -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM source3_tglion_orders WHERE user_id=$1 ORDER BY id DESC", (user_id,))]


async def get_all_source3_orders() -> List[Dict[str, Any]]:
  return [dict(r) for r in await db_fetchall("SELECT * FROM source3_tglion_orders ORDER BY id DESC")]


async def _notify_admins_src3(text: str) -> None:
  for adm in get_all_admin_ids():
    try:
      await bot.send_message(adm, text, parse_mode=ParseMode.HTML)
    except Exception:
      pass


# ====== Core Bot Functions & Middlewares ======
async def is_bot_paused() -> bool:
  return bot_paused_cache


async def set_bot_paused(paused: bool):
  global bot_paused_cache
  bot_paused_cache = paused
  await db_execute("INSERT INTO settings (key, value) VALUES ('bot_paused', $1) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", ("1" if paused else "0",))


async def set_balance_notify_enabled(enabled: bool):
  global balance_notify_cache
  balance_notify_cache = enabled
  await db_execute("INSERT INTO settings (key, value) VALUES ('balance_notify_enabled', $1) ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", ("1" if enabled else "0",))


async def load_settings_from_db():
  global bot_paused_cache, balance_notify_cache
  row = await db_fetchone("SELECT value FROM settings WHERE key='bot_paused'")
  bot_paused_cache = bool(row and row["value"] == "1")
  row_bn = await db_fetchone("SELECT value FROM settings WHERE key='balance_notify_enabled'")
  balance_notify_cache = True if row_bn is None else (row_bn["value"] == "1")


async def check_user_subscribed_all(uid: int) -> tuple[bool, list[dict]]:
  if is_admin(uid):
    return True, []
  missing = []
  for ch in FORCE_CHANNELS:
    try:
      member = await bot.get_chat_member(chat_id=ch["chat_id"], user_id=uid)
      if getattr(member, "status", None) not in {"member", "administrator", "creator"}:
        missing.append(ch)
    except Exception:
      missing.append(ch)
  return len(missing) == 0, missing


def force_sub_keyboard(missing_channels: list[dict] | None = None) -> InlineKeyboardMarkup:
  kb = [[InlineKeyboardButton(text=f"📢 اشترك في {ch['title']} (@{ch['username']})", url=ch["url"], style="primary")] for ch in (missing_channels or FORCE_CHANNELS)]
  kb.append([InlineKeyboardButton(text="✅ تم الاشتراك (تفعيل البوت تلقائياً)", callback_data="verify_force_sub", style="success")])
  return InlineKeyboardMarkup(inline_keyboard=kb)


async def send_force_sub_prompt(target_msg: Message, missing_channels: list[dict] | None = None):
  await safe_edit_or_send(target_msg, text="🔒 <b>عذراً، لا يمكنك استخدام البوت قبل الاشتراك في القنوات التالية:</b>\n\n1️⃣ القناة الأولى: <b>@hattap2024</b>\n2️⃣ القناة الثانية: <b>@numberhattab</b>\n\n📌 يرجى الانضمام إلى <b>القناتين معاً</b>، ثم اضغط على زر <b>«✅ تم الاشتراك»</b> ليتم تشغيل البوت لك تلقائياً.", parse_mode=ParseMode.HTML, reply_markup=force_sub_keyboard(missing_channels))


async def safe_edit_or_send(message: Message, text=None, reply_markup=None, parse_mode=None, photo=None, caption=None, document=None):
  try:
    if photo:
      await message.edit_caption(caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
    elif document:
      raise Exception("Cannot edit document")
    else:
      await message.edit_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
  except Exception:
    try:
      await message.delete()
    except Exception:
      pass
    if photo:
      await message.answer_photo(photo=photo, caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
    elif document:
      await message.answer_document(document=document, caption=caption, reply_markup=reply_markup, parse_mode=parse_mode)
    else:
      await message.answer(text=text, reply_markup=reply_markup, parse_mode=parse_mode)


async def init_db():
  global db_pool
  if db_pool is None:
    db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    await conn.execute("CREATE TABLE IF NOT EXISTS users (user_id BIGINT PRIMARY KEY, username TEXT, balance REAL DEFAULT 0.0, is_banned INTEGER DEFAULT 0)")
    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS full_name TEXT")
    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS phone TEXT")
    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TEXT")
    await conn.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_active TEXT")
    await conn.execute("CREATE TABLE IF NOT EXISTS bot_admins (user_id BIGINT PRIMARY KEY, role TEXT NOT NULL DEFAULT 'moderator', permissions TEXT NOT NULL DEFAULT 'view_stats,manage_users,manage_deposits', added_by BIGINT, added_at TEXT)")
    for owner_id in ADMIN_IDS:
      await conn.execute("INSERT INTO bot_admins (user_id, role, permissions, added_by, added_at) VALUES ($1, 'super_admin', 'all', $1, NOW()::TEXT) ON CONFLICT (user_id) DO UPDATE SET role='super_admin', permissions='all'", owner_id)
    await conn.execute("CREATE TABLE IF NOT EXISTS accounts (id SERIAL PRIMARY KEY, phone TEXT UNIQUE, session_file TEXT, price REAL DEFAULT 2.0, country TEXT DEFAULT 'General', status TEXT DEFAULT 'available', session_2fa_pass TEXT DEFAULT NULL)")
    await conn.execute("CREATE TABLE IF NOT EXISTS categories (country TEXT PRIMARY KEY)")
    await conn.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, user_id BIGINT, phone TEXT, price REAL, date TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS manual_deposits (id SERIAL PRIMARY KEY, user_id BIGINT, txid TEXT UNIQUE, amount REAL, status TEXT DEFAULT 'pending', date TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS ton_deposits (id SERIAL PRIMARY KEY, user_id BIGINT, amount REAL, status TEXT DEFAULT 'pending', date TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS provider_source_config (source_key TEXT PRIMARY KEY, is_enabled BOOLEAN NOT NULL DEFAULT FALSE, updated_at TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS provider_source_catalog (source_key TEXT NOT NULL, country_code TEXT NOT NULL, source_price NUMERIC(12,2), retail_price NUMERIC(12,2), is_active BOOLEAN NOT NULL DEFAULT TRUE, updated_at TEXT, PRIMARY KEY (source_key, country_code))")
    await conn.execute("CREATE TABLE IF NOT EXISTS provider_source_orders (id SERIAL PRIMARY KEY, source_key TEXT NOT NULL, user_id BIGINT NOT NULL, country_code TEXT NOT NULL, phone TEXT NOT NULL, hash_code TEXT NOT NULL, price NUMERIC(12,2) NOT NULL, status TEXT NOT NULL DEFAULT 'waiting_code', otp_code TEXT, created_at TEXT)")
    await conn.execute("INSERT INTO provider_source_config (source_key, is_enabled, updated_at) VALUES ($1, FALSE, NOW()::TEXT) ON CONFLICT (source_key) DO NOTHING", SOURCE_1_KEY)
    await conn.execute("CREATE TABLE IF NOT EXISTS tartuosi_s2_config (id INTEGER PRIMARY KEY DEFAULT 1, is_enabled BOOLEAN NOT NULL DEFAULT TRUE, global_markup_percent NUMERIC(8,2) NOT NULL DEFAULT 0.00, updated_at TEXT)")
    await conn.execute("INSERT INTO tartuosi_s2_config (id, is_enabled, global_markup_percent, updated_at) VALUES (1, TRUE, 0.00, NOW()::TEXT) ON CONFLICT (id) DO NOTHING")
    await conn.execute("CREATE TABLE IF NOT EXISTS tartuosi_s2_services (service_code TEXT PRIMARY KEY, service_name TEXT, service_emoji TEXT, available_count INTEGER, raw_json TEXT, updated_at TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS tartuosi_s2_products (id SERIAL PRIMARY KEY, product_key TEXT UNIQUE NOT NULL, api_product_id TEXT, service_code TEXT NOT NULL, service_name TEXT, service_emoji TEXT, country_code TEXT NOT NULL, country_name TEXT, country_flag TEXT, base_price NUMERIC(12,4) NOT NULL, retail_price NUMERIC(12,4) NOT NULL, is_custom_price BOOLEAN NOT NULL DEFAULT FALSE, stock_count INTEGER, is_paused BOOLEAN NOT NULL DEFAULT FALSE, is_hidden BOOLEAN NOT NULL DEFAULT FALSE, raw_json TEXT, updated_at TEXT)")
    await conn.execute("ALTER TABLE tartuosi_s2_products ADD COLUMN IF NOT EXISTS service_emoji TEXT")
    await conn.execute("ALTER TABLE tartuosi_s2_products ADD COLUMN IF NOT EXISTS country_flag TEXT")
    await conn.execute("CREATE TABLE IF NOT EXISTS tartuosi_s2_confirm_tokens (order_ref TEXT PRIMARY KEY, user_id BIGINT NOT NULL, product_id INTEGER NOT NULL, created_at TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS tartuosi_s2_orders (id SERIAL PRIMARY KEY, user_id BIGINT NOT NULL, api_order_id TEXT, order_ref TEXT UNIQUE NOT NULL, service_code TEXT NOT NULL, service_name TEXT, country_code TEXT NOT NULL, country_name TEXT, phone TEXT, base_price NUMERIC(12,4) NOT NULL, retail_price NUMERIC(12,4) NOT NULL, profit NUMERIC(12,4) NOT NULL DEFAULT 0.0000, status TEXT NOT NULL DEFAULT 'pending', otp_code TEXT, can_cancel BOOLEAN NOT NULL DEFAULT TRUE, charge_status TEXT NOT NULL DEFAULT 'pending', refund_status TEXT NOT NULL DEFAULT 'none', api_error TEXT, created_at TEXT, updated_at TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS source3_tglion_config (id INTEGER PRIMARY KEY DEFAULT 1, is_enabled BOOLEAN NOT NULL DEFAULT TRUE, updated_at TEXT)")
    await conn.execute("INSERT INTO source3_tglion_config (id, is_enabled, updated_at) VALUES (1, TRUE, NOW()::TEXT) ON CONFLICT (id) DO NOTHING")
    await conn.execute("CREATE TABLE IF NOT EXISTS source3_tglion_products (id SERIAL PRIMARY KEY, country_code TEXT UNIQUE NOT NULL, country_name TEXT NOT NULL DEFAULT '', code_num TEXT, qty INTEGER NOT NULL DEFAULT 0, base_price NUMERIC(12,4) NOT NULL DEFAULT 0.0000, retail_price NUMERIC(12,4) NOT NULL DEFAULT 0.0000, is_custom_price BOOLEAN NOT NULL DEFAULT FALSE, is_paused BOOLEAN NOT NULL DEFAULT FALSE, is_hidden BOOLEAN NOT NULL DEFAULT FALSE, updated_at TEXT)")
    await conn.execute("CREATE TABLE IF NOT EXISTS source3_tglion_orders (id SERIAL PRIMARY KEY, user_id BIGINT NOT NULL, country_code TEXT NOT NULL, country_name TEXT, phone TEXT NOT NULL, base_price NUMERIC(12,4) NOT NULL DEFAULT 0.0000, retail_price NUMERIC(12,4) NOT NULL DEFAULT 0.0000, profit NUMERIC(12,4) NOT NULL DEFAULT 0.0000, otp_code TEXT, twofa_pass TEXT, status TEXT NOT NULL DEFAULT 'waiting_code', charge_status TEXT NOT NULL DEFAULT 'charged', refund_status TEXT NOT NULL DEFAULT 'none', api_error TEXT, created_at TEXT, updated_at TEXT)")
  finally:
    await conn.close()


async def db_execute(query, params=()):
  idx = 1
  while "?" in query:
    query = query.replace("?", f"${idx}", 1)
    idx += 1
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    return await conn.execute(query, *params)
  finally:
    await conn.close()


async def db_fetchone(query, params=()):
  idx = 1
  while "?" in query:
    query = query.replace("?", f"${idx}", 1)
    idx += 1
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    return await conn.fetchrow(query, *params)
  finally:
    await conn.close()


async def db_fetchall(query, params=()):
  idx = 1
  while "?" in query:
    query = query.replace("?", f"${idx}", 1)
    idx += 1
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    return await conn.fetch(query, *params)
  finally:
    await conn.close()


async def touch_user_activity(uid: int, uname: str = "", full_name: str = ""):
  try:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn, fp = await _acquire_conn()
    try:
      await conn.execute(
          "INSERT INTO users (user_id, username, full_name, created_at, last_active) VALUES ($1, $2, $3, $4, $4) "
          "ON CONFLICT (user_id) DO UPDATE SET "
          "username = COALESCE(NULLIF(EXCLUDED.username, ''), users.username), "
          "full_name = COALESCE(NULLIF(EXCLUDED.full_name, ''), users.full_name), "
          "created_at = COALESCE(users.created_at, EXCLUDED.created_at), "
          "last_active = EXCLUDED.last_active",
          uid, uname or "", full_name or "", now_str
      )
    finally:
      await _release_conn(conn, fp)
  except Exception:
    pass


def mask_phone(phone: str) -> str:
  return phone if (not phone or len(phone) < 6) else phone[:-4] + "****"


async def format_user_summary(uid: int) -> str:
  row = await db_fetchone("SELECT username, balance FROM users WHERE user_id=$1", (uid,))
  bal = float(row["balance"]) if row and row["balance"] is not None else 0.0
  db_uname = row["username"] if row and row["username"] else None
  tg_user = None
  try:
    tg_user = await bot.get_chat(uid)
  except Exception:
    pass
  full_name = getattr(tg_user, "full_name", None) or getattr(tg_user, "first_name", None) or "غير معروف"
  uname = getattr(tg_user, "username", None) or db_uname
  phone_num = getattr(tg_user, "phone_number", None)
  contact_line = f"🔗 تليجرام: @{uname}" if uname else (f"📱 رقم الهاتف: <code>+{phone_num.lstrip('+')}</code> (بلا معرف @)" if phone_num else "🔗 تليجرام: بلا معرف (@) / الرقم غير ظاهر")
  return f"👤 الاسم: <b>{full_name}</b>\n{contact_line}\n🆔 المعرف الرقمي: <code>{uid}</code>\n💰 الرصيد المتبقي: <b>{bal:.2f}$</b>"


async def send_audit_log(uid: int, action_title: str, details: str):
  try:
    user_block = await format_user_summary(uid)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    await bot.send_message(AUDIT_GROUP_ID, f"🕵️‍♂️ <b>سجل نشاط: {action_title}</b>\n━━━━━━━━━━━━━━━━━━\n{user_block}\n━━━━━━━━━━━━━━━━━━\n{details}\n🕒 الوقت: <code>{now_str}</code>", parse_mode=ParseMode.HTML, disable_web_page_preview=True)
  except Exception as e:
    logger.error(f"Audit log error: {e}")


class MaintenanceMiddleware(BaseMiddleware):

  async def __call__(self, handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: Dict[str, Any]) -> Any:
    if not await is_bot_paused():
      return await handler(event, data)
    if isinstance(event, Message) and event.from_user:
      if str(event.chat.id) == str(AUDIT_GROUP_ID) or is_admin(event.from_user.id):
        return await handler(event, data)
      await event.answer(MAINTENANCE_MESSAGE)
      return
    elif isinstance(event, CallbackQuery) and event.from_user:
      if is_admin(event.from_user.id):
        return await handler(event, data)
      await event.answer("⏸️ البوت متوقف مؤقتاً للصيانة والتحديث.", show_alert=False)
      if event.message:
        try:
          await event.message.answer(MAINTENANCE_MESSAGE)
        except Exception:
          pass
      return
    return await handler(event, data)


class ForceSubscriptionMiddleware(BaseMiddleware):

  async def __call__(self, handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: Dict[str, Any]) -> Any:
    uid = None
    if isinstance(event, Message) and event.from_user:
      if str(event.chat.id) == str(AUDIT_GROUP_ID):
        return await handler(event, data)
      uid = event.from_user.id
    elif isinstance(event, CallbackQuery) and event.from_user:
      uid = event.from_user.id
      if event.data == "verify_force_sub":
        return await handler(event, data)
    if uid is not None:
      is_sub, missing = await check_user_subscribed_all(uid)
      if not is_sub:
        if isinstance(event, Message):
          await event.answer("🔒 <b>عذراً، لا يمكنك استخدام البوت قبل الاشتراك في القنوات التالية:</b>\n\n1️⃣ القناة الأولى: <b>@hattap2024</b>\n2️⃣ القناة الثانية: <b>@numberhattab</b>\n\n📌 يرجى الاشتراك في <b>القناتين معاً</b>، ثم اضغط على زر <b>«✅ تم الاشتراك»</b> ليبدأ البوت تلقائياً.", parse_mode=ParseMode.HTML, reply_markup=force_sub_keyboard(missing))
          return
        elif isinstance(event, CallbackQuery):
          await event.answer("⚠️ يجب الاشتراك في القناتين أولاً لاستخدام البوت!", show_alert=True)
          if event.message:
            await send_force_sub_prompt(event.message, missing)
          return
    return await handler(event, data)


class LiveActivityMiddleware(BaseMiddleware):

  async def __call__(self, handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: Dict[str, Any]) -> Any:
    state_ctx: FSMContext = data.get("state")
    current_state = None
    if state_ctx:
      try:
        current_state = await state_ctx.get_state()
      except Exception:
        pass
    state_arabic = STATE_LABELS.get(current_state, current_state) if current_state else ""
    if isinstance(event, Message) and event.from_user and str(event.chat.id) != str(AUDIT_GROUP_ID):
      uid = event.from_user.id
      asyncio.create_task(touch_user_activity(uid, event.from_user.username or "", event.from_user.full_name or ""))
      if event.text:
        content_desc = f"🚀 فتح البوت / أمر البدء: <code>{event.text}</code>" if event.text.startswith("/start") else (f"✍️ كتب في خانة (<b>{state_arabic}</b>):\n<code>{event.text}</code>" if state_arabic else f"✍️ أرسل رسالة / نص:\n<code>{event.text}</code>")
      elif event.document:
        content_desc = f"📎 أرسل ملفاً: <code>{event.document.file_name}</code>"
      elif event.photo:
        content_desc = "🖼️ أرسل صورة"
      else:
        content_desc = f"📌 تفاعل ({event.content_type})"
      asyncio.create_task(send_audit_log(uid, "متابعة خطوة / إدخال مستخدم ⌨️", content_desc))
    elif isinstance(event, CallbackQuery) and event.from_user:
      uid, cb_data = event.from_user.id, event.data or ""
      asyncio.create_task(touch_user_activity(uid, event.from_user.username or "", event.from_user.full_name or ""))
      btn_text = find_button_text_in_markup(event.message.reply_markup, cb_data) if (event.message and event.message.reply_markup) else ""
      desc_text = describe_callback(cb_data)
      details_line = f"🔘 ضغط على الزر: <b>{btn_text}</b>\n📌 الوصف: {desc_text}" if (btn_text and not cb_data.startswith(("view_accs:", "buy_acc:", "sess_cat:", "src1_buy:", "src2_cf:", "src3_buy:"))) else f"📌 الإجراء: {desc_text}"
      if state_arabic:
        details_line += f"\n📍 أثناء حالة: <b>{state_arabic}</b>"
      asyncio.create_task(send_audit_log(uid, "ضغط على زر 🔘", details_line))
    return await handler(event, data)


router.message.middleware(MaintenanceMiddleware())
router.callback_query.middleware(MaintenanceMiddleware())
router.message.middleware(ForceSubscriptionMiddleware())
router.callback_query.middleware(ForceSubscriptionMiddleware())
router.message.middleware(LiveActivityMiddleware())
router.callback_query.middleware(LiveActivityMiddleware())


async def test_audit_group_connection():
  try:
    await bot.send_message(AUDIT_GROUP_ID, f"✅ تم ربط البوت بنجاح مع مجموعة المراقبة (المراقبة التفصيلية مفعلة)!\n🕒 الوقت: <code>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</code>", parse_mode=ParseMode.HTML)
  except Exception as e:
    logger.error(f"Test audit group error: {e}")


def main_kb(uid):
  kb = [
      [InlineKeyboardButton(text="🛒 شراء حساب", callback_data="buy_menu", style="success")],
      [InlineKeyboardButton(text="📦 شراء جلسات", callback_data="buy_sessions_zip", style="primary"), InlineKeyboardButton(text="📨 SMS & Services", callback_data="sms_menu", style="primary")],
      [InlineKeyboardButton(text="💳 شحن رصيد", callback_data="charge_menu", style="primary"), InlineKeyboardButton(text="🛍 شراء حسابات جاهز 2", callback_data="shark_buy_menu", style="success")],
      [InlineKeyboardButton(text="📢 قناة التفعيلات", url=ACTIVATIONS_CHANNEL_URL, style="success"), InlineKeyboardButton(text="📢 قناة التحديثات", url=UPDATES_CHANNEL_URL, style="primary")],
      [InlineKeyboardButton(text="⚖️ شروط الاستخدام", callback_data="settings_menu", style="primary"), InlineKeyboardButton(text="📞 تواصل معنا", callback_data="contact_us", style="primary")],
  ]
  if is_admin(uid):
    kb.insert(0, [InlineKeyboardButton(text="👑 لوحة الإدارة", callback_data="admin_panel", style="danger")])
  return InlineKeyboardMarkup(inline_keyboard=kb)


def back_kb(callback="main_menu"):
  return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 عودة", callback_data=callback, style="primary")]])


async def deliver_start_screen(uid: int, uname: str = "", full_name: str = "", start_payload: str = "", reply_func=None, edit_msg: Message | None = None):
  existing_user = await db_fetchone("SELECT user_id FROM users WHERE user_id=$1", (uid,))
  now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  await db_execute(
      "INSERT INTO users (user_id, username, full_name, created_at, last_active) VALUES ($1, $2, $3, $4, $4) "
      "ON CONFLICT (user_id) DO UPDATE SET username = EXCLUDED.username, "
      "full_name = COALESCE(NULLIF(EXCLUDED.full_name, ''), users.full_name), "
      "created_at = COALESCE(users.created_at, EXCLUDED.created_at), "
      "last_active = EXCLUDED.last_active",
      (uid, uname, full_name, now_str),
  )
  if not existing_user:
    await send_audit_log(uid, "مستخدم جديد", "📥 انضم المستخدم إلى البوت لأول مرة.")
  row = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,))
  balance = row[0] if row else 0.0
  text = f"👋 مرحباً بك في البوت 🚀\n\n🆔 أيدي حسابك:   <code>{uid}</code>\n💰 رصيدك الحالي:   <b>{balance:.2f}$</b>\n\n🔻 للتحكم بالأزرار الخاصة بالبوت من الأسفل:  "
  if edit_msg:
    await safe_edit_or_send(edit_msg, text=text, parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))
  elif reply_func:
    await reply_func(text, parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))
  else:
    await bot.send_message(uid, text, parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))


@router.callback_query(F.data == "verify_force_sub")
async def verify_force_sub_cb(c: CallbackQuery, state: FSMContext):
  uid, uname, fname = c.from_user.id, c.from_user.username or "", c.from_user.full_name or ""
  is_sub, missing = await check_user_subscribed_all(uid)
  if not is_sub:
    await c.answer("⚠️ لم يتم رصد اشتراكك في القناتين بعد! تأكد من الانضمام إلى @hattap2024 و @numberhattab.", show_alert=True)
    if c.message:
      await send_force_sub_prompt(c.message, missing)
    return
  await state.clear()
  await c.answer("✅ تم التحقق من اشتراكك! جاري تشغيل البوت...", show_alert=False)
  await send_audit_log(uid, "تأكيد الاشتراك الإجباري ✅", "✅ اشترك المستخدم في القناتين (@hattap2024 و @numberhattab) وتم إرسال /start تلقائياً.")
  await deliver_start_screen(uid=uid, uname=uname, full_name=fname, start_payload="", edit_msg=c.message)


@router.callback_query(F.data == "noop")
async def noop_cb(c: CallbackQuery):
  await c.answer()


@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
  await state.clear()
  await msg.answer("كونا كۇنۇپكىلار ئۆچۈرۈلدى.", reply_markup=ReplyKeyboardRemove())
  args = msg.text.split()
  await deliver_start_screen(uid=msg.from_user.id, uname=msg.from_user.username or "", full_name=msg.from_user.full_name or "", start_payload=(args[1] if len(args) > 1 else ""), reply_func=msg.answer)


@router.callback_query(F.data == "main_menu")
async def main_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  uid = c.from_user.id
  row = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,))
  balance = row[0] if row else 0.0
  await safe_edit_or_send(c.message, text=f"👋 مرحباً بك في البوت 🚀\n\n🆔 أيدي حسابك:    <code>{uid}</code>\n💰 رصيدك الحالي:    <b>{balance:.2f}$</b>\n\n🔻 للتحكم بالأزرار الخاصة بالبوت من الأسفل:   ", parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))


@router.callback_query(F.data == "sms_menu")
async def sms_menu_placeholder(c: CallbackQuery):
  await c.answer("⏳ قريباً سيتم إضافة خدمات هذا القسم.", show_alert=True)


@router.callback_query(F.data == "shark_buy_menu")
async def customer_shark_buy_menu(c: CallbackQuery):
  kb = InlineKeyboardMarkup(
      inline_keyboard=[
          [InlineKeyboardButton(text="مصدر اول ارقام تلجرام", callback_data="src1_preview", style="success")],
          [InlineKeyboardButton(text="مصدر ثاني متوفر ارقام", callback_data="src2_menu", style="primary")],
          [InlineKeyboardButton(text=SOURCE_3_LABEL, callback_data="src3_menu", style="success")],
          [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu")],
      ]
  )
  await safe_edit_or_send(c.message, text="🛍 <b>شراء حسابات جاهز 2</b>\n\nاختر القسم المطلوب:", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "src1_preview")
async def customer_source1_preview(c: CallbackQuery):
  if not await is_source1_enabled():
    return await c.answer(f"⏳ {SOURCE_1_LABEL} غير متاح حالياً.", show_alert=True)
  items = await get_customer_source1_preview_items()
  if not items:
    return await safe_edit_or_send(c.message, text=f"🛍 <b>{SOURCE_1_LABEL} — الدول والأسعار المتاحة</b>\n\nلا توجد دول محددة للبيع حالياً.", parse_mode=ParseMode.HTML, reply_markup=back_kb("shark_buy_menu"))
  kb_rows, current_row = [], []
  for row in items:
    code = row["country_code"]
    retail = _format_decimal_2(row["retail_price"])
    current_row.append(InlineKeyboardButton(text=f"{format_country_display_ar(code)} | {f'{retail:.2f}$' if retail is not None else '—'}", callback_data=f"src1_buy:{code}", style="success"))
    if len(current_row) == 2:
      kb_rows.append(current_row)
      current_row = []
  if current_row:
    kb_rows.append(current_row)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="shark_buy_menu")])
  await safe_edit_or_send(c.message, text=f"🛍 <b>{SOURCE_1_LABEL} — اختر الدولة للشراء</b>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("src1_buy:"))
async def customer_source1_buy(c: CallbackQuery):
  if not await is_source1_enabled():
    return await c.answer(f"⏳ {SOURCE_1_LABEL} غير متاح حالياً.", show_alert=True)
  country_code = c.data.split(":", 1)[1].strip().upper()
  item = await get_source1_country_item(country_code)
  if not item:
    return await c.answer("❌ هذه الدولة غير متاحة للشراء حالياً.", show_alert=True)
  price = _format_decimal_2(item.get("retail_price"))
  if price is None or price <= Decimal("0.00"):
    return await c.answer("❌ سعر هذه الدولة غير محدد.", show_alert=True)
  uid = c.from_user.id
  bal_row = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,))
  current_bal = _format_decimal_2(bal_row["balance"]) if bal_row else Decimal("0.00")
  if current_bal is None or current_bal < price:
    return await c.answer(f"❌ رصيدك غير كافٍ. السعر المطلوب: {price:.2f}$", show_alert=True)
  await db_execute("UPDATE users SET balance = balance - $1 WHERE user_id=$2", (float(price), uid))
  ok, phone, hash_code, err = await request_source1_number(country_code, server=1)
  if not ok:
    await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (float(price), uid))
    try:
      await c.answer(f"❌ تعذر إتمام الشراء: {err}\nتم إرجاع الرصيد إلى حسابك.", show_alert=True)
    except Exception:
      if c.message:
        await c.message.answer(f"❌ تعذر إتمام الشراء: {err}\nتم إرجاع الرصيد إلى حسابك.")
    return
  await notify_balance_change(uid, -float(price), f"شراء رقم ({SOURCE_1_LABEL} - {country_code})")
  order_id = await create_source1_order(uid, country_code, phone, hash_code, price)
  country_label = format_country_display_ar(country_code)
  await send_audit_log(uid, "شراء رقم من مصدر اول 🛍", f"🌍 الدولة: <b>{country_label}</b>\n📞 الرقم: <code>{phone}</code>\n🔖 رقم الطلب: <code>{order_id}</code>\n💰 السعر المخصوم: <b>{price:.2f}$</b>")
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📋 نسخ الرقم", copy_text=CopyTextButton(text=phone), style="primary")], [InlineKeyboardButton(text="🔑 جلب الكود", callback_data=f"src1_code:{order_id}", style="success"), InlineKeyboardButton(text="↩️ إلغاء واسترجاع الرصيد", callback_data=f"src1_refund:{order_id}", style="danger")], [InlineKeyboardButton(text="🔙 عودة", callback_data="src1_preview")]])
  await safe_edit_or_send(c.message, text=f"✅ <b>تم حجز الرقم بنجاح ({SOURCE_1_LABEL})!</b>\n\n🌍 الدولة: <b>{country_label}</b>\n📞 الرقم: <code>{phone}</code>\n💰 السعر: <b>{price:.2f}$</b>\n🔖 رقم الطلب: <code>{order_id}</code>\n\nاطلب كود التفعيل في التطبيق ثم اضغط على <b>«🔑 جلب الكود»</b>.", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("src1_code:"))
async def customer_source1_get_code(c: CallbackQuery):
  try:
    order_id = int(c.data.split(":", 1)[1])
  except ValueError:
    return await c.answer("❌ رقم الطلب غير صالح.", show_alert=True)
  order = await get_source1_order(order_id)
  if not order or int(order["user_id"]) != c.from_user.id:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  if order["status"] == "refunded":
    return await c.answer("↩️ تم إلغاء هذا الطلب واسترجاع رصيده مسبقاً.", show_alert=True)
  country_label, phone, price = format_country_display_ar(order["country_code"]), order["phone"], (_format_decimal_2(order["price"]) or Decimal("0.00"))
  if order["status"] == "completed" and order["otp_code"]:
    code = order["otp_code"]
  else:
    ok, code, err = await request_source1_code(order["hash_code"])
    if not ok:
      return await c.answer(f"⏳ {err}", show_alert=True)
    await db_execute("UPDATE provider_source_orders SET status = 'completed', otp_code = $1 WHERE id = $2", (code, order_id))
    try:
      await db_execute("INSERT INTO orders (user_id, phone, price, date) VALUES ($1, $2, $3, $4)", (c.from_user.id, phone.lstrip("+"), float(price), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    except Exception:
      pass
    await send_audit_log(c.from_user.id, "استلام كود مصدر اول ✅", f"🔖 رقم الطلب: <code>{order_id}</code>\n🌍 الدولة: <b>{country_label}</b>\n📞 الرقم: <code>{phone}</code>\n🔢 الكود: <code>{code}</code>\n💰 السعر: <b>{price:.2f}$</b>")
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📋 نسخ الكود", copy_text=CopyTextButton(text=code), style="success")], [InlineKeyboardButton(text="🔄 تحديث الكود", callback_data=f"src1_code:{order_id}", style="primary"), InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu")]])
  await safe_edit_or_send(c.message, text=f"✅ <b>تم استلام رمز التحقق ({SOURCE_1_LABEL})!</b>\n\n🌍 الدولة: <b>{country_label}</b>\n📞 الرقم: <code>{phone}</code>\n🔢 رمز التحقق: <code>{code}</code>\n🔖 رقم الطلب: <code>{order_id}</code>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("src1_refund:"))
async def customer_source1_refund(c: CallbackQuery):
  try:
    order_id = int(c.data.split(":", 1)[1])
  except ValueError:
    return await c.answer("❌ رقم الطلب غير صالح.", show_alert=True)
  order = await get_source1_order(order_id)
  if not order or int(order["user_id"]) != c.from_user.id:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  if order["status"] == "completed":
    return await c.answer("✅ تم استلام الكود لهذا الطلب مسبقاً ولا يمكن استرجاعه.", show_alert=True)
  if order["status"] == "refunded":
    return await c.answer("↩️ تم استرجاع رصيد هذا الطلب مسبقاً.", show_alert=True)
  price = _format_decimal_2(order["price"]) or Decimal("0.00")
  await db_execute("UPDATE provider_source_orders SET status = 'refunded' WHERE id = $1", (order_id,))
  if price > Decimal("0.00"):
    await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id = $2", (float(price), c.from_user.id))
    await notify_balance_change(c.from_user.id, float(price), f"استرجاع طلب مصدر أول #{order_id}")
  await send_audit_log(c.from_user.id, "استرجاع رصيد طلب مصدر اول ↩️", f"🔖 رقم الطلب: <code>{order_id}</code>\n📞 الرقم: <code>{order['phone']}</code>\n💵 المبلغ المسترجع: <b>+{price:.2f}$</b>")
  await safe_edit_or_send(c.message, text=f"↩️ <b>تم إلغاء الطلب وإرجاع الرصيد</b>\n\n🔖 رقم الطلب: <code>{order_id}</code>\n💰 المبلغ المسترجع: <b>+{price:.2f}$</b>", parse_mode=ParseMode.HTML, reply_markup=back_kb("src1_preview"))# ====== Source 2: Customer Handlers (متجر الأرقام) ======
@router.callback_query(F.data == "src2_menu")
async def customer_source2_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  enabled = await is_source2_enabled()
  st_line = "🟢 الحالة: متاح للشراء" if enabled else "🔴 الحالة: متوقف مؤقتاً (يمكنك متابعة طلباتك السابقة)"
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text=("🛒 متجر الأرقام (شراء رقم)" if enabled else "⏸️ متجر الأرقام متوقف مؤقتاً"), callback_data="src2_buy_start", style=("success" if enabled else "danger"))],
      [InlineKeyboardButton(text="📋 طلباتي السابقة", callback_data="src2_orders_list", style="primary")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="shark_buy_menu")],
  ])
  await safe_edit_or_send(c.message, text=f"🛍 <b>{SOURCE_2_LABEL} — متجر الأرقام</b>\n\n{st_line}", parse_mode=ParseMode.HTML, reply_markup=kb)


async def _render_source2_services_page(message: Message, page: int = 0):
  services = await get_source2_customer_services()
  if not services:
    return await safe_edit_or_send(message, text="⚠️ لا توجد خدمات متاحة حالياً في متجر الأرقام.", parse_mode=ParseMode.HTML, reply_markup=back_kb("src2_menu"))
  per_page = 16
  total_pages = max(1, (len(services) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  chunk = services[page * per_page : (page + 1) * per_page]
  kb_rows, row_buf = [], []
  for svc in chunk:
    lbl = _format_src2_service_label(svc["service_code"], svc["service_name"], svc.get("service_emoji", ""), show_code=False)
    cnt = svc.get("active_count", 0)
    row_buf.append(InlineKeyboardButton(text=(f"{lbl} ({cnt})" if cnt > 0 else lbl)[:28], callback_data=f"src2_s:{svc['hash']}", style="primary"))
    if len(row_buf) == 2:
      kb_rows.append(row_buf)
      row_buf = []
  if row_buf:
    kb_rows.append(row_buf)
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"src2_sp:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"src2_sp:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔍 بحث عن خدمة", callback_data="src2_search_svc", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="src2_menu")])
  await safe_edit_or_send(message, text=f"🛍 <b>{SOURCE_2_LABEL} — متجر الأرقام</b>\n📱 اختر التطبيق / الخدمة المطلوبة (صفحة {page + 1}/{total_pages}):", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "src2_buy_start")
async def customer_source2_buy_start(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً عن استقبال طلبات جديدة.", show_alert=True)
  ok, err_txt = await ensure_source2_catalog_populated()
  if not ok:
    await _notify_admins_src2_error("مزامنة الكتالوج للعميل", "SYNC_ERROR", err_txt)
    return await c.answer("⚠️ تعذر تحميل الخدمات حالياً، يرجى المحاولة لاحقاً.", show_alert=True)
  await _render_source2_services_page(c.message, page=0)


@router.callback_query(F.data.startswith("src2_sp:"))
async def customer_source2_services_page(c: CallbackQuery):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  try:
    page = int(c.data.split(":", 1)[1])
  except ValueError:
    page = 0
  await _render_source2_services_page(c.message, page=page)


@router.callback_query(F.data == "src2_search_svc")
async def customer_source2_search_service_start(c: CallbackQuery, state: FSMContext):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  await state.set_state(Source2SearchStates.waiting_for_service_query)
  await safe_edit_or_send(c.message, text="🔍 <b>البحث عن خدمة</b>\n\nأرسل اسم التطبيق أو رمزه (مثال: <code>تيليجرام</code> أو <code>whatsapp</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb("src2_buy_start"))


@router.message(Source2SearchStates.waiting_for_service_query)
async def customer_source2_search_service_process(msg: Message, state: FSMContext):
  q = (msg.text or "").strip().lower()
  await state.clear()
  services = await get_source2_customer_services()
  matches = [s for s in services if q and (q in s["service_code"].lower() or q in s["service_name"].lower() or q in _format_src2_service_label(s["service_code"], s["service_name"], s.get("service_emoji", ""), show_code=True).lower())]
  if not matches:
    return await msg.reply(f"❌ لم يتم العثور على خدمة مطابقة لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb("src2_buy_start"))
  kb_rows, row_buf = [], []
  for svc in matches[:20]:
    lbl = _format_src2_service_label(svc["service_code"], svc["service_name"], svc.get("service_emoji", ""), show_code=False)
    cnt = svc.get("active_count", 0)
    row_buf.append(InlineKeyboardButton(text=(f"{lbl} ({cnt})" if cnt > 0 else lbl)[:28], callback_data=f"src2_s:{svc['hash']}", style="primary"))
    if len(row_buf) == 2:
      kb_rows.append(row_buf)
      row_buf = []
  if row_buf:
    kb_rows.append(row_buf)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للخدمات", callback_data="src2_buy_start")])
  await msg.reply(f"🔍 نتائج البحث عن <b>{html.escape(q)}</b>:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


async def _render_source2_countries_page(message: Message, svc_code: str, svc_name: str, svc_emoji: str, svc_hash: str, page: int = 0):
  items = await get_source2_customer_countries_for_service(svc_code)
  svc_lbl = _format_src2_service_label(svc_code, svc_name, svc_emoji, show_code=False)
  if not items:
    return await safe_edit_or_send(message, text=f"⚠️ لا توجد دول متاحة لـ <b>{html.escape(svc_lbl)}</b> حالياً.", parse_mode=ParseMode.HTML, reply_markup=back_kb("src2_buy_start"))
  per_page = 16
  total_pages = max(1, (len(items) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  chunk = items[page * per_page : (page + 1) * per_page]
  kb_rows, row_buf = [], []
  for it in chunk:
    c_lbl = _format_src2_country_label(it["country_code"], it["country_name"], it.get("country_flag", ""), include_code=False)
    p_dec = _format_decimal_2(it["retail_price"]) or Decimal("0.00")
    row_buf.append(InlineKeyboardButton(text=f"{c_lbl[:22]} | {p_dec:.2f}$", callback_data=f"src2_p:{it['id']}", style="success"))
    if len(row_buf) == 2:
      kb_rows.append(row_buf)
      row_buf = []
  if row_buf:
    kb_rows.append(row_buf)
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"src2_cp:{svc_hash}:{page - 1}", style="primary"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"src2_cp:{svc_hash}:{page + 1}", style="primary"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔍 بحث عن دولة", callback_data=f"src2_search_cty:{svc_hash}", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للخدمات", callback_data="src2_buy_start")])
  await safe_edit_or_send(message, text=f"🛍 الخدمة: <b>{html.escape(svc_lbl)}</b>\n🌍 <b>اختر الدولة</b> (مرتبة من الأقل سعراً — صفحة {page + 1}/{total_pages}):", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("src2_s:"))
async def customer_source2_select_service(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  svc_hash = c.data.split(":", 1)[1]
  res = await resolve_source2_service_by_hash(svc_hash)
  if not res:
    return await c.answer("⚠️ الخدمة غير متاحة حالياً.", show_alert=True)
  await _render_source2_countries_page(c.message, res[0], res[1], res[2], svc_hash, page=0)


@router.callback_query(F.data.startswith("src2_cp:"))
async def customer_source2_countries_page(c: CallbackQuery):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  parts = c.data.split(":")
  if len(parts) < 3:
    return
  svc_hash = parts[1]
  try:
    page = int(parts[2])
  except ValueError:
    page = 0
  res = await resolve_source2_service_by_hash(svc_hash)
  if not res:
    return await c.answer("⚠️ الخدمة غير متاحة حالياً.", show_alert=True)
  await _render_source2_countries_page(c.message, res[0], res[1], res[2], svc_hash, page=page)


@router.callback_query(F.data.startswith("src2_search_cty:"))
async def customer_source2_search_country_start(c: CallbackQuery, state: FSMContext):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  svc_hash = c.data.split(":", 1)[1]
  await state.update_data(src2_search_svc_hash=svc_hash)
  await state.set_state(Source2SearchStates.waiting_for_country_query)
  await safe_edit_or_send(c.message, text="🔍 <b>البحث عن دولة</b>\n\nأرسل اسم الدولة أو رمزها (مثال: <code>مصر</code> أو <code>روسيا</code> أو <code>US</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb(f"src2_s:{svc_hash}"))


@router.message(Source2SearchStates.waiting_for_country_query)
async def customer_source2_search_country_process(msg: Message, state: FSMContext):
  data = await state.get_data()
  svc_hash = data.get("src2_search_svc_hash", "")
  await state.clear()
  res = await resolve_source2_service_by_hash(svc_hash)
  if not res:
    return await msg.reply("⚠️ تعذر تحديد الخدمة.", reply_markup=back_kb("src2_buy_start"))
  q = (msg.text or "").strip().lower()
  items = await get_source2_customer_countries_for_service(res[0])
  matches = [it for it in items if q and (q in it["country_code"].lower() or q in it["country_name"].lower() or q in _format_src2_country_label(it["country_code"], it["country_name"], it.get("country_flag", ""), include_code=True).lower())]
  if not matches:
    return await msg.reply(f"❌ لم يتم العثور على دولة مطابقة لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb(f"src2_s:{svc_hash}"))
  kb_rows, row_buf = [], []
  for it in matches[:20]:
    c_lbl = _format_src2_country_label(it["country_code"], it["country_name"], it.get("country_flag", ""), include_code=False)
    p_dec = _format_decimal_2(it["retail_price"]) or Decimal("0.00")
    row_buf.append(InlineKeyboardButton(text=f"{c_lbl[:22]} | {p_dec:.2f}$", callback_data=f"src2_p:{it['id']}", style="success"))
    if len(row_buf) == 2:
      kb_rows.append(row_buf)
      row_buf = []
  if row_buf:
    kb_rows.append(row_buf)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للدول", callback_data=f"src2_s:{svc_hash}")])
  await msg.reply(f"🔍 نتائج البحث في <b>{html.escape(_format_src2_service_label(res[0], res[1], res[2]))}</b>:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("src2_p:"))
async def customer_source2_product_preview(c: CallbackQuery):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  try:
    prod_id = int(c.data.split(":", 1)[1])
  except ValueError:
    return await c.answer("❌ منتج غير صالح.", show_alert=True)
  prod = await get_source2_product_by_id(prod_id)
  if not prod or prod["is_paused"] or prod["is_hidden"]:
    return await c.answer("⚠️ هذا المنتج غير متاح حالياً.", show_alert=True)
  uid = c.from_user.id
  bal_row = await db_fetchone("SELECT balance FROM users WHERE user_id = $1", (uid,))
  user_bal = _format_decimal_2(bal_row["balance"]) if bal_row else Decimal("0.00")
  retail_price = _format_decimal_2(prod["retail_price"]) or Decimal("0.00")
  order_ref = f"s2_{uid}_{uuid.uuid4().hex[:12]}"
  await db_execute("INSERT INTO tartuosi_s2_confirm_tokens (order_ref, user_id, product_id, created_at) VALUES ($1, $2, $3, NOW()::TEXT)", (order_ref, uid, prod_id))
  svc_lbl = _format_src2_service_label(prod["service_code"], prod.get("service_name") or "", prod.get("service_emoji") or "")
  cty_lbl = _format_src2_country_label(prod["country_code"], prod.get("country_name") or "", prod.get("country_flag") or "", include_code=True)
  stock_txt = f"📦 المتوفر: <b>{prod['stock_count']}</b>\n" if prod.get("stock_count") is not None else ""
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"✅ تأكيد الشراء ({retail_price:.2f}$)", callback_data=f"src2_cf:{order_ref}", style="success")], [InlineKeyboardButton(text="❌ إلغاء / عودة", callback_data=f"src2_s:{_short_hash(prod['service_code'])}", style="danger")]])
  await safe_edit_or_send(c.message, text=f"🛒 <b>تأكيد تفاصيل الشراء ({SOURCE_2_LABEL})</b>\n\n🛍 الخدمة: <b>{html.escape(svc_lbl)}</b>\n🌍 الدولة: <b>{html.escape(cty_lbl)}</b>\n{stock_txt}💰 السعر: <b>{retail_price:.2f}$</b>\n💳 رصيدك الحالي: <b>{user_bal:.2f}$</b>\n\nاضغط على <b>«✅ تأكيد الشراء»</b> لإصدار الرقم فوراً.", parse_mode=ParseMode.HTML, reply_markup=kb)


def _source2_order_card_content(order: Dict[str, Any], is_admin_view: bool = False) -> Tuple[str, InlineKeyboardMarkup]:
  oid = order["id"]
  svc_lbl = _format_src2_service_label(order["service_code"], order.get("service_name") or "", show_code=is_admin_view)
  cty_lbl = _format_src2_country_label(order["country_code"], order.get("country_name") or "", include_code=True)
  retail, base_p, profit_p = (_format_decimal_2(order["retail_price"]) or Decimal("0.00")), (_format_decimal_4(order["base_price"]) or Decimal("0.0000")), (_format_decimal_4(order["profit"]) or Decimal("0.0000"))
  phone, otp, status_ar = order["phone"] or "—", order["otp_code"], _format_src2_status_ar(order["status"])
  lines = [f"🧾 <b>تفاصيل الطلب #{oid} ({SOURCE_2_LABEL})</b>", "", f"🛍 الخدمة: <b>{html.escape(svc_lbl)}</b>", f"🌍 الدولة: <b>{html.escape(cty_lbl)}</b>", f"📞 الرقم: <code>{html.escape(phone)}</code>", f"💰 السعر: <b>{retail:.2f}$</b>"]
  if is_admin_view:
    lines.extend([f"👤 العميل: <code>{order['user_id']}</code>", f"💵 السعر الأصلي: <b>{base_p:.4f}$</b> | الربح: <b>{profit_p:.4f}$</b>"])
    if order.get("api_order_id"):
      lines.append(f"🆔 رقم طلب API: <code>{html.escape(str(order['api_order_id']))}</code>")
    lines.append(f"🔖 المرجع: <code>{html.escape(str(order['order_ref']))}</code>")
  lines.append(f"📌 الحالة: <b>{status_ar}</b>")
  if otp:
    lines.append(f"🔢 رمز التحقق: <code>{html.escape(otp)}</code>")
  elif order["status"] == "waiting_code":
    lines.extend(["", "⏳ <b>بانتظار وصول رمز التحقق...</b>"])
  kb_rows = []
  if phone and phone != "—":
    kb_rows.append([InlineKeyboardButton(text="📋 نسخ الرقم", copy_text=CopyTextButton(text=phone), style="primary")])
  if otp:
    kb_rows.append([InlineKeyboardButton(text="📋 نسخ الكود", copy_text=CopyTextButton(text=otp), style="success")])
  if is_admin_view:
    ar = [InlineKeyboardButton(text="🔄 تحديث الحالة", callback_data=f"adm_src2_ost:{oid}", style="primary")]
    if order["status"] == "waiting_code" and not otp and order.get("can_cancel", True):
      ar.append(InlineKeyboardButton(text="❌ إلغاء الطلب", callback_data=f"adm_src2_ocn:{oid}", style="danger"))
    kb_rows.extend([ar, [InlineKeyboardButton(text="🔙 عودة للطلبات", callback_data="adm_src2_orders")]])
  else:
    ar = []
    if order["status"] in ("waiting_code", "pending", "completed"):
      ar.append(InlineKeyboardButton(text="🔄 تحديث الحالة", callback_data=f"src2_st:{oid}", style="success"))
    if order["status"] == "waiting_code" and not otp and order.get("can_cancel", True):
      ar.append(InlineKeyboardButton(text="❌ إلغاء الطلب", callback_data=f"src2_cn:{oid}", style="danger"))
    if ar:
      kb_rows.append(ar)
    kb_rows.append([InlineKeyboardButton(text="📋 طلباتي", callback_data="src2_orders_list"), InlineKeyboardButton(text="🔙 عودة", callback_data="src2_menu")])
  return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows)


@router.callback_query(F.data.startswith("src2_cf:"))
async def customer_source2_confirm_buy(c: CallbackQuery):
  if not await is_source2_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً عن استقبال طلبات جديدة.", show_alert=True)
  order_ref, uid = c.data.split(":", 1)[1].strip(), c.from_user.id
  ex = await db_fetchone("SELECT * FROM tartuosi_s2_orders WHERE order_ref = $1", (order_ref,))
  if ex:
    od = dict(ex)
    if od["user_id"] != uid:
      return await c.answer("❌ غير مسموح.", show_alert=True)
    t, m = _source2_order_card_content(od, is_admin_view=False)
    return await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)
  tok = await db_fetchone("SELECT user_id, product_id FROM tartuosi_s2_confirm_tokens WHERE order_ref = $1", (order_ref,))
  if not tok or int(tok["user_id"]) != uid:
    return await c.answer("⚠️ انتهت صلاحية جلسة التأكيد، يرجى المحاولة من جديد.", show_alert=True)
  prod = await get_source2_product_by_id(int(tok["product_id"]))
  if not prod or prod["is_paused"] or prod["is_hidden"]:
    return await c.answer("⚠️ هذا المنتج غير متاح حالياً.", show_alert=True)
  retail_price = Decimal(str(prod["retail_price"])).quantize(Decimal("0.01"))
  base_price = Decimal(str(prod["base_price"])).quantize(Decimal("0.0001"))
  bal_check = await db_fetchone("SELECT balance FROM users WHERE user_id = $1", (uid,))
  cur_bal = _format_decimal_2(bal_check["balance"]) if bal_check else Decimal("0.00")
  if cur_bal is None or cur_bal < retail_price:
    return await c.answer(f"❌ رصيدك غير كافٍ. المطلوب: {retail_price:.2f}$", show_alert=True)
  ok_bal, api_bal, _, _, bal_ec, bal_em = await tartuosi_get_balance()
  if not ok_bal:
    await _notify_admins_src2_error("فحص رصيد API قبل الشراء", bal_ec, bal_em)
    return await c.answer(("لايتوفر الآن سيتم قريبا ان شاء الله" if bal_ec == "NO_BALANCE" else _tartuosi_customer_error_text(bal_ec)), show_alert=True)
  if api_bal is not None and api_bal < base_price:
    await _notify_admins_src2_error("رصيد API غير كافٍ قبل الشراء", "NO_BALANCE", f"رصيد API: {api_bal}$ < المطلوب: {base_price}$")
    return await c.answer("لايتوفر الآن سيتم قريبا ان شاء الله", show_alert=True)
  conn, fp = await _acquire_conn()
  local_oid: Optional[int] = None
  try:
    async with conn.transaction():
      dup = await conn.fetchrow("SELECT * FROM tartuosi_s2_orders WHERE order_ref = $1", order_ref)
      if dup:
        t, m = _source2_order_card_content(dict(dup), is_admin_view=False)
        return await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)
      cfg = await conn.fetchrow("SELECT is_enabled FROM tartuosi_s2_config WHERE id = 1")
      if cfg and not cfg["is_enabled"]:
        return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
      ur = await conn.fetchrow("SELECT balance FROM users WHERE user_id = $1 FOR UPDATE", uid)
      lb = _format_decimal_2(ur["balance"]) if ur else Decimal("0.00")
      if lb is None or lb < retail_price:
        return await c.answer(f"❌ رصيدك غير كافٍ. المطلوب: {retail_price:.2f}$", show_alert=True)
      await conn.execute("UPDATE users SET balance = balance - $1 WHERE user_id = $2", float(retail_price), uid)
      ins = await conn.fetchrow("INSERT INTO tartuosi_s2_orders (user_id, order_ref, service_code, service_name, country_code, country_name, base_price, retail_price, profit, status, can_cancel, charge_status, refund_status, created_at, updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,0,'pending',TRUE,'reserved','none',NOW()::TEXT,NOW()::TEXT) RETURNING id", uid, order_ref, prod["service_code"], prod["service_name"], prod["country_code"], prod["country_name"], base_price, retail_price)
      local_oid = int(ins["id"])
  finally:
    await _release_conn(conn, fp)
  if local_oid is None:
    return
  ok_buy, buy_data, buy_ec, buy_em = await tartuosi_buy_number(prod["service_code"], prod["country_code"], order_ref)
  conn2, fp2 = await _acquire_conn()
  final_od: Optional[Dict[str, Any]] = None
  try:
    async with conn2.transaction():
      ord_r = await conn2.fetchrow("SELECT * FROM tartuosi_s2_orders WHERE id = $1 FOR UPDATE", local_oid)
      if ok_buy and ord_r and ord_r["charge_status"] == "reserved":
        ab = buy_data.get("price") or base_price
        pv = (retail_price - ab).quantize(Decimal("0.0001"))
        ccv = buy_data["can_cancel"] if buy_data.get("can_cancel") is not None else True
        ur2 = await conn2.fetchrow("UPDATE tartuosi_s2_orders SET api_order_id=$1, phone=$2, base_price=$3, profit=$4, status='waiting_code', can_cancel=$5, charge_status='charged', updated_at=NOW()::TEXT WHERE id=$6 AND charge_status='reserved' RETURNING *", buy_data["api_order_id"], buy_data["phone"], ab, pv, ccv, local_oid)
        final_od = dict(ur2) if ur2 else None
      elif not ok_buy and ord_r and ord_r["refund_status"] == "none":
        await conn2.execute("UPDATE tartuosi_s2_orders SET status='failed', charge_status='failed', refund_status='refunded', profit=0, api_error=$1, updated_at=NOW()::TEXT WHERE id=$2 AND refund_status='none'", f"{buy_ec}: {buy_em}"[:500], local_oid)
        await conn2.execute("UPDATE users SET balance = balance + $1 WHERE user_id = $2", float(retail_price), uid)
  finally:
    await _release_conn(conn2, fp2)
  if not ok_buy:
    await _notify_admins_src2_error(f"فشل شراء طلب #{local_oid} للمستخدم {uid}", buy_ec, buy_em)
    await send_audit_log(uid, "فشل شراء رقم من مصدر ثاني واسترجاع الرصيد ↩️", f"📱 الخدمة: <b>{html.escape(prod['service_code'])}</b>\n🌍 الدولة: <b>{html.escape(prod['country_code'])}</b>\n💵 المبلغ المسترجع: <b>+{retail_price:.2f}$</b>")
    try:
      await c.answer(_tartuosi_customer_error_text(buy_ec), show_alert=True)
    except Exception:
      if c.message:
        await c.message.answer(_tartuosi_customer_error_text(buy_ec))
    return
  if final_od:
    await notify_balance_change(uid, -float(retail_price), f"شراء رقم ({SOURCE_2_LABEL} - {prod['service_code']})")
    await send_audit_log(uid, "شراء رقم من مصدر ثاني 🛍", f"🔖 رقم الطلب: <code>{final_od['id']}</code>\n📱 الخدمة: <b>{html.escape(final_od['service_code'])}</b>\n🌍 الدولة: <b>{html.escape(final_od['country_code'])}</b>\n📞 الرقم: <code>{html.escape(final_od['phone'] or '')}</code>\n💰 السعر المخصوم: <b>{retail_price:.2f}$</b>")
    t, m = _source2_order_card_content(final_od, is_admin_view=False)
    await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


async def _refresh_source2_order_state(order_id: int) -> Tuple[bool, Optional[Dict[str, Any]], str, str]:
  async with _get_src2_order_lock(order_id):
    order = await get_source2_order_by_id(order_id)
    if not order:
      return False, None, "NOT_FOUND", "الطلب غير موجود."
    if not order.get("api_order_id") or order["status"] in ("cancelled", "failed") or (order["status"] == "completed" and order.get("otp_code")):
      return True, order, "", ""
    ok, api_data, ec, em = await tartuosi_get_order(str(order["api_order_id"]))
    if not ok:
      return False, order, ec, em
    new_otp = api_data.get("otp_code") or order.get("otp_code")
    api_st = (api_data.get("status") or "").lower()
    ccv = api_data["can_cancel"] if api_data.get("can_cancel") is not None else order.get("can_cancel", True)
    nc, nr, uo = False, False, order
    conn, fp = await _acquire_conn()
    try:
      async with conn.transaction():
        lk = await conn.fetchrow("SELECT * FROM tartuosi_s2_orders WHERE id=$1 FOR UPDATE", order_id)
        if not lk:
          return False, None, "NOT_FOUND", "الطلب غير موجود."
        if new_otp:
          ru = await conn.fetchrow("UPDATE tartuosi_s2_orders SET status='completed', otp_code=$1, can_cancel=FALSE, updated_at=NOW()::TEXT WHERE id=$2 RETURNING *", new_otp, order_id)
          uo = dict(ru)
          nc = lk["status"] != "completed"
        elif api_st in ("cancelled", "canceled", "refunded", "expired", "timeout", "failed"):
          if lk["refund_status"] == "none" and lk["charge_status"] == "charged":
            ru = await conn.fetchrow("UPDATE tartuosi_s2_orders SET status='cancelled', refund_status='refunded', profit=0, can_cancel=FALSE, updated_at=NOW()::TEXT WHERE id=$1 AND refund_status='none' RETURNING *", order_id)
            if ru:
              await conn.execute("UPDATE users SET balance = balance + $1 WHERE user_id = $2", float(lk["retail_price"]), lk["user_id"])
              uo = dict(ru)
              nr = True
          else:
            uo = dict(lk)
        else:
          ru = await conn.fetchrow("UPDATE tartuosi_s2_orders SET can_cancel=$1, updated_at=NOW()::TEXT WHERE id=$2 RETURNING *", ccv, order_id)
          uo = dict(ru)
    finally:
      await _release_conn(conn, fp)
    if nc:
      rp = _format_decimal_2(uo["retail_price"]) or Decimal("0.00")
      try:
        await db_execute("INSERT INTO orders (user_id, phone, price, date) VALUES ($1, $2, $3, $4)", (uo["user_id"], (uo["phone"] or "").lstrip("+"), float(rp), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
      except Exception:
        pass
      await send_audit_log(int(uo["user_id"]), "استلام كود مصدر ثاني ✅", f"🔖 رقم الطلب: <code>{order_id}</code>\n📱 الخدمة: <b>{html.escape(uo['service_code'])}</b>\n🌍 الدولة: <b>{html.escape(uo['country_code'])}</b>\n📞 الرقم: <code>{html.escape(uo['phone'] or '')}</code>\n🔢 الكود: <code>{html.escape(new_otp or '')}</code>\n💰 السعر: <b>{rp:.2f}$</b>")
    elif nr:
      rp = _format_decimal_2(uo["retail_price"]) or Decimal("0.00")
      await notify_balance_change(int(uo["user_id"]), float(rp), f"استرجاع تلقائي طلب مصدر ثاني #{order_id}")
      await send_audit_log(int(uo["user_id"]), "إلغاء واسترجاع طلب مصدر ثاني ↩️", f"🔖 رقم الطلب: <code>{order_id}</code>\n💵 المبلغ المسترجع: <b>+{rp:.2f}$</b>")
    return True, uo, "", ""


async def _cancel_source2_order_flow(order_id: int, actor_uid: int, is_admin_actor: bool = False) -> Tuple[bool, Optional[Dict[str, Any]], str]:
  async with _get_src2_order_lock(order_id):
    order = await get_source2_order_by_id(order_id)
    if not order:
      return False, None, "الطلب غير موجود."
    if not is_admin_actor and int(order["user_id"]) != actor_uid:
      return False, order, "غير مسموح."
    if order.get("otp_code") or order["status"] == "completed":
      return False, order, "تم استلام رمز التحقق لهذا الطلب ولا يمكن إلغاؤه."
    if order["status"] in ("cancelled", "failed") or order["refund_status"] == "refunded":
      return False, order, "تم إلغاء هذا الطلب مسبقاً."
    if not order.get("can_cancel", True):
      return False, order, "المزود لا يسمح بإلغاء هذا الطلب حالياً."
    if order.get("api_order_id"):
      ok_st, st_d, _, _ = await tartuosi_get_order(str(order["api_order_id"]))
      if ok_st:
        if st_d.get("otp_code"):
          await db_execute("UPDATE tartuosi_s2_orders SET status='completed', otp_code=$1, can_cancel=FALSE, updated_at=NOW()::TEXT WHERE id=$2", (st_d["otp_code"], order_id))
          return False, await get_source2_order_by_id(order_id), "وصل رمز التحقق بالفعل ولا يمكن إلغاء الطلب."
        if st_d.get("can_cancel") is False:
          await db_execute("UPDATE tartuosi_s2_orders SET can_cancel=FALSE, updated_at=NOW()::TEXT WHERE id=$1", (order_id,))
          return False, await get_source2_order_by_id(order_id), "الإلغاء غير مسموح لهذا الطلب."
      ok_cn, _, ec, em = await tartuosi_cancel_order(str(order["api_order_id"]))
      if not ok_cn:
        await _notify_admins_src2_error(f"تعذر إلغاء الطلب #{order_id}", ec, em)
        return False, order, (_tartuosi_admin_error_text(ec, em) if is_admin_actor else "⚠️ تعذر إلغاء الطلب في الوقت الحالي، قد لا يكون مسموحاً بالإلغاء بعد.")
    ref_amt, uo = Decimal("0.00"), order
    conn, fp = await _acquire_conn()
    try:
      async with conn.transaction():
        lk = await conn.fetchrow("SELECT * FROM tartuosi_s2_orders WHERE id=$1 FOR UPDATE", order_id)
        if not lk:
          return False, None, "الطلب غير موجود."
        if lk["refund_status"] == "none" and lk["charge_status"] in ("charged", "reserved"):
          ru = await conn.fetchrow("UPDATE tartuosi_s2_orders SET status='cancelled', refund_status='refunded', profit=0, can_cancel=FALSE, updated_at=NOW()::TEXT WHERE id=$1 AND refund_status='none' RETURNING *", order_id)
          if ru:
            ref_amt = _format_decimal_2(lk["retail_price"]) or Decimal("0.00")
            await conn.execute("UPDATE users SET balance = balance + $1 WHERE user_id = $2", float(lk["retail_price"]), lk["user_id"])
            uo = dict(ru)
    finally:
      await _release_conn(conn, fp)
    if ref_amt > Decimal("0.00"):
      await notify_balance_change(int(uo["user_id"]), float(ref_amt), f"إلغاء طلب مصدر ثاني #{order_id}")
    await send_audit_log(int(uo["user_id"]), "إلغاء طلب مصدر ثاني وإرجاع الرصيد ↩️", f"🔖 رقم الطلب: <code>{order_id}</code>\n📞 الرقم: <code>{html.escape(uo.get('phone') or '')}</code>\n💵 المبلغ المسترجع: <b>+{ref_amt:.2f}$</b>")
    return True, uo, f"✅ تم إلغاء الطلب وإرجاع {ref_amt:.2f}$ إلى الرصيد."


@router.callback_query(F.data.startswith("src2_st:"))
async def customer_source2_refresh_status(c: CallbackQuery):
  try:
    oid = int(c.data.split(":", 1)[1])
  except ValueError:
    return await c.answer("❌ رقم طلب غير صالح.", show_alert=True)
  order = await get_source2_order_by_id(oid)
  if not order or int(order["user_id"]) != c.from_user.id:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  ok, updated, ec, em = await _refresh_source2_order_state(oid)
  if not ok:
    await _notify_admins_src2_error(f"فحص حالة الطلب #{oid}", ec, em)
    return await c.answer(_tartuosi_customer_error_text(ec), show_alert=True)
  if updated:
    if updated["status"] == "waiting_code" and not updated.get("otp_code"):
      await c.answer("⏳ بانتظار وصول رمز التحقق...", show_alert=False)
    elif updated.get("otp_code"):
      await c.answer("✅ تم استلام رمز التحقق!", show_alert=False)
    t, m = _source2_order_card_content(updated, is_admin_view=False)
    await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data.startswith("src2_cn:"))
async def customer_source2_cancel(c: CallbackQuery):
  try:
    oid = int(c.data.split(":", 1)[1])
  except ValueError:
    return await c.answer("❌ رقم طلب غير صالح.", show_alert=True)
  _, updated, msg_txt = await _cancel_source2_order_flow(oid, c.from_user.id, is_admin_actor=False)
  await c.answer(msg_txt, show_alert=True)
  if updated:
    t, m = _source2_order_card_content(updated, is_admin_view=False)
    await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


async def _render_source2_customer_orders_page(message: Message, user_id: int, page: int = 0):
  orders = await get_user_source2_orders(user_id)
  if not orders:
    return await safe_edit_or_send(message, text=f"📋 <b>طلباتك السابقة ({SOURCE_2_LABEL})</b>\n\nلا توجد طلبات حتى الآن.", parse_mode=ParseMode.HTML, reply_markup=back_kb("src2_menu"))
  per_page = 10
  total_pages = max(1, (len(orders) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  kb_rows = []
  for o in orders[page * per_page : (page + 1) * per_page]:
    icon = "✅" if o["status"] == "completed" else ("⏳" if o["status"] == "waiting_code" else "❌")
    sl = _format_src2_service_label(o["service_code"], o.get("service_name") or "", show_code=False)
    ret = _format_decimal_2(o["retail_price"]) or Decimal("0.00")
    kb_rows.append([InlineKeyboardButton(text=f"{icon} #{o['id']} | {sl} | {o['phone'] or o['country_code']} ({ret:.2f}$)"[:48], callback_data=f"src2_ov:{o['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"src2_op:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"src2_op:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="src2_menu")])
  await safe_edit_or_send(message, text=f"📋 <b>طلباتك السابقة ({SOURCE_2_LABEL}) — الإجمالي: {len(orders)}</b>\n📄 الصفحة {page + 1} / {total_pages}\n\nاختر طلباً لعرضه أو تحديث حالته:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "src2_orders_list")
async def customer_source2_orders_list(c: CallbackQuery):
  await _render_source2_customer_orders_page(c.message, c.from_user.id, page=0)


@router.callback_query(F.data.startswith("src2_op:"))
async def customer_source2_orders_page(c: CallbackQuery):
  try:
    page = int(c.data.split(":", 1)[1])
  except ValueError:
    page = 0
  await _render_source2_customer_orders_page(c.message, c.from_user.id, page=page)


@router.callback_query(F.data.startswith("src2_ov:"))
async def customer_source2_order_view(c: CallbackQuery):
  try:
    oid = int(c.data.split(":", 1)[1])
  except ValueError:
    return
  order = await get_source2_order_by_id(oid)
  if not order or int(order["user_id"]) != c.from_user.id:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  t, m = _source2_order_card_content(order, is_admin_view=False)
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


# ====== Source 2: Admin Handlers (إدارة المصدر الثاني) ======
@router.callback_query(F.data == "adm_src2_menu")
async def admin_source2_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  enabled = await is_source2_enabled()
  t_btn = InlineKeyboardButton(text=("🔴 إيقاف المصدر" if enabled else "🟢 تشغيل المصدر"), callback_data="adm_src2_toggle", style=("danger" if enabled else "success"))
  pc = (await db_fetchone("SELECT COUNT(*) FROM tartuosi_s2_products"))[0]
  sc = (await db_fetchone("SELECT COUNT(*) FROM tartuosi_s2_services"))[0]
  oc = (await db_fetchone("SELECT COUNT(*) FROM tartuosi_s2_orders"))[0]
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [t_btn],
      [InlineKeyboardButton(text="🔌 فحص اتصال API", callback_data="adm_src2_check", style="primary"), InlineKeyboardButton(text="💰 رصيد API", callback_data="adm_src2_balance", style="success")],
      [InlineKeyboardButton(text="🔄 مزامنة الخدمات والمنتجات", callback_data="adm_src2_sync", style="success"), InlineKeyboardButton(text=f"📋 عرض الخدمات ({sc})", callback_data="adm_src2_services", style="primary")],
      [InlineKeyboardButton(text=f"📦 المنتجات والأسعار ({pc})", callback_data="adm_src2_products", style="primary"), InlineKeyboardButton(text="📊 تعديل الأسعار %", callback_data="adm_src2_pct_menu", style="primary")],
      [InlineKeyboardButton(text=f"🧾 جميع الطلبات ({oc})", callback_data="adm_src2_orders", style="primary"), InlineKeyboardButton(text="📈 المبيعات والأرباح", callback_data="adm_src2_stats", style="success")],
      [InlineKeyboardButton(text="🌐 طلبات API المباشرة", callback_data="adm_src2_api_orders", style="primary"), InlineKeyboardButton(text="🔬 فحص رد API الخام", callback_data="adm_src2_raw", style="primary")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="admin_panel")],
  ])
  await safe_edit_or_send(c.message, text=f"⚙️ <b>إدارة المصدر الثاني ({SOURCE_2_LABEL})</b>\n\n📌 الحالة الحالية: <b>{'🟢 يعمل ومفعّل' if enabled else '🔴 متوقف مؤقتاً'}</b>\n📋 الخدمات المخزنة: <b>{sc}</b>\n📦 المنتجات المخزنة: <b>{pc}</b>\n🧾 الطلبات المسجلة: <b>{oc}</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_src2_toggle")
async def admin_source2_toggle(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ns = await set_source2_enabled(not await is_source2_enabled())
  await c.answer("🟢 تم تشغيل المصدر الثاني." if ns else "🔴 تم إيقاف المصدر الثاني.", show_alert=True)
  await admin_source2_menu(c, state)


@router.callback_query(F.data == "adm_src2_check")
async def admin_source2_check_connection(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok_me, me_d, ec, em = await tartuosi_get_me()
  ok_b, bv, curr, _, bc, bm = await tartuosi_get_balance()
  if not ok_me:
    text = f"❌ <b>فشل فحص اتصال API</b>\n\n<code>{html.escape(_tartuosi_admin_error_text(ec, em))}</code>"
  else:
    bal_line = f"<b>{bv:.4f} {html.escape(curr)}</b>" if (ok_b and bv is not None) else html.escape(_tartuosi_admin_error_text(bc, bm))
    me_dump = html.escape(json.dumps(me_d, ensure_ascii=False)[:700])
    text = f"✅ <b>اتصال API يعمل بنجاح!</b>\n\n💰 الرصيد: {bal_line}\n\n📄 بيانات الحساب:\n<code>{me_dump}</code>"
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


@router.callback_query(F.data == "adm_src2_balance")
async def admin_source2_balance(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, bv, curr, raw_d, ec, em = await tartuosi_get_balance()
  if not ok:
    text = f"⚠️ <b>تعذر جلب رصيد API</b>\n\n<code>{html.escape(_tartuosi_admin_error_text(ec, em))}</code>"
  else:
    bal_str = f"{bv:.4f}" if bv is not None else str(raw_d)
    text = f"💰 <b>رصيد API ({SOURCE_2_LABEL})</b>\n\nالرصيد المتاح: <b>{html.escape(bal_str)} {html.escape(curr)}</b>"
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


@router.callback_query(F.data == "adm_src2_sync")
async def admin_source2_sync(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, msg_txt = await sync_source2_from_api(force=True)
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 عرض المنتجات منظمة", callback_data="adm_src2_products", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src2_menu")]])
  await safe_edit_or_send(c.message, text=f"{'✅' if ok else '❌'} <b>نتيجة المزامنة:</b>\n\n{html.escape(msg_txt)}", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_src2_services")
async def admin_source2_services(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, svcs, ec, em, _ = await tartuosi_get_services()
  if not ok:
    text = f"⚠️ <b>تعذر جلب الخدمات</b>\n\n<code>{html.escape(_tartuosi_admin_error_text(ec, em))}</code>"
  elif not svcs:
    text = "📋 لا توجد خدمات مرجعة من API حالياً."
  else:
    await sync_source2_services_to_db(svcs)
    lines = [f"📋 <b>الخدمات المتوفرة في API ({len(svcs)}):</b>", ""]
    for s in svcs[:60]:
      lbl = html.escape(_format_src2_service_label(s["code"], s["name"], s.get("emoji", ""), show_code=True))
      cnt_val = s.get("count")
      cnt_txt = f" (متاح: {cnt_val})" if cnt_val is not None else ""
      lines.append(f"• {lbl}{cnt_txt}")
    text = "\n".join(lines)
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


@router.callback_query(F.data == "adm_src2_raw")
async def admin_source2_raw_inspect(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok_s, _, ecs, ems, raw_s = await tartuosi_get_services()
  ok_p, _, ecp, emp, raw_p = await tartuosi_get_products()
  s_txt = json.dumps(raw_s, ensure_ascii=False)[:1400] if ok_s else _tartuosi_admin_error_text(ecs, ems)
  p_txt = json.dumps(raw_p, ensure_ascii=False)[:1400] if ok_p else _tartuosi_admin_error_text(ecp, emp)
  text = f"🔬 <b>فحص رد API الخام</b>\n\n<b>1) /numbers/services:</b>\n<code>{html.escape(s_txt)}</code>\n\n<b>2) /numbers/products:</b>\n<code>{html.escape(p_txt)}</code>"[:3950]
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


async def _render_admin_source2_categories_page(message: Message, page: int = 0):
  cats = await get_source2_admin_service_categories()
  if not cats:
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔄 مزامنة الآن", callback_data="adm_src2_sync", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src2_menu")]])
    return await safe_edit_or_send(message, text="📦 لا توجد منتجات مخزنة بعد. اضغط «مزامنة الآن».", parse_mode=ParseMode.HTML, reply_markup=kb)
  per_page = 14
  total_pages = max(1, (len(cats) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  kb_rows, row_buf = [], []
  for cat in cats[page * per_page : (page + 1) * per_page]:
    lbl = _format_src2_service_label(cat["service_code"], cat["service_name"], cat.get("service_emoji", ""), show_code=False)
    row_buf.append(InlineKeyboardButton(text=f"{'🟢' if cat['active_count'] > 0 else '🔴'} {lbl} ({cat['active_count']}/{cat['total_count']})"[:32], callback_data=f"adm_src2_sc:{cat['hash']}:0", style="primary"))
    if len(row_buf) == 2:
      kb_rows.append(row_buf)
      row_buf = []
  if row_buf:
    kb_rows.append(row_buf)
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src2_psp:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src2_psp:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.extend([[InlineKeyboardButton(text="🔍 بحث عن خدمة", callback_data="adm_src2_ps", style="primary"), InlineKeyboardButton(text="📋 عرض الكل", callback_data="adm_src2_pall:0", style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src2_menu")]])
  await safe_edit_or_send(message, text=f"📦 <b>إدارة المنتجات حسب القسم ({SOURCE_2_LABEL})</b>\n\n📁 الأقسام: <b>{len(cats)}</b> | 📦 المنتجات: <b>{sum(c['total_count'] for c in cats)}</b>\n📄 الصفحة {page + 1} / {total_pages}", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_src2_products")
async def admin_source2_products(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if has_admin_perm(c.from_user.id, "manage_sources"):
    await _render_admin_source2_categories_page(c.message, page=0)


@router.callback_query(F.data.startswith("adm_src2_psp:"))
async def admin_source2_categories_page(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  try:
    page = int(c.data.split(":", 1)[1])
  except ValueError:
    page = 0
  await _render_admin_source2_categories_page(c.message, page=page)


@router.callback_query(F.data == "adm_src2_ps")
async def admin_source2_search_service_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await state.set_state(AdminSource2States.waiting_for_service_search)
  await safe_edit_or_send(c.message, text="🔍 <b>البحث عن قسم / خدمة</b>\n\nأرسل اسم الخدمة أو رمزها (مثال: <code>tg</code> أو <code>تيليجرام</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_products"))


@router.message(AdminSource2States.waiting_for_service_search)
async def admin_source2_search_service_process(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  q = (msg.text or "").strip().lower()
  await state.clear()
  cats = await get_source2_admin_service_categories()
  matches = [c for c in cats if q and (q in c["service_code"].lower() or q in c["service_name"].lower() or q in _format_src2_service_label(c["service_code"], c["service_name"], c.get("service_emoji", ""), show_code=True).lower())]
  if not matches:
    return await msg.reply(f"❌ لم يتم العثور على قسم مطابق لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_products"))
  kb_rows = []
  for cat in matches[:20]:
    lbl = _format_src2_service_label(cat["service_code"], cat["service_name"], cat.get("service_emoji", ""), show_code=True)
    kb_rows.append([InlineKeyboardButton(text=f"📦 {lbl} ({cat['active_count']}/{cat['total_count']})"[:48], callback_data=f"adm_src2_sc:{cat['hash']}:0", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للأقسام", callback_data="adm_src2_products")])
  await msg.reply(f"🔍 نتائج البحث عن <b>{html.escape(q)}</b>:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


async def _render_admin_source2_service_products(message: Message, svc_code: str, svc_name: str, svc_emoji: str, svc_hash: str, page: int = 0):
  products = await get_source2_admin_products_for_service(svc_code)
  svc_lbl = _format_src2_service_label(svc_code, svc_name, svc_emoji, show_code=True)
  if not products:
    return await safe_edit_or_send(message, text=f"📦 لا توجد منتجات في قسم <b>{html.escape(svc_lbl)}</b>.", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_products"))
  per_page = 10
  total_pages = max(1, (len(products) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  lines = [f"📦 <b>منتجات قسم: {html.escape(svc_lbl)} ({len(products)}) — صفحة {page + 1}/{total_pages}</b>", ""]
  kb_rows = []
  for p in products[page * per_page : (page + 1) * per_page]:
    bp, rp = Decimal(str(p["base_price"])).quantize(Decimal("0.0001")), Decimal(str(p["retail_price"])).quantize(Decimal("0.01"))
    prof_p = (rp - bp).quantize(Decimal("0.0001"))
    cty_lbl = _format_src2_country_label(p["country_code"], p.get("country_name") or "", p.get("country_flag") or "", include_code=True)
    ft = (" ".join([x for x in [("⏸️ متوقف" if p["is_paused"] else ""), ("🙈 مخفي" if p["is_hidden"] else "")] if x])) or "🟢 نشط"
    lines.append(f"• <b>{html.escape(cty_lbl)}</b> [{ft}]\n  أصلي: <b>{bp:.4f}$</b> | بيع: <b>{rp:.2f}$</b> | ربح: <b>{prof_p:.4f}$</b>")
    cb_c = _format_src2_country_label(p["country_code"], p.get("country_name") or "", p.get("country_flag") or "", include_code=False)
    kb_rows.append([InlineKeyboardButton(text=f"{cb_c} | {rp:.2f}$ [{ft}]"[:50], callback_data=f"adm_src2_pm:{p['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src2_sc:{svc_hash}:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src2_sc:{svc_hash}:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  hap, hv = any(not p["is_paused"] for p in products), any(not p["is_hidden"] for p in products)
  kb_rows.extend([
      [InlineKeyboardButton(text=("⏸️ إيقاف القسم" if hap else "▶️ تشغيل القسم"), callback_data=f"adm_src2_spt:{svc_hash}", style=("danger" if hap else "success")), InlineKeyboardButton(text=("🙈 إخفاء القسم" if hv else "👁️ إظهار القسم"), callback_data=f"adm_src2_sph:{svc_hash}", style=("danger" if hv else "success"))],
      [InlineKeyboardButton(text="🔙 عودة للأقسام", callback_data="adm_src2_products")],
  ])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_src2_sc:"))
async def admin_source2_service_cat_view(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  parts = c.data.split(":")
  if len(parts) < 3:
    return
  res = await resolve_source2_service_by_hash(parts[1])
  if not res:
    return await c.answer("⚠️ القسم غير موجود.", show_alert=True)
  await _render_admin_source2_service_products(c.message, res[0], res[1], res[2], parts[1], page=(int(parts[2]) if parts[2].isdigit() else 0))


@router.callback_query(F.data.startswith("adm_src2_spt:"))
async def admin_source2_service_toggle_pause(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  sh = c.data.split(":", 1)[1]
  res = await resolve_source2_service_by_hash(sh)
  if not res:
    return
  np = await toggle_source2_service_paused(res[0])
  await c.answer("⏸️ تم إيقاف القسم بالكامل." if np else "▶️ تم تشغيل القسم بالكامل.", show_alert=True)
  await _render_admin_source2_service_products(c.message, res[0], res[1], res[2], sh, page=0)


@router.callback_query(F.data.startswith("adm_src2_sph:"))
async def admin_source2_service_toggle_hide(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  sh = c.data.split(":", 1)[1]
  res = await resolve_source2_service_by_hash(sh)
  if not res:
    return
  nh = await toggle_source2_service_hidden(res[0])
  await c.answer("🙈 تم إخفاء القسم عن العملاء." if nh else "👁️ تم إظهار القسم للعملاء.", show_alert=True)
  await _render_admin_source2_service_products(c.message, res[0], res[1], res[2], sh, page=0)


@router.callback_query(F.data.startswith("adm_src2_pall:"))
async def admin_source2_products_all_page(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  products = await get_all_source2_products()
  if not products:
    return await _render_admin_source2_categories_page(c.message, page=0)
  try:
    page = int(c.data.split(":", 1)[1])
  except ValueError:
    page = 0
  per_page = 10
  total_pages = max(1, (len(products) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  lines = [f"📋 <b>كل منتجات المصدر الثاني ({len(products)}) — صفحة {page + 1}/{total_pages}</b>", ""]
  kb_rows = []
  for p in products[page * per_page : (page + 1) * per_page]:
    bp, rp = Decimal(str(p["base_price"])).quantize(Decimal("0.0001")), Decimal(str(p["retail_price"])).quantize(Decimal("0.01"))
    prof_p = (rp - bp).quantize(Decimal("0.0001"))
    sl = _format_src2_service_label(p["service_code"], p.get("service_name") or "", p.get("service_emoji") or "", show_code=True)
    cl = _format_src2_country_label(p["country_code"], p.get("country_name") or "", p.get("country_flag") or "", include_code=True)
    b_sl = _format_src2_service_label(p["service_code"], p.get("service_name") or "", p.get("service_emoji") or "")
    b_cl = _format_src2_country_label(p["country_code"], p.get("country_name") or "", p.get("country_flag") or "")
    ft = (("⏸️" if p["is_paused"] else "") + ("🙈" if p["is_hidden"] else "")) or "🟢"
    lines.append(f"• <b>{html.escape(sl)} — {html.escape(cl)}</b> [{ft}]\n  أصلي: <b>{bp:.4f}$</b> | بيع: <b>{rp:.2f}$</b> | ربح: <b>{prof_p:.4f}$</b>")
    kb_rows.append([InlineKeyboardButton(text=f"{ft} {b_sl} | {b_cl} ({rp:.2f}$)"[:54], callback_data=f"adm_src2_pm:{p['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src2_pall:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src2_pall:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للأقسام", callback_data="adm_src2_products")])
  await safe_edit_or_send(c.message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


async def _render_admin_src2_product_detail(message: Message, prod: Dict[str, Any]):
  bp, rp = Decimal(str(prod["base_price"])).quantize(Decimal("0.0001")), Decimal(str(prod["retail_price"])).quantize(Decimal("0.01"))
  prof_p = (rp - bp).quantize(Decimal("0.0001"))
  sl = _format_src2_service_label(prod["service_code"], prod.get("service_name") or "", prod.get("service_emoji") or "", show_code=True)
  cl = _format_src2_country_label(prod["country_code"], prod.get("country_name") or "", prod.get("country_flag") or "", include_code=True)
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="✏️ تعديل سعر البيع", callback_data=f"adm_src2_pe:{prod['id']}", style="success")],
      [
          InlineKeyboardButton(text=("▶️ إعادة التشغيل محلياً" if prod["is_paused"] else "⏸️ إيقاف محلياً"), callback_data=f"adm_src2_pt:{prod['id']}", style=("success" if prod["is_paused"] else "danger")),
          InlineKeyboardButton(text=("👁️ إظهار للعملاء" if prod["is_hidden"] else "🙈 إخفاء عن العملاء"), callback_data=f"adm_src2_ph:{prod['id']}", style=("success" if prod["is_hidden"] else "danger")),
      ],
      [InlineKeyboardButton(text="🔙 عودة للقسم", callback_data=f"adm_src2_sc:{_short_hash(prod['service_code'])}:0")],
  ])
  await safe_edit_or_send(message, text=f"📦 <b>إدارة منتج #{prod['id']} ({SOURCE_2_LABEL})</b>\n\n🛍 الخدمة: <b>{html.escape(sl)}</b>\n🌍 الدولة: <b>{html.escape(cl)}</b>\n💵 السعر الأصلي (API): <b>{bp:.4f}$</b>\n🏷️ سعر البيع للعميل: <b>{rp:.2f}$</b>\n📈 الربح لكل طلب: <b>{prof_p:.4f}$</b>\n⏸️ حالة التوقف المحلي: <b>{'متوقف' if prod['is_paused'] else 'نشط'}</b>\n👁️ الظهور للعملاء: <b>{'مخفي' if prod['is_hidden'] else 'ظاهر'}</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src2_pm:"))
async def admin_source2_product_manage(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  prod = await get_source2_product_by_id(int(c.data.split(":", 1)[1]))
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await _render_admin_src2_product_detail(c.message, prod)


@router.callback_query(F.data.startswith("adm_src2_pt:"))
async def admin_source2_product_toggle_pause(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  nv = await toggle_source2_product_paused(pid)
  if nv is None:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await c.answer("⏸️ تم إيقاف المنتج محلياً." if nv else "▶️ تم إعادة تشغيل المنتج محلياً.", show_alert=True)
  prod = await get_source2_product_by_id(pid)
  if prod:
    await _render_admin_src2_product_detail(c.message, prod)


@router.callback_query(F.data.startswith("adm_src2_ph:"))
async def admin_source2_product_toggle_hide(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  nv = await toggle_source2_product_hidden(pid)
  if nv is None:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await c.answer("🙈 تم إخفاء المنتج عن العملاء." if nv else "👁️ تم إظهار المنتج للعملاء.", show_alert=True)
  prod = await get_source2_product_by_id(pid)
  if prod:
    await _render_admin_src2_product_detail(c.message, prod)


@router.callback_query(F.data.startswith("adm_src2_pe:"))
async def admin_source2_product_edit_price_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source2_product_by_id(pid)
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await state.update_data(edit_src2_prod_id=pid)
  await state.set_state(AdminSource2States.waiting_for_edit_price)
  bp_txt = f"{Decimal(str(prod['base_price'])):.4f}"
  rp_txt = f"{Decimal(str(prod['retail_price'])):.2f}"
  await safe_edit_or_send(c.message, text=f"✏️ <b>تعديل سعر البيع</b>\n\n💵 السعر الأصلي (لا يتغير): <b>{bp_txt}$</b>\n🏷️ سعر البيع الحالي: <b>{rp_txt}$</b>\n\nأرسل سعر البيع الجديد (مثال: <code>0.45</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb(f"adm_src2_pm:{pid}"))


@router.message(AdminSource2States.waiting_for_edit_price)
async def admin_source2_product_edit_price_save(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  pid = (await state.get_data()).get("edit_src2_prod_id")
  if not pid:
    await state.clear()
    return await msg.answer("❌ تعذر تحديد المنتج.")
  np = _parse_retail_price_input(msg.text or "")
  if np is None:
    return await msg.answer("⚠️ أدخل رقماً صحيحاً أكبر من 0 (مثال: <code>0.45</code>).", parse_mode=ParseMode.HTML)
  await update_source2_product_retail_price(int(pid), np)
  await state.clear()
  prod = await get_source2_product_by_id(int(pid))
  bp = Decimal(str(prod["base_price"])).quantize(Decimal("0.0001")) if prod else Decimal("0.0000")
  prof_p = (np - bp).quantize(Decimal("0.0001"))
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 العودة للمنتج", callback_data=f"adm_src2_pm:{pid}", style="success")], [InlineKeyboardButton(text="🔙 إدارة المصدر الثاني", callback_data="adm_src2_menu")]])
  await msg.answer(f"✅ تم تحديث سعر البيع إلى <b>{np:.2f}$</b>\n💵 السعر الأصلي: <b>{bp:.4f}$</b> | 📈 الربح: <b>{prof_p:.4f}$</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_src2_pct_menu")
async def admin_source2_pct_menu(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="+5%", callback_data="adm_src2_pct:5", style="success"), InlineKeyboardButton(text="+10%", callback_data="adm_src2_pct:10", style="success"), InlineKeyboardButton(text="+15%", callback_data="adm_src2_pct:15", style="success")],
      [InlineKeyboardButton(text="+20%", callback_data="adm_src2_pct:20", style="success"), InlineKeyboardButton(text="-5%", callback_data="adm_src2_pct:-5", style="danger"), InlineKeyboardButton(text="-10%", callback_data="adm_src2_pct:-10", style="danger")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src2_menu")],
  ])
  await safe_edit_or_send(c.message, text="📊 <b>تعديل أسعار البيع لجميع المنتجات بنسبة مئوية</b>\n\nاختر النسبة لتطبيقها على سعر البيع في قاعدة بيانات البوت (الأسعار الأصلية في API لا تتغير):", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src2_pct:"))
async def admin_source2_pct_apply(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pct = int(c.data.split(":", 1)[1])
  cnt = await apply_source2_percentage_adjustment(pct)
  sign = "+" if pct > 0 else ""
  await c.answer(f"✅ تم تعديل أسعار بيع {cnt} منتج بنسبة {sign}{pct}%.", show_alert=True)
  await admin_source2_pct_menu(c)


async def _render_admin_source2_orders_page(message: Message, page: int = 0):
  orders = await get_all_source2_orders()
  if not orders:
    return await safe_edit_or_send(message, text="🧾 لا توجد طلبات مسجلة في المصدر الثاني حتى الآن.", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))
  per_page = 10
  total_pages = max(1, (len(orders) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  kb_rows = []
  for o in orders[page * per_page : (page + 1) * per_page]:
    icon = "✅" if o["status"] == "completed" else ("⏳" if o["status"] == "waiting_code" else "❌")
    sl = _format_src2_service_label(o["service_code"], o.get("service_name") or "", show_code=False)
    ret = _format_decimal_2(o["retail_price"]) or Decimal("0.00")
    kb_rows.append([InlineKeyboardButton(text=f"{icon} #{o['id']} | {o['user_id']} | {sl} ({ret:.2f}$)"[:48], callback_data=f"adm_src2_ov:{o['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src2_op:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src2_op:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src2_menu")])
  await safe_edit_or_send(message, text=f"🧾 <b>جميع طلبات المصدر الثاني ({len(orders)}) — صفحة {page + 1}/{total_pages}</b>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_src2_orders")
async def admin_source2_orders_list(c: CallbackQuery):
  if has_admin_perm(c.from_user.id, "manage_sources"):
    await _render_admin_source2_orders_page(c.message, page=0)


@router.callback_query(F.data.startswith("adm_src2_op:"))
async def admin_source2_orders_page(c: CallbackQuery):
  if has_admin_perm(c.from_user.id, "manage_sources"):
    await _render_admin_source2_orders_page(c.message, page=int(c.data.split(":", 1)[1]))


@router.callback_query(F.data.startswith("adm_src2_ov:"))
async def admin_source2_order_view(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  order = await get_source2_order_by_id(int(c.data.split(":", 1)[1]))
  if not order:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  t, m = _source2_order_card_content(order, is_admin_view=True)
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data.startswith("adm_src2_ost:"))
async def admin_source2_order_status(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, updated, ec, em = await _refresh_source2_order_state(int(c.data.split(":", 1)[1]))
  if not ok:
    return await c.answer(_tartuosi_admin_error_text(ec, em), show_alert=True)
  if updated:
    await c.answer("🔄 تم تحديث حالة الطلب.", show_alert=False)
    t, m = _source2_order_card_content(updated, is_admin_view=True)
    await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data.startswith("adm_src2_ocn:"))
async def admin_source2_order_cancel(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  _, updated, msg_txt = await _cancel_source2_order_flow(int(c.data.split(":", 1)[1]), c.from_user.id, is_admin_actor=True)
  await c.answer(msg_txt, show_alert=True)
  if updated:
    t, m = _source2_order_card_content(updated, is_admin_view=True)
    await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data == "adm_src2_api_orders")
async def admin_source2_api_orders(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, items, ec, em = await tartuosi_get_orders()
  if not ok:
    text = f"⚠️ <b>تعذر جلب طلبات API</b>\n\n<code>{html.escape(_tartuosi_admin_error_text(ec, em))}</code>"
  elif not items:
    text = "🌐 لا توجد طلبات مسجلة في API حالياً."
  else:
    lines = [f"🌐 <b>أحدث طلبات API ({len(items)}):</b>", ""]
    for o in items[:20]:
      oid_s = html.escape(o.get("api_order_id") or "—")
      sl = html.escape(_format_src2_service_label(o.get("service") or "", show_code=True))
      cl = html.escape(_format_src2_country_label(o.get("country") or "", include_code=True))
      ph = html.escape(o.get("phone") or "—")
      st = html.escape(o.get("status") or "—")
      lines.append(f"• ID: <code>{oid_s}</code> | {sl} / {cl} | <code>{ph}</code> | <b>{st}</b>")
    text = "\n".join(lines)
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


@router.callback_query(F.data == "adm_src2_stats")
async def admin_source2_stats(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  st = await get_source2_sales_stats()
  await safe_edit_or_send(c.message, text=f"📈 <b>إحصائيات المبيعات والأرباح ({SOURCE_2_LABEL})</b>\n\n📅 <b>اليوم:</b>\n• الطلبات المكتملة: <b>{st['today_count']}</b>\n• إجمالي المبيعات: <b>{st['today_revenue']:.2f}$</b>\n• صافي الربح: <b>{st['today_profit']:.2f}$</b>\n\n📊 <b>الإجمالي الكلي:</b>\n• الطلبات المكتملة: <b>{st['total_count']}</b>\n• إجمالي المبيعات: <b>{st['total_revenue']:.2f}$</b>\n• صافي الربح: <b>{st['total_profit']:.2f}$</b>\n\n⏳ بانتظار الكود: <b>{st['waiting_count']}</b>\n❌ الملغية / المسترجعة / الفاشلة (مستبعدة من الربح): <b>{st['cancelled_count']}</b>", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src2_menu"))


# ====== Source 3 (TG-Lion): Customer & Admin Handlers ======
@router.callback_query(F.data == "src3_menu")
async def source3_customer_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  enabled = await is_source3_enabled()
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text=("📱 عرض الدول المتاحة والشراء" if enabled else "⏸️ الشراء متوقف مؤقتاً"), callback_data="src3_buy_list", style=("success" if enabled else "danger"))],
      [InlineKeyboardButton(text="📋 طلباتي السابقة", callback_data="src3_orders", style="primary")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="shark_buy_menu")],
  ])
  await safe_edit_or_send(c.message, text=f"📲 <b>{SOURCE_3_LABEL}</b>\n\n{'🟢 الحالة: متاح للشراء' if enabled else '🔴 الحالة: متوقف مؤقتاً (يمكنك متابعة طلباتك السابقة)'}", parse_mode=ParseMode.HTML, reply_markup=kb)


async def _render_src3_customer_countries(message: Message, page: int = 0):
  products = await get_source3_customer_products()
  if not products:
    return await safe_edit_or_send(message, text=f"⚠️ لا توجد أرقام متاحة حالياً في <b>{SOURCE_3_LABEL}</b>.", parse_mode=ParseMode.HTML, reply_markup=back_kb("src3_menu"))
  per_page = 14
  total_pages = max(1, (len(products) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  lines = [f"📲 <b>{SOURCE_3_LABEL} — الدول المتاحة (صفحة {page + 1}/{total_pages})</b>", "اختر الدولة المطلوبة:", ""]
  kb_rows = []
  for p in products[page * per_page : (page + 1) * per_page]:
    rp = _format_decimal_2(p["retail_price"]) or Decimal("0.00")
    cn = p["country_name"] or p["country_code"]
    lines.append(f"• {html.escape(cn)} (<code>{html.escape(p['country_code'])}</code>) | 💰 <b>{rp:.2f}$</b> | 📦 المتاح: <b>{p['qty']}</b>")
    kb_rows.append([InlineKeyboardButton(text=f"{cn} ({p['country_code']}) | {rp:.2f}$ | المتاح: {p['qty']}"[:54], callback_data=f"src3_v:{p['id']}", style="success")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"src3_p:{page - 1}", style="primary"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"src3_p:{page + 1}", style="primary"))
  if nav:
    kb_rows.append(nav)
  kb_rows.extend([[InlineKeyboardButton(text="🔍 بحث عن دولة", callback_data="src3_search", style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="src3_menu")]])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "src3_buy_list")
async def source3_customer_buy_list(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not await is_source3_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً عن استقبال طلبات جديدة.", show_alert=True)
  ok, err = await ensure_source3_populated()
  if not ok:
    await _notify_admins_src3(f"⚠️ <b>فشل مزامنة {SOURCE_3_LABEL}:</b>\n<code>{html.escape(err)}</code>")
    return await c.answer("⚠️ تعذر تحميل الدول المتاحة حالياً، يرجى المحاولة لاحقاً.", show_alert=True)
  await _render_src3_customer_countries(c.message, page=0)


@router.callback_query(F.data.startswith("src3_p:"))
async def source3_customer_countries_page(c: CallbackQuery):
  if not await is_source3_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  await _render_src3_customer_countries(c.message, page=int(c.data.split(":", 1)[1]))


@router.callback_query(F.data == "src3_search")
async def source3_customer_search_start(c: CallbackQuery, state: FSMContext):
  if not await is_source3_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  await state.set_state(Source3CustomerStates.waiting_for_country_search)
  await safe_edit_or_send(c.message, text="🔍 <b>البحث عن دولة</b>\n\nأرسل اسم الدولة أو رمزها (مثال: <code>SA</code> أو <code>TR</code> أو <code>Uzbekistan</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb("src3_buy_list"))


@router.message(Source3CustomerStates.waiting_for_country_search)
async def source3_customer_search_process(msg: Message, state: FSMContext):
  q = (msg.text or "").strip().lower()
  await state.clear()
  matches = [p for p in await get_source3_customer_products() if q and (q in p["country_code"].lower() or q in (p["country_name"] or "").lower())]
  if not matches:
    return await msg.reply(f"❌ لم يتم العثور على دولة مطابقة لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb("src3_buy_list"))
  kb_rows = []
  for p in matches[:20]:
    rp = _format_decimal_2(p["retail_price"]) or Decimal("0.00")
    cn = p["country_name"] or p["country_code"]
    kb_rows.append([InlineKeyboardButton(text=f"{cn} ({p['country_code']}) | {rp:.2f}$ | المتاح: {p['qty']}"[:54], callback_data=f"src3_v:{p['id']}", style="success")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للقائمة", callback_data="src3_buy_list")])
  await msg.reply(f"🔍 نتائج البحث عن <b>{html.escape(q)}</b>:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("src3_v:"))
async def source3_customer_country_preview(c: CallbackQuery):
  if not await is_source3_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source3_product_by_id(pid)
  if not prod or prod["is_paused"] or prod["is_hidden"] or prod["qty"] <= 0:
    return await c.answer("⚠️ هذه الدولة غير متاحة للشراء حالياً.", show_alert=True)
  ok_ci, live_ci, _ = await tglion_get_country_info(prod["country_code"])
  if ok_ci and live_ci:
    await db_execute("UPDATE source3_tglion_products SET qty=$1, base_price=$2, updated_at=NOW()::TEXT WHERE id=$3", (live_ci["qty"], live_ci["base_price"], pid))
    prod["qty"], prod["base_price"] = live_ci["qty"], live_ci["base_price"]
    if prod["qty"] <= 0:
      return await c.answer("⚠️ نفدت الأرقام لهذه الدولة حالياً.", show_alert=True)
  ur = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (c.from_user.id,))
  ub, rp = (_format_decimal_2(ur["balance"]) if ur else Decimal("0.00")), (_format_decimal_2(prod["retail_price"]) or Decimal("0.00"))
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"✅ تأكيد وشراء الرقم ({rp:.2f}$)", callback_data=f"src3_buy:{pid}", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="src3_buy_list")]])
  await safe_edit_or_send(c.message, text=f"🛒 <b>تأكيد شراء رقم تيليجرام ({SOURCE_3_LABEL})</b>\n\n🌍 الدولة: <b>{html.escape(prod['country_name'] or prod['country_code'])}</b>\n🏳️ رمز الدولة: <code>{html.escape(prod['country_code'])}</code>\n📦 الكمية المتاحة: <b>{prod['qty']}</b>\n💰 السعر: <b>{rp:.2f}$</b>\n💳 رصيدك الحالي: <b>{ub:.2f}$</b>\n\nاضغط على <b>«✅ تأكيد وشراء الرقم»</b> لإصدار الرقم الآن.", parse_mode=ParseMode.HTML, reply_markup=kb)


def _format_src3_order_card(order: Dict[str, Any], is_admin_view: bool = False) -> Tuple[str, InlineKeyboardMarkup]:
  oid, phone, otp, twofa = order["id"], order["phone"], order.get("otp_code") or "", order.get("twofa_pass") or ""
  rp, bp, pp = (_format_decimal_2(order["retail_price"]) or Decimal("0.00")), (_format_decimal_4(order["base_price"]) or Decimal("0.0000")), (_format_decimal_4(order["profit"]) or Decimal("0.0000"))
  st_ar = "✅ مكتمل (تم استلام الكود)" if order["status"] == "completed" else ("⚠️ فشل" if order["status"] == "failed" else "⏳ بانتظار وصول رمز التحقق...")
  lines = [f"🧾 <b>تفاصيل الطلب #{oid} ({SOURCE_3_LABEL})</b>", "", f"🌍 الدولة: <b>{html.escape(order.get('country_name') or order['country_code'])}</b> (<code>{html.escape(order['country_code'])}</code>)", f"📞 الرقم: <code>{html.escape(phone)}</code>", f"💰 السعر: <b>{rp:.2f}$</b>"]
  if is_admin_view:
    lines.extend([f"👤 العميل: <code>{order['user_id']}</code>", f"💵 السعر الأصلي: <b>{bp:.4f}$</b> | الربح: <b>{pp:.4f}$</b>"])
  lines.append(f"📌 الحالة: <b>{st_ar}</b>")
  if otp:
    lines.append(f"🔢 رمز التحقق: <code>{html.escape(otp)}</code>")
  if twofa:
    lines.append(f"🔐 كلمة مرور (2FA): <code>{html.escape(twofa)}</code>")
  kb_rows = [[InlineKeyboardButton(text="📋 نسخ الرقم", copy_text=CopyTextButton(text=phone), style="primary")]]
  if otp:
    kb_rows.append([InlineKeyboardButton(text="📋 نسخ الكود", copy_text=CopyTextButton(text=otp), style="success")])
  if twofa:
    kb_rows.append([InlineKeyboardButton(text="🔐 نسخ كلمة المرور (2FA)", copy_text=CopyTextButton(text=twofa), style="primary")])
  if not is_admin_view:
    if order["status"] == "waiting_code":
      kb_rows.append([InlineKeyboardButton(text="🔑 جلب الكود / تحديث الحالة", callback_data=f"src3_code:{oid}", style="success")])
    kb_rows.append([InlineKeyboardButton(text="📋 طلباتي", callback_data="src3_orders"), InlineKeyboardButton(text="🔙 عودة", callback_data="src3_menu")])
  else:
    kb_rows.append([InlineKeyboardButton(text="🔙 عودة للطلبات", callback_data="adm_src3_orders:0")])
  return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=kb_rows)


@router.callback_query(F.data.startswith("src3_buy:"))
async def source3_customer_buy_confirm(c: CallbackQuery):
  if not await is_source3_enabled():
    return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
  pid, uid = int(c.data.split(":", 1)[1]), c.from_user.id
  prod = await get_source3_product_by_id(pid)
  if not prod or prod["is_paused"] or prod["is_hidden"]:
    return await c.answer("⚠️ هذا المنتج غير متاح حالياً.", show_alert=True)
  rp, bp = Decimal(str(prod["retail_price"])).quantize(Decimal("0.01")), Decimal(str(prod["base_price"])).quantize(Decimal("0.0001"))
  if rp <= Decimal("0.00"):
    return await c.answer("❌ سعر المنتج غير محدد.", show_alert=True)
  ok_bal, api_bal, _, bal_err = await tglion_get_balance()
  if not ok_bal:
    await _notify_admins_src3(f"⚠️ <b>فشل فحص رصيد {SOURCE_3_LABEL}:</b>\n<code>{html.escape(bal_err)}</code>")
    return await c.answer("⚠️ الخدمة غير متاحة مؤقتاً، يرجى المحاولة لاحقاً.", show_alert=True)
  if api_bal is not None and api_bal < bp:
    await _notify_admins_src3(f"⚠️ <b>رصيد {SOURCE_3_LABEL} غير كافٍ!</b>\nالرصيد: <code>{api_bal:.4f}$</code> | المطلوب: <code>{bp:.4f}$</code>")
    return await c.answer("⚠️ غير متوفر حالياً، سيتم التوفير قريباً.", show_alert=True)
  conn, fp = await _acquire_conn()
  deducted = False
  try:
    async with conn.transaction():
      cfg = await conn.fetchrow("SELECT is_enabled FROM source3_tglion_config WHERE id = 1")
      if cfg and not cfg["is_enabled"]:
        return await c.answer("⏳ هذا المصدر متوقف مؤقتاً.", show_alert=True)
      ur = await conn.fetchrow("SELECT balance FROM users WHERE user_id = $1 FOR UPDATE", uid)
      ub = _format_decimal_2(ur["balance"]) if ur else Decimal("0.00")
      if ub is None or ub < rp:
        return await c.answer(f"❌ رصيدك غير كافٍ. المطلوب: {rp:.2f}$", show_alert=True)
      await conn.execute("UPDATE users SET balance = balance - $1 WHERE user_id = $2", float(rp), uid)
      deducted = True
  finally:
    await _release_conn(conn, fp)
  if not deducted:
    return
  ok_buy, buy_data, buy_err = await tglion_buy_number(prod["country_code"], max_price=rp)
  if not ok_buy:
    await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id = $2", (float(rp), uid))
    await _notify_admins_src3(f"⚠️ <b>فشل شراء رقم ({SOURCE_3_LABEL}) للمستخدم <code>{uid}</code>:</b>\nالدولة: <code>{html.escape(prod['country_code'])}</code>\nالخطأ: <code>{html.escape(buy_err)}</code>")
    return await c.answer("⚠️ تعذر حجز الرقم حالياً، تم إرجاع الرصيد إلى حسابك.", show_alert=True)
  ab = buy_data.get("price") if buy_data.get("price") is not None else bp
  prof = (rp - ab).quantize(Decimal("0.0001"))
  conn2, fp2 = await _acquire_conn()
  try:
    orow = await conn2.fetchrow("INSERT INTO source3_tglion_orders (user_id, country_code, country_name, phone, base_price, retail_price, profit, status, charge_status, refund_status, created_at, updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7,'waiting_code','charged','none',NOW()::TEXT,NOW()::TEXT) RETURNING *", uid, prod["country_code"], buy_data.get("name") or prod["country_name"], buy_data["phone"], ab, rp, prof)
    await conn2.execute("UPDATE source3_tglion_products SET qty = GREATEST(0, qty - 1), updated_at = NOW()::TEXT WHERE id = $1", pid)
    od = dict(orow)
  finally:
    await _release_conn(conn2, fp2)
  await notify_balance_change(uid, -float(rp), f"شراء رقم ({SOURCE_3_LABEL} - {prod['country_code']})")
  await send_audit_log(uid, f"شراء رقم ({SOURCE_3_LABEL}) 📲", f"🔖 رقم الطلب: <code>{od['id']}</code>\n🌍 الدولة: <b>{html.escape(od['country_name'] or od['country_code'])}</b>\n📞 الرقم: <code>{html.escape(od['phone'])}</code>\n💰 السعر المخصوم: <b>{rp:.2f}$</b>")
  t, m = _format_src3_order_card(od, is_admin_view=False)
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data.startswith("src3_code:"))
async def source3_customer_get_code(c: CallbackQuery):
  oid = int(c.data.split(":", 1)[1])
  async with _get_src3_order_lock(oid):
    order = await get_source3_order_by_id(oid)
    if not order or int(order["user_id"]) != c.from_user.id:
      return await c.answer("❌ الطلب غير موجود.", show_alert=True)
    if order["status"] == "completed" and order.get("otp_code"):
      t, m = _format_src3_order_card(order, is_admin_view=False)
      return await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)
    ok, code, twofa, err = await tglion_get_code(order["phone"])
    if not ok:
      return await c.answer(f"⏳ {err}", show_alert=True)
    await db_execute("UPDATE source3_tglion_orders SET otp_code=$1, twofa_pass=$2, status='completed', updated_at=NOW()::TEXT WHERE id=$3", (code, twofa, oid))
    try:
      await db_execute("INSERT INTO orders (user_id, phone, price, date) VALUES ($1, $2, $3, $4)", (c.from_user.id, order["phone"].lstrip("+"), float(order["retail_price"]), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    except Exception:
      pass
    await send_audit_log(c.from_user.id, f"استلام كود ({SOURCE_3_LABEL}) ✅", f"🔖 رقم الطلب: <code>{oid}</code>\n📞 الرقم: <code>{html.escape(order['phone'])}</code>\n🔢 الكود: <code>{html.escape(code)}</code>\n🔐 2FA: <code>{html.escape(twofa or 'لا يوجد')}</code>")
    upd = await get_source3_order_by_id(oid)
    if upd:
      t, m = _format_src3_order_card(upd, is_admin_view=False)
      await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


async def _render_src3_customer_orders(message: Message, uid: int, page: int = 0):
  orders = await get_user_source3_orders(uid)
  if not orders:
    return await safe_edit_or_send(message, text=f"📋 <b>طلباتك في {SOURCE_3_LABEL}</b>\n\nلا توجد طلبات حتى الآن.", parse_mode=ParseMode.HTML, reply_markup=back_kb("src3_menu"))
  per_page = 10
  total_pages = max(1, (len(orders) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  kb_rows = []
  for o in orders[page * per_page : (page + 1) * per_page]:
    icon = "✅" if o["status"] == "completed" else "⏳"
    rp = _format_decimal_2(o["retail_price"]) or Decimal("0.00")
    kb_rows.append([InlineKeyboardButton(text=f"{icon} #{o['id']} | {o['country_code']} | {o['phone']} ({rp:.2f}$)"[:50], callback_data=f"src3_ov:{o['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"src3_op:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"src3_op:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="src3_menu")])
  await safe_edit_or_send(message, text=f"📋 <b>طلباتك في {SOURCE_3_LABEL} ({len(orders)}) — صفحة {page + 1}/{total_pages}</b>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "src3_orders")
async def source3_customer_orders_list(c: CallbackQuery):
  await _render_src3_customer_orders(c.message, c.from_user.id, page=0)


@router.callback_query(F.data.startswith("src3_op:"))
async def source3_customer_orders_page(c: CallbackQuery):
  await _render_src3_customer_orders(c.message, c.from_user.id, page=int(c.data.split(":", 1)[1]))


@router.callback_query(F.data.startswith("src3_ov:"))
async def source3_customer_order_view(c: CallbackQuery):
  order = await get_source3_order_by_id(int(c.data.split(":", 1)[1]))
  if not order or int(order["user_id"]) != c.from_user.id:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  t, m = _format_src3_order_card(order, is_admin_view=False)
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data == "adm_src3_menu")
async def admin_source3_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  enabled = await is_source3_enabled()
  missing = get_tglion_missing_env_fields()
  env_warn = f"\n⚠️ <b>متغيرات مفقودة في .env:</b> <code>{', '.join(missing)}</code>" if missing else ""
  pc, oc = (await db_fetchone("SELECT COUNT(*) FROM source3_tglion_products"))[0], (await db_fetchone("SELECT COUNT(*) FROM source3_tglion_orders"))[0]
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text=("🔴 إيقاف المصدر الثالث" if enabled else "🟢 تشغيل المصدر الثالث"), callback_data="adm_src3_toggle", style=("danger" if enabled else "success"))],
      [InlineKeyboardButton(text="💰 عرض رصيد API", callback_data="adm_src3_bal", style="success"), InlineKeyboardButton(text="🔄 مزامنة الدول والأسعار", callback_data="adm_src3_sync", style="primary")],
      [InlineKeyboardButton(text=f"📦 إدارة المنتجات والأسعار ({pc})", callback_data="adm_src3_prods:0", style="primary"), InlineKeyboardButton(text=f"🧾 الطلبات والأرباح ({oc})", callback_data="adm_src3_orders:0", style="success")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="admin_panel")],
  ])
  await safe_edit_or_send(c.message, text=f"⚙️ <b>إدارة المصدر الثالث ({SOURCE_3_LABEL})</b>\n\n📌 الحالة: <b>{'🟢 يعمل ومفعّل' if enabled else '🔴 متوقف مؤقتاً'}</b>\n🌍 الدول المخزنة: <b>{pc}</b>\n🧾 الطلبات المسجلة: <b>{oc}</b>{env_warn}", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_src3_toggle")
async def admin_source3_toggle(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ns = await set_source3_enabled(not await is_source3_enabled())
  await c.answer("🟢 تم تشغيل المصدر الثالث." if ns else "🔴 تم إيقاف المصدر الثالث.", show_alert=True)
  await admin_source3_menu(c, state)


@router.callback_query(F.data == "adm_src3_bal")
async def admin_source3_balance(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, bal, curr, err = await tglion_get_balance()
  text = f"⚠️ <b>تعذر جلب رصيد API:</b>\n\n<code>{html.escape(err)}</code>" if not ok else f"💰 <b>رصيد API ({SOURCE_3_LABEL})</b>\n\nالرصيد المتاح: <b>{bal:.4f} {html.escape(curr)}</b>"
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src3_menu"))


@router.callback_query(F.data == "adm_src3_sync")
async def admin_source3_sync(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, msg_txt = await sync_source3_countries()
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 عرض المنتجات والأسعار", callback_data="adm_src3_prods:0", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src3_menu")]])
  await safe_edit_or_send(c.message, text=f"{'✅' if ok else '❌'} <b>نتيجة المزامنة ({SOURCE_3_LABEL}):</b>\n\n{html.escape(msg_txt)}", parse_mode=ParseMode.HTML, reply_markup=kb)


async def _render_admin_src3_products_page(message: Message, page: int = 0):
  products = await get_source3_admin_products()
  if not products:
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔄 مزامنة الآن", callback_data="adm_src3_sync", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src3_menu")]])
    return await safe_edit_or_send(message, text="📦 لا توجد دول مخزنة بعد. اضغط «مزامنة الآن».", parse_mode=ParseMode.HTML, reply_markup=kb)
  per_page = 10
  total_pages = max(1, (len(products) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  lines = [f"📦 <b>إدارة منتجات {SOURCE_3_LABEL} ({len(products)}) — صفحة {page + 1}/{total_pages}</b>", ""]
  kb_rows = []
  for p in products[page * per_page : (page + 1) * per_page]:
    bp, rp = (_format_decimal_4(p["base_price"]) or Decimal("0.0000")), (_format_decimal_2(p["retail_price"]) or Decimal("0.00"))
    prof_p = (rp - bp).quantize(Decimal("0.0001"))
    ft = (" ".join([x for x in [("⏸️ متوقف" if p["is_paused"] else ""), ("🙈 مخفي" if p["is_hidden"] else "")] if x])) or "🟢 نشط"
    cn = p["country_name"] or p["country_code"]
    lines.append(f"• <b>{html.escape(cn)} ({html.escape(p['country_code'])})</b> [{ft}] | المتاح: <b>{p['qty']}</b>\n  أصلي: <b>{bp:.4f}$</b> | بيع: <b>{rp:.2f}$</b> | ربح: <b>{prof_p:.4f}$</b>")
    kb_rows.append([InlineKeyboardButton(text=f"⚙️ {cn} ({p['country_code']}) | {rp:.2f}$ [{ft}]"[:54], callback_data=f"adm_src3_pm:{p['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src3_prods:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src3_prods:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.extend([[InlineKeyboardButton(text="🔍 بحث عن دولة", callback_data="adm_src3_ps", style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src3_menu")]])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_src3_prods:"))
async def admin_source3_products(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if has_admin_perm(c.from_user.id, "manage_sources"):
    await _render_admin_src3_products_page(c.message, page=int(c.data.split(":", 1)[1]))


@router.callback_query(F.data == "adm_src3_ps")
async def admin_source3_search_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await state.set_state(Source3AdminStates.waiting_for_country_search)
  await safe_edit_or_send(c.message, text="🔍 <b>البحث عن دولة (إدارة)</b>\n\nأرسل رمز الدولة أو اسمها (مثال: <code>UZ</code> أو <code>SA</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src3_prods:0"))


@router.message(Source3AdminStates.waiting_for_country_search)
async def admin_source3_search_process(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  q = (msg.text or "").strip().lower()
  await state.clear()
  matches = [p for p in await get_source3_admin_products() if q and (q in p["country_code"].lower() or q in (p["country_name"] or "").lower())]
  if not matches:
    return await msg.reply(f"❌ لا توجد نتائج مطابقة لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src3_prods:0"))
  kb_rows = [[InlineKeyboardButton(text=f"⚙️ {p['country_name']} ({p['country_code']}) | {(_format_decimal_2(p['retail_price']) or Decimal('0.00')):.2f}$"[:54], callback_data=f"adm_src3_pm:{p['id']}", style="primary")] for p in matches[:20]]
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src3_prods:0")])
  await msg.reply(f"🔍 نتائج البحث عن <b>{html.escape(q)}</b>:", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


async def _render_admin_src3_product_detail(message: Message, prod: Dict[str, Any]):
  bp, rp = (_format_decimal_4(prod["base_price"]) or Decimal("0.0000")), (_format_decimal_2(prod["retail_price"]) or Decimal("0.00"))
  prof_p = (rp - bp).quantize(Decimal("0.0001"))
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="✏️ تعديل سعر البيع", callback_data=f"adm_src3_pe:{prod['id']}", style="success"), InlineKeyboardButton(text="🔄 تحديث من API", callback_data=f"adm_src3_pr:{prod['id']}", style="primary")],
      [InlineKeyboardButton(text=("▶️ تشغيل" if prod["is_paused"] else "⏸️ إيقاف"), callback_data=f"adm_src3_pt:{prod['id']}", style=("success" if prod["is_paused"] else "danger")), InlineKeyboardButton(text=("👁️ إظهار" if prod["is_hidden"] else "🙈 إخفاء"), callback_data=f"adm_src3_ph:{prod['id']}", style=("success" if prod["is_hidden"] else "danger"))],
      [InlineKeyboardButton(text="🔙 عودة للمنتجات", callback_data="adm_src3_prods:0")],
  ])
  await safe_edit_or_send(message, text=f"📦 <b>إدارة منتج #{prod['id']} ({SOURCE_3_LABEL})</b>\n\n🌍 الدولة: <b>{html.escape(prod['country_name'] or prod['country_code'])}</b>\n🏳️ رمز الدولة: <code>{html.escape(prod['country_code'])}</code>\n🔢 الكود الرقمي (code_Num): <code>{html.escape(prod.get('code_num') or '—')}</code>\n📦 الكمية المتاحة: <b>{prod['qty']}</b>\n💵 سعر المورد (الأصلي): <b>{bp:.4f}$</b>\n🏷️ سعر البيع للعميل: <b>{rp:.2f}$</b>\n📈 الربح المحسوب تلقائياً: <b>{prof_p:.4f}$</b>\n⏸️ الحالة: <b>{'متوقف' if prod['is_paused'] else 'نشط'}</b> | 👁️ الظهور: <b>{'مخفي' if prod['is_hidden'] else 'ظاهر'}</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src3_pm:"))
async def admin_source3_product_manage(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  prod = await get_source3_product_by_id(int(c.data.split(":", 1)[1]))
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await _render_admin_src3_product_detail(c.message, prod)


@router.callback_query(F.data.startswith("adm_src3_pt:"))
async def admin_source3_product_toggle_pause(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source3_product_by_id(pid)
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  nv = not bool(prod["is_paused"])
  await db_execute("UPDATE source3_tglion_products SET is_paused=$1, updated_at=NOW()::TEXT WHERE id=$2", (nv, pid))
  await c.answer("⏸️ تم إيقاف المنتج." if nv else "▶️ تم إعادة تشغيل المنتج.", show_alert=True)
  await _render_admin_src3_product_detail(c.message, await get_source3_product_by_id(pid))


@router.callback_query(F.data.startswith("adm_src3_ph:"))
async def admin_source3_product_toggle_hide(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source3_product_by_id(pid)
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  nv = not bool(prod["is_hidden"])
  await db_execute("UPDATE source3_tglion_products SET is_hidden=$1, updated_at=NOW()::TEXT WHERE id=$2", (nv, pid))
  await c.answer("🙈 تم إخفاء المنتج عن العملاء." if nv else "👁️ تم إظهار المنتج للعملاء.", show_alert=True)
  await _render_admin_src3_product_detail(c.message, await get_source3_product_by_id(pid))


@router.callback_query(F.data.startswith("adm_src3_pr:"))
async def admin_source3_product_refresh_one(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source3_product_by_id(pid)
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  ok, live, err = await tglion_get_country_info(prod["country_code"])
  if not ok or not live:
    return await c.answer(f"❌ تعذر التحديث: {err}", show_alert=True)
  await db_execute("UPDATE source3_tglion_products SET country_name=$1, code_num=$2, qty=$3, base_price=$4, updated_at=NOW()::TEXT WHERE id=$5", (live["country_name"], live["code_num"], live["qty"], live["base_price"], pid))
  await c.answer("✅ تم تحديث بيانات الدولة من API.", show_alert=True)
  await _render_admin_src3_product_detail(c.message, await get_source3_product_by_id(pid))


@router.callback_query(F.data.startswith("adm_src3_pe:"))
async def admin_source3_edit_price_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  pid = int(c.data.split(":", 1)[1])
  prod = await get_source3_product_by_id(pid)
  if not prod:
    return await c.answer("⚠️ المنتج غير موجود.", show_alert=True)
  await state.update_data(edit_src3_prod_id=pid)
  await state.set_state(Source3AdminStates.waiting_for_retail_price)
  bp_txt = f"{(_format_decimal_4(prod['base_price']) or Decimal('0.0000')):.4f}"
  rp_txt = f"{(_format_decimal_2(prod['retail_price']) or Decimal('0.00')):.2f}"
  await safe_edit_or_send(c.message, text=f"✏️ <b>تعديل سعر البيع لـ {html.escape(prod['country_name'])} ({html.escape(prod['country_code'])})</b>\n\n💵 سعر المورد: <b>{bp_txt}$</b>\n🏷️ السعر الحالي: <b>{rp_txt}$</b>\n\nأرسل سعر البيع الجديد للعميل (مثال: <code>1.20</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb(f"adm_src3_pm:{pid}"))


@router.message(Source3AdminStates.waiting_for_retail_price)
async def admin_source3_edit_price_save(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  pid = (await state.get_data()).get("edit_src3_prod_id")
  if not pid:
    await state.clear()
    return await msg.reply("❌ تعذر تحديد المنتج.")
  np = _parse_retail_price_input(msg.text or "")
  if np is None:
    return await msg.reply("⚠️ أدخل رقماً صحيحاً أكبر من 0 (مثال: <code>1.20</code>).", parse_mode=ParseMode.HTML)
  await db_execute("UPDATE source3_tglion_products SET retail_price=$1, is_custom_price=TRUE, updated_at=NOW()::TEXT WHERE id=$2", (np, int(pid)))
  await state.clear()
  prod = await get_source3_product_by_id(int(pid))
  bp = _format_decimal_4(prod["base_price"]) if prod else Decimal("0.0000")
  prof_p = (np - bp).quantize(Decimal("0.0001"))
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 العودة للمنتج", callback_data=f"adm_src3_pm:{pid}", style="success")], [InlineKeyboardButton(text="🔙 إدارة المصدر الثالث", callback_data="adm_src3_menu")]])
  await msg.reply(f"✅ تم تحديث سعر البيع إلى <b>{np:.2f}$</b>\n💵 سعر المورد: <b>{bp:.4f}$</b> | 📈 الربح المحسوب: <b>{prof_p:.4f}$</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src3_orders:"))
async def admin_source3_orders_stats(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  page = int(c.data.split(":", 1)[1])
  tp = datetime.now().strftime("%Y-%m-%d") + "%"
  tr = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price),0) AS rev, COALESCE(SUM(profit),0) AS prof FROM source3_tglion_orders WHERE status='completed' AND refund_status='none'")
  dr = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price),0) AS rev, COALESCE(SUM(profit),0) AS prof FROM source3_tglion_orders WHERE status='completed' AND refund_status='none' AND created_at LIKE $1", (tp,))
  orders = await get_all_source3_orders()
  per_page = 8
  total_pages = max(1, (len(orders) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  d_cnt, t_cnt = (dr["cnt"] if dr else 0), (tr["cnt"] if tr else 0)
  d_rev, d_prof = (_format_decimal_2(dr["rev"]) if dr else Decimal("0.00")), (_format_decimal_2(dr["prof"]) if dr else Decimal("0.00"))
  t_rev, t_prof = (_format_decimal_2(tr["rev"]) if tr else Decimal("0.00")), (_format_decimal_2(tr["prof"]) if tr else Decimal("0.00"))
  lines = [
      f"📈 <b>طلبات وأرباح {SOURCE_3_LABEL}</b>\n",
      f"📅 اليوم: <b>{d_cnt}</b> طلب | مبيعات: <b>{d_rev:.2f}$</b> | ربح: <b>{d_prof:.2f}$</b>",
      f"📊 الإجمالي: <b>{t_cnt}</b> طلب | مبيعات: <b>{t_rev:.2f}$</b> | ربح: <b>{t_prof:.2f}$</b>\n",
      f"🧾 <b>الطلبات ({len(orders)}) — صفحة {page + 1}/{total_pages}:</b>",
  ]
  kb_rows = []
  for o in orders[page * per_page : (page + 1) * per_page]:
    icon = "✅" if o["status"] == "completed" else "⏳"
    orp = _format_decimal_2(o["retail_price"]) or Decimal("0.00")
    opp = _format_decimal_4(o["profit"]) or Decimal("0.0000")
    lines.append(f"{icon} #{o['id']} | <code>{o['user_id']}</code> | {o['country_code']} | {orp:.2f}$ (ربح: {opp:.4f}$)")
    kb_rows.append([InlineKeyboardButton(text=f"{icon} #{o['id']} | {o['country_code']} | {o['phone']}", callback_data=f"adm_src3_ov:{o['id']}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src3_orders:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src3_orders:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src3_menu")])
  await safe_edit_or_send(c.message, text="\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_src3_ov:"))
async def admin_source3_order_view(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  order = await get_source3_order_by_id(int(c.data.split(":", 1)[1]))
  if not order:
    return await c.answer("❌ الطلب غير موجود.", show_alert=True)
  t, m = _format_src3_order_card(order, is_admin_view=True)
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


# ====== Admin Source 1 Controls ======
@router.callback_query(F.data == "adm_src1_menu")
async def admin_source1_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  enabled = await is_source1_enabled()
  st_txt = "مفعّل ✅" if enabled else "معطّل ❌"
  cfg_list = await get_configured_source1_products()
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text=f"تبديل الحالة ({st_txt})", callback_data="adm_src1_toggle")],
      [InlineKeyboardButton(text=f"📦 المنتجات المحددة ({len(cfg_list)})", callback_data="adm_src1_products", style="success")],
      [InlineKeyboardButton(text="💰 عرض رصيد مصدر اول", callback_data="adm_src1_balance")],
      [InlineKeyboardButton(text="🌍 جلب الكتالوج والأسعار المصدرية", callback_data="adm_src1_catalog")],
      [InlineKeyboardButton(text="🏷️ إضافة / تحديد سعر بيع للعميل", callback_data="adm_src1_set_price_menu")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="admin_panel")],
  ])
  await safe_edit_or_send(c.message, text=f"⚙️ <b>إدارة {SOURCE_1_LABEL}</b>\n\nالحالة الحالية: <b>{st_txt}</b>\n📦 المنتجات المعروضة للبيع: <b>{len(cfg_list)}</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_src1_products")
async def admin_source1_products_list(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  products = await get_configured_source1_products()
  if not products:
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏷️ تحديد سعر بيع جديد", callback_data="adm_src1_set_price_menu", style="success")], [InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src1_menu")]])
    return await safe_edit_or_send(c.message, text=f"📦 <b>المنتجات المحددة في {SOURCE_1_LABEL}</b>\n\nلا توجد منتجات مضافة للبيع حالياً.", parse_mode=ParseMode.HTML, reply_markup=kb)
  lines, kb_rows = [f"📦 <b>المنتجات المحددة في {SOURCE_1_LABEL} ({len(products)})</b>", ""], []
  for p in products:
    code, sp, rp = p["country_code"], _format_decimal_2(p.get("source_price")), _format_decimal_2(p.get("retail_price"))
    lbl = format_country_display_ar(code)
    st = f"{sp:.2f}$" if sp is not None else "—"
    rt = f"{rp:.2f}$" if rp is not None else "—"
    lines.append(f"• {lbl} | مصدري: <b>{st}</b> | بيع: <b>{rt}</b>")
    kb_rows.append([InlineKeyboardButton(text=f"⚙️ {lbl} ({rt})", callback_data=f"adm_src1_manage:{code}", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src1_menu")])
  await safe_edit_or_send(c.message, text="\n".join(lines)[:3900], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_src1_manage:"))
async def admin_source1_manage_product(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  code = c.data.split(":", 1)[1].strip().upper()
  item = await get_source1_country_item(code)
  if not item:
    await c.answer("⚠️ هذا المنتج غير موجود أو تمت إزالته.", show_alert=True)
    return await admin_source1_products_list(c, state)
  sp, rp = _format_decimal_2(item.get("source_price")), _format_decimal_2(item.get("retail_price"))
  st = f"{sp:.2f}$" if sp is not None else "غير محدد"
  rt = f"{rp:.2f}$" if rp is not None else "غير محدد"
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✏️ تعديل سعر البيع", callback_data=f"adm_src1_edit:{code}", style="success")], [InlineKeyboardButton(text="🗑️ إزالة من المخزن (إخفاء عن العملاء)", callback_data=f"adm_src1_del:{code}", style="danger")], [InlineKeyboardButton(text="🔙 عودة للمنتجات", callback_data="adm_src1_products")]])
  await safe_edit_or_send(c.message, text=f"📦 <b>إدارة منتج: {format_country_display_ar(code)}</b>\n\n🌍 الرمز: <code>{code}</code>\n💵 السعر المصدري: <b>{st}</b>\n🏷️ سعر البيع الحالي: <b>{rt}</b>", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src1_edit:"))
async def admin_source1_edit_price_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  code = c.data.split(":", 1)[1].strip().upper()
  await state.update_data(edit_src1_code=code)
  await state.set_state(AdminSource1States.waiting_for_edit_price)
  await safe_edit_or_send(c.message, text=f"✏️ <b>تعديل سعر البيع لـ {format_country_display_ar(code)}</b>\n\nأرسل السعر الجديد للعميل الآن (مثال: <code>1.20</code>):", parse_mode=ParseMode.HTML, reply_markup=back_kb(f"adm_src1_manage:{code}"))


@router.message(AdminSource1States.waiting_for_edit_price)
async def admin_source1_edit_price_save(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  code = ((await state.get_data()).get("edit_src1_code") or "").strip().upper()
  if not code:
    await state.clear()
    return await msg.answer("❌ تعذر تحديد الدولة.")
  np = _parse_retail_price_input(msg.text or "")
  if np is None:
    return await msg.answer("⚠️ أدخل رقماً صحيحاً أكبر من 0 (مثال: <code>1.20</code>).", parse_mode=ParseMode.HTML)
  await set_source1_retail_price(code, np)
  await state.clear()
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 عرض المنتجات المحددة", callback_data="adm_src1_products", style="success")], [InlineKeyboardButton(text="🔙 إدارة مصدر اول", callback_data="adm_src1_menu")]])
  await msg.answer(f"✅ تم تحديث سعر البيع لـ {format_country_display_ar(code)} إلى <b>{np:.2f}$</b>.", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_src1_del:"))
async def admin_source1_delete_product(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  code = c.data.split(":", 1)[1].strip().upper()
  await remove_source1_product_from_store(code)
  await c.answer(f"🗑️ تمت إزالة {format_country_display_ar(code)} من المخزن.", show_alert=True)
  await admin_source1_products_list(c, state)


@router.callback_query(F.data == "adm_src1_toggle")
async def admin_source1_toggle(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ns = await set_source1_enabled(not await is_source1_enabled())
  await c.answer("تم تحديث الحالة." if ns else "تم التعطيل.", show_alert=True)
  await admin_source1_menu(c, state)


@router.callback_query(F.data == "adm_src1_balance")
async def admin_source1_balance(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, bs, ei = await fetch_source1_balance()
  await safe_edit_or_send(c.message, text=(f"⚠️ تعذر جلب الرصيد:\n{ei}" if not ok else f"💰 <b>رصيد {SOURCE_1_LABEL}</b>\n\nالرصيد: <b>{bs}</b> {ei}"), parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src1_menu"))


async def render_source1_catalog_page(message: Message, rows: List[Dict[str, Any]], page: int = 0, sync_warning: str = ""):
  per_page = 30
  total_pages = max(1, (len(rows) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  lines = [f"🌍 <b>كتالوج {SOURCE_1_LABEL} (الإجمالي: {len(rows)} دولة)</b>", f"📄 الصفحة: <b>{page + 1} / {total_pages}</b>"]
  if sync_warning:
    lines.append(f"⚠️ تنبيه التحديث: {sync_warning}")
  lines.append("")
  for r in rows[page * per_page : (page + 1) * per_page]:
    sp, rp = _format_decimal_2(r["source_price"]), _format_decimal_2(r["retail_price"])
    is_act = bool(r.get("is_active")) and rp is not None and rp > 0
    st = f"{sp:.2f}" if sp is not None else "—"
    rt = f"{rp:.2f}" if is_act else "غير محدد"
    lines.append(f"• {format_country_display_ar(r['country_code'])} | مصدري: <b>{st}</b> | بيع: <b>{rt}</b>")
  kb_rows, nav = [], []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_src1_cat_page:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_src1_cat_page:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data="adm_src1_menu")])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_src1_catalog")
async def admin_source1_catalog(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  ok, api_items, err = await fetch_source1_countries()
  if ok and api_items:
    await sync_source1_catalog_prices(api_items)
  rows = await get_admin_source1_catalog()
  if not ok and not rows:
    return await safe_edit_or_send(c.message, text=f"⚠️ تعذر جلب الكتالوج: {err}", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src1_menu"))
  if not rows:
    return await safe_edit_or_send(c.message, text="لا توجد بيانات دول متاحة حالياً.", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_src1_menu"))
  await render_source1_catalog_page(c.message, rows=rows, page=0, sync_warning=(err if not ok else ""))


@router.callback_query(F.data.startswith("adm_src1_cat_page:"))
async def admin_source1_catalog_page_cb(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  rows = await get_admin_source1_catalog()
  if not rows:
    return await c.answer("لا توجد بيانات دول متاحة حالياً.", show_alert=True)
  await render_source1_catalog_page(c.message, rows=rows, page=int(c.data.split(":", 1)[1]))


@router.callback_query(F.data == "adm_src1_set_price_menu")
async def admin_source1_set_price_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await state.set_state(AdminSource1States.waiting_for_retail_price)
  await safe_edit_or_send(c.message, text="🏷️ <b>إضافة / تحديد سعر البيع للعميل</b>\n\nأرسل رمز الدولة وسعر البيع مفصولين بمسافة، مثال:\n<code>CO 1.50</code>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ إلغاء", callback_data="adm_src1_cancel")]]))


@router.callback_query(F.data == "adm_src1_cancel")
async def admin_source1_cancel(c: CallbackQuery, state: FSMContext):
  await state.clear()
  await admin_source1_menu(c, state)


@router.message(AdminSource1States.waiting_for_retail_price)
async def admin_source1_save_retail_price(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  parts = (msg.text or "").strip().split()
  if len(parts) != 2:
    return await msg.answer("⚠️ الصيغة غير صحيحة. أرسل: <code>رمز_الدولة سعر_البيع</code> مثل <code>CO 1.50</code>", parse_mode=ParseMode.HTML)
  code, rp = parts[0].strip().upper(), _parse_retail_price_input(parts[1])
  if not code or rp is None:
    return await msg.answer("⚠️ تأكد من إدخال رمز دولة صالح وسعر بيع أكبر من 0.")
  await set_source1_retail_price(code, rp)
  await state.clear()
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📦 عرض المنتجات المحددة", callback_data="adm_src1_products", style="success")], [InlineKeyboardButton(text="🔙 العودة إلى إدارة مصدر اول", callback_data="adm_src1_menu")]])
  await msg.answer(f"✅ تم حفظ سعر البيع للدولة {format_country_display_ar(code)} بقيمة <b>{rp:.2f}$</b>.", reply_markup=kb, parse_mode=ParseMode.HTML)


# ====== Contact Us, Support, DM, Charge (Manual & TON) ======
@router.callback_query(F.data == "contact_us")
async def contact_us_menu(c: CallbackQuery):
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="📩 تواصل مباشرة (إرسال رسالة للإدارة)", callback_data="start_support_chat", style="success")],
      [InlineKeyboardButton(text="👤 الأول: @hattab7657", url="https://t.me/hattab7657"), InlineKeyboardButton(text="📥 الثاني: @mdirbot67", url="https://t.me/mdirbot67")],
      [InlineKeyboardButton(text="📥 الثالث: @hattab0033", url="https://t.me/hattab0033")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")],
  ])
  await safe_edit_or_send(c.message, text="📞 <b>تواصل معنا عبر تلجرام:</b>\n\nتواصل عبر تلجرام 👇👇\n\nاول 📥 مدير مباشرة ⏺\n@hattab7657\n\nالثاني 📥 (خادم)\n@mdirbot67\n\nالثالث 📥 (خادم)\n@hattab0033", parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "start_support_chat")
async def start_support_chat(c: CallbackQuery, state: FSMContext):
  await state.set_state(SupportStates.waiting_for_message)
  await safe_edit_or_send(c.message, text="📩 <b>هل تواجهون أي مشاكل أو لديكم أي اقتراحات أو طلبات؟</b>\n\nلا تترددوا في إرسالها إلينا، فنحن نرحب بآرائكم وملاحظاتكم ونسعى دائماً إلى تحسين خدماتنا وتلبية احتياجاتكم. ❤️\n\n✍️ أرسل رسالتك الآن وسيقوم الفريق بالرد عليك:", parse_mode=ParseMode.HTML, reply_markup=back_kb("contact_us"))


@router.message(SupportStates.waiting_for_message)
async def process_user_support_message(msg: Message, state: FSMContext):
  uid, uname, text = msg.from_user.id, msg.from_user.username or "NoUsername", msg.text
  await state.clear()
  await msg.reply("✅ تم إرسال رسالتك إلى الإدارة بنجاح. سيتم الرد عليك قريباً!", reply_markup=main_kb(uid))
  await send_audit_log(uid, "رسالة دعم فني (مكتملة)", f"📩 أرسل رسالة للإدارة:\n<blockquote>{text}</blockquote>")
  akb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💬 الرد على المستخدم", callback_data=f"reply_user:{uid}", style="success")]])
  for adm in get_all_admin_ids():
    try:
      await bot.send_message(adm, f"📩 <b>رسالة دعم جديدة من مستخدم:</b>\n\n👤 المستخدم: <code>{uid}</code> (@{uname})\n💬 النص:\n{text}", parse_mode=ParseMode.HTML, reply_markup=akb)
    except Exception:
      pass


@router.callback_query(F.data.startswith("reply_user:"))
async def admin_start_reply(c: CallbackQuery, state: FSMContext):
  if not is_admin(c.from_user.id):
    return
  await state.update_data(target_uid=int(c.data.split(":")[1]))
  await state.set_state(AdminReplyStates.waiting_for_reply_text)
  await c.message.answer("✍️ أرسل نص الرد ليتم إرساله إلى المستخدم:")
  await c.answer()


@router.message(AdminReplyStates.waiting_for_reply_text)
async def admin_send_reply(msg: Message, state: FSMContext):
  if not is_admin(msg.from_user.id):
    return
  target_uid = (await state.get_data())["target_uid"]
  reply_text = msg.text
  await state.clear()
  try:
    await bot.send_message(target_uid, f"💬 <b>رد من الإدارة:</b>\n\n{reply_text}", parse_mode=ParseMode.HTML)
    await msg.reply("✅ تم إرسال الرد للمستخدم بنجاح.")
    await send_audit_log(target_uid, "رد الإدارة على الدعم", f"💬 رد الأدمن <code>{msg.from_user.id}</code>:\n<blockquote>{reply_text}</blockquote>")
  except Exception as e:
    await msg.reply(f"❌ تعذر إرسال الرد للمستخدم: {e}")


@router.callback_query(F.data == "admin_dm_start")
async def admin_dm_start_cb(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_users"):
    return
  await state.set_state(AdminDirectMessageStates.waiting_for_target_id)
  await safe_edit_or_send(c.message, text="✉️ <b>مراسلة مستخدم خاص بـ ID</b>\n\n🆔 أدخل المعرف الرقمي (ID) للمستخدم الذي تريد إرسال رسالة خاصة إليه:", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))


@router.message(AdminDirectMessageStates.waiting_for_target_id)
async def admin_dm_get_target_id(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_users"):
    return
  try:
    target_uid = int(msg.text.strip())
  except ValueError:
    return await msg.reply("❌ يرجى إدخال رقم ID صحيح (أرقام فقط).", reply_markup=back_kb("admin_panel"))
  await state.update_data(dm_target_uid=target_uid)
  await state.set_state(AdminDirectMessageStates.waiting_for_message)
  await msg.reply(f"✍️ أرسل الآن نص الرسالة أو الصورة أو الملف الذي تريد إرساله إلى المستخدم <code>{target_uid}</code>:", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))


@router.message(AdminDirectMessageStates.waiting_for_message)
async def admin_dm_send_message(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_users"):
    return
  target_uid = (await state.get_data()).get("dm_target_uid")
  sender_admin_id = msg.from_user.id
  await state.clear()
  if not target_uid:
    return await msg.reply("❌ حدث خطأ في تحديد المستخدم.", reply_markup=back_kb("admin_panel"))
  rkb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💬 الرد على هذه الرسالة", callback_data=f"reply_to_admin:{sender_admin_id}", style="success")]])
  try:
    header = "📩 <b>رسالة خاصة من الإدارة:</b>\n\n"
    if msg.text:
      await bot.send_message(target_uid, f"{header}{msg.text}", parse_mode=ParseMode.HTML, reply_markup=rkb)
    elif msg.photo:
      await bot.send_photo(target_uid, photo=msg.photo[-1].file_id, caption=(f"{header}{msg.caption}" if msg.caption else header.strip()), parse_mode=ParseMode.HTML, reply_markup=rkb)
    elif msg.document:
      await bot.send_document(target_uid, document=msg.document.file_id, caption=(f"{header}{msg.caption}" if msg.caption else header.strip()), parse_mode=ParseMode.HTML, reply_markup=rkb)
    else:
      await msg.copy_to(chat_id=target_uid, reply_markup=rkb)
    await msg.reply(f"✅ تم إرسال الرسالة الخاصة إلى المستخدم <code>{target_uid}</code> بنجاح وبإمكانه الرد عليك.", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))
    preview = msg.text or msg.caption or f"[{msg.content_type}]"
    await send_audit_log(target_uid, "رسالة خاصة من الإدارة ✉️", f"👮‍♂️ أرسل الأدمن <code>{sender_admin_id}</code> رسالة خاصة للمستخدم:\n<blockquote>{preview}</blockquote>")
  except Exception as e:
    await msg.reply(f"❌ تعذر إرسال الرسالة إلى المستخدم <code>{target_uid}</code>:\n<code>{e}</code>", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))


@router.callback_query(F.data.startswith("reply_to_admin:"))
async def user_start_reply_to_admin(c: CallbackQuery, state: FSMContext):
  await state.update_data(reply_admin_id=int(c.data.split(":", 1)[1]))
  await state.set_state(UserReplyToAdminStates.waiting_for_reply)
  await c.message.answer("✍️ اكتب ردك الآن وسيتم إرساله مباشرة إلى الإدارة:", reply_markup=back_kb("main_menu"))
  await c.answer()


@router.message(UserReplyToAdminStates.waiting_for_reply)
async def user_send_reply_to_admin(msg: Message, state: FSMContext):
  admin_id = (await state.get_data()).get("reply_admin_id")
  uid, uname = msg.from_user.id, msg.from_user.username or "NoUsername"
  await state.clear()
  recipients = [admin_id] if admin_id else get_all_admin_ids()
  arkb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✉️ مراسلة المستخدم مجدداً", callback_data="admin_dm_start", style="success")]])
  delivered = False
  for adm in recipients:
    if not adm:
      continue
    try:
      header = f"💬 <b>رد جديد من المستخدم</b> <code>{uid}</code> (@{uname}):\n\n"
      if msg.text:
        await bot.send_message(adm, f"{header}{msg.text}", parse_mode=ParseMode.HTML, reply_markup=arkb)
      elif msg.photo:
        await bot.send_photo(adm, photo=msg.photo[-1].file_id, caption=(f"{header}{msg.caption}" if msg.caption else header.strip()), parse_mode=ParseMode.HTML, reply_markup=arkb)
      elif msg.document:
        await bot.send_document(adm, document=msg.document.file_id, caption=(f"{header}{msg.caption}" if msg.caption else header.strip()), parse_mode=ParseMode.HTML, reply_markup=arkb)
      else:
        await msg.copy_to(chat_id=adm, reply_markup=arkb)
      delivered = True
    except Exception:
      pass
  if delivered:
    await msg.reply("✅ تم إرسال ردك إلى الإدارة بنجاح!", reply_markup=main_kb(uid))
    preview = msg.text or msg.caption or f"[{msg.content_type}]"
    await send_audit_log(uid, "رد المستخدم على رسالة الإدارة 💬", f"💬 رد المستخدم على رسالة الإدارة:\n<blockquote>{preview}</blockquote>")
  else:
    await msg.reply("❌ تعذر إيصال الرد حالياً، حاول مرة أخرى.", reply_markup=main_kb(uid))


@router.callback_query(F.data == "charge_menu")
async def charge_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="🟢 شحن عبر شامكەش (يدوي)", callback_data="manual_deposit_start", style="success")],
      [InlineKeyboardButton(text="💎 شحن عبر الرقمية TON", callback_data="ton_charge_info", style="primary")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")],
  ])
  await safe_edit_or_send(c.message, text="💳 اختر طريقة الشحن:", reply_markup=kb)


@router.callback_query(F.data == "ton_charge_info")
async def ton_charge_info(c: CallbackQuery, state: FSMContext):
  await state.clear()
  ton_text = "💎 <b>شحن عبر العملات الرقمية TON</b>\n\nتأكد حسابنا قبل أن تدفع.\n\nإيداع عملات رقمية 📥\n\n💱 <b>العملة:</b> USDT\n🪩 <b>الشبكة:</b> USDT-The Open Network (TON)\n\n🔗 <b>عنوان الإيداع:</b>\n<code>UQAYw00KDTVyJYu4pKyEJUxTwczX7cQ5xDs8ipnCpOOOzi3g</code>\n\n⚠️ <b>الحد الأدنى للإيداع:</b> 0.01 USDT\n💡 تأكد من إرسال مبلغ أكبر من 0.01 USDT\n⏳ <b>وقت العملة:</b> 60:00 دقيقة\n\n⚠️ تأكد من اختيار الشبكة الصحيحة لتجنب ضياع الأموال.\n⚠️ المعاملات من محافظ خارجية قد تستغرق 5-15 دقيقة للوصول."
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="📋 نسخ العنوان", copy_text=CopyTextButton(text="UQAYw00KDTVyJYu4pKyEJUxTwczX7cQ5xDs8ipnCpOOOzi3g"), style="primary")],
      [InlineKeyboardButton(text="ارسلت مبلغي", callback_data="ton_sent_amount", style="success")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="charge_menu", style="primary")],
  ])
  await safe_edit_or_send(c.message, text=ton_text, parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "ton_sent_amount")
async def ton_sent_amount_start(c: CallbackQuery, state: FSMContext):
  await state.set_state(TonDepositStates.waiting_for_amount)
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="اكتب مبلغك بالرقم ✏️", callback_data="noop", style="primary")],
      [InlineKeyboardButton(text="🔙 عودة", callback_data="ton_charge_info", style="danger")],
  ])
  await safe_edit_or_send(
      c.message,
      text="💎 <b>تأكيد إيداع TON</b>\n\nأدخل المبلغ الذي أرسلته بالأرقام فقط (مثال: <code>10</code> أو <code>5.5</code>) ثم اضغط إرسال:",
      parse_mode=ParseMode.HTML,
      reply_markup=kb,
  )


@router.message(TonDepositStates.waiting_for_amount)
async def ton_deposit_amount_process(msg: Message, state: FSMContext):
  try:
    amount = float((msg.text or "").strip().replace(",", "."))
    if amount <= 0:
      raise ValueError
  except ValueError:
    return await msg.reply("❌ يرجى كتابة المبلغ بالأرقام فقط (أكبر من صفر)، مثال: <code>10</code> أو <code>5.5</code>", parse_mode=ParseMode.HTML)
  uid = msg.from_user.id
  uname = msg.from_user.username or "NoUsername"
  fname = msg.from_user.full_name or "غير معروف"
  date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  conn, fp = await _acquire_conn()
  try:
    row = await conn.fetchrow("INSERT INTO ton_deposits (user_id, amount, status, date) VALUES ($1, $2, 'pending', $3) RETURNING id", uid, amount, date_str)
    dep_id = int(row["id"])
  finally:
    await _release_conn(conn, fp)
  await state.clear()
  await msg.reply("✅ <b>تم إرسال طلب الشحن عبر TON إلى الإدارة بنجاح!</b>\n\n⏳ سيتم مراجعة طلبك وإشعارك فور القبول أو الرفض.", parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))
  await send_audit_log(uid, "طلب شحن رصيد (TON)", f"💎 المبلغ المرسل: <b>{amount:.2f}$</b>\n🔖 رقم الطلب: <code>#{dep_id}</code>\n📌 الحالة: قيد المراجعة")
  akb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="✅ قبول وشحن الرصيد", callback_data=f"ton_acc:{dep_id}", style="success"), InlineKeyboardButton(text="❌ رفض", callback_data=f"ton_rej:{dep_id}", style="danger")]
  ])
  admin_text = (
      f"💎 <b>طلب شحن رصيد جديد (TON) #{dep_id}</b>\n\n"
      f"👤 الاسم: <b>{html.escape(fname)}</b>\n"
      f"🆔 المعرف: <code>{uid}</code> (@{html.escape(uname)})\n"
      f"💵 المبلغ: <b>{amount:.2f}$</b>\n"
      f"🕒 التاريخ: <code>{date_str}</code>"
  )
  for adm in get_all_admin_ids():
    if has_admin_perm(adm, "manage_deposits"):
      try:
        await bot.send_message(adm, admin_text, parse_mode=ParseMode.HTML, reply_markup=akb)
      except Exception:
        pass


@router.callback_query(F.data.startswith("ton_acc:") | F.data.startswith("ton_rej:"))
async def admin_ton_deposit_decision(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_deposits"):
    return await c.answer("غير مسموح", show_alert=True)
  action, dep_id_str = c.data.split(":", 1)
  dep_id = int(dep_id_str)
  dep = await db_fetchone("SELECT user_id, amount, status FROM ton_deposits WHERE id=$1", (dep_id,))
  if not dep or dep["status"] != "pending":
    return await c.answer("تمت معالجة هذا الطلب مسبقاً أو غير موجود.", show_alert=True)
  uid, amount = int(dep["user_id"]), float(dep["amount"])
  if action == "ton_acc":
    await db_execute("UPDATE ton_deposits SET status='completed' WHERE id=$1", (dep_id,))
    await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (amount, uid))
    await notify_balance_change(uid, amount, f"شحن رصيد TON #{dep_id}")
    await c.message.edit_text(c.message.html_text + "\n\n<b>✅ تم قبول الطلب وشحن الرصيد بنجاح.</b>", parse_mode=ParseMode.HTML)
    await send_audit_log(uid, "قبول شحن TON ✅", f"💵 تمت إضافة: <b>+{amount:.2f}$</b>\n🔖 طلب رقم: <code>#{dep_id}</code>\n👮‍♂️ بواسطة الأدمن: <code>{c.from_user.id}</code>")
    try:
      await bot.send_message(uid, f"🎉 <b>تم قبول طلب الشحن عبر TON الخاص بك!</b>\n\n💰 تمت إضافة <b>{amount:.2f}$</b> إلى رصيدك بنجاح.", parse_mode=ParseMode.HTML)
    except Exception:
      pass
  else:
    await db_execute("UPDATE ton_deposits SET status='rejected' WHERE id=$1", (dep_id,))
    await c.message.edit_text(c.message.html_text + "\n\n<b>❌ تم رفض الطلب ولم يتم شحن الرصيد.</b>", parse_mode=ParseMode.HTML)
    await send_audit_log(uid, "رفض شحن TON ❌", f"🔖 طلب رقم: <code>#{dep_id}</code> (المبلغ: {amount:.2f}$)\n👮‍♂️ بواسطة الأدمن: <code>{c.from_user.id}</code>")
    try:
      await bot.send_message(uid, f"❌ <b>عذراً، تم رفض طلب الشحن عبر TON الخاص بك</b> بمبلغ <b>{amount:.2f}$</b>.", parse_mode=ParseMode.HTML)
    except Exception:
      pass
  await c.answer()


@router.callback_query(F.data == "manual_deposit_start")
async def manual_deposit_start(c: CallbackQuery, state: FSMContext):
  await state.set_state(ManualDepositStates.waiting_for_txid)
  text = f"🟢 <b>شحن الرصيد عبر شامكەش (يدوي)</b>\n\n⚠️ <b>تنبيه هام جداً:</b>\nقبل إتمام وتحويل المبلغ، تأكد جيداً من صحة حساب الشامكەش الخاص بنا أدناه. في حال أرسلت إلى جهة أخرى فنحن غير مسؤولين تماماً.\n\n💳 <b>حساب الشامكەش الخاص بنا:</b>\n<code>{MANUAL_WALLET}</code>\n\n📝 يرجى إرسال <b>رقم العملية (9 أرقام)</b> الآن:\n*(ملاحظة: يجب أن يكون 9 خانات ، ولا يقبل الأرقام المتطابقة مثل 111111111)*"
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📋 نسخ الحساب", copy_text=CopyTextButton(text=MANUAL_WALLET), style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="charge_menu", style="primary")]])
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=kb)


@router.message(ManualDepositStates.waiting_for_txid)
async def manual_deposit_txid(msg: Message, state: FSMContext):
  txid = msg.text.strip()
  if not re.fullmatch(r"\d{9}", txid) or len(set(txid)) == 1:
    return await msg.reply("❌ <b>رقم العملية غير صالح!</b>\n\n• يجب أن يتكون من <b>9 أرقام بالضبط</b>.\n• لا يتم قبول الأرقام المتطابقة بالكامل (مثل 111111111).\n\nيرجى إرسال رقم العملية الصحيح:", parse_mode=ParseMode.HTML)
  if await db_fetchone("SELECT id FROM manual_deposits WHERE txid=$1", (txid,)):
    return await msg.reply("❌ رقم العملية هذا تم استخدامه مسبقاً! يرجى التحقق.")
  await state.update_data(txid=txid)
  await state.set_state(ManualDepositStates.waiting_for_amount)
  await msg.reply("💰 أدخل المبلغ الذي قمت بتحويله ($):", reply_markup=back_kb("charge_menu"))


@router.message(ManualDepositStates.waiting_for_amount)
async def manual_deposit_amount(msg: Message, state: FSMContext):
  try:
    amount = float(msg.text.strip())
    if amount <= 0:
      raise ValueError
  except ValueError:
    return await msg.reply("❌ يرجى إدخال مبلغ صحيح أكبر من صفر.")
  txid, uid, uname, date_str = (await state.get_data())["txid"], msg.from_user.id, msg.from_user.username or "NoUsername", datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  await db_execute("INSERT INTO manual_deposits (user_id, txid, amount, status, date) VALUES ($1, $2, $3, 'pending', $4)", (uid, txid, amount, date_str))
  await state.clear()
  await msg.reply("✅ <b>تم إرسال طلب الشحن بنجاح!</b>\n\n⏳ سيتم مراجعة الطلب من قبل الإدارة واعتماده في أقرب وقت.", parse_mode=ParseMode.HTML, reply_markup=main_kb(uid))
  await send_audit_log(uid, "طلب شحن رصيد مكتمل (شامكەش)", f"💵 المبلغ المطلوب: <b>{amount:.2f}$</b>\n🔢 رقم العملية: <code>{txid}</code>\n📌 الحالة: قيد المراجعة")
  akb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ قوبل", callback_data=f"dep_acc:{uid}:{amount}:{txid}", style="success"), InlineKeyboardButton(text="❌ رُفض", callback_data=f"dep_rej:{uid}:{txid}", style="danger")]])
  for adm in get_all_admin_ids():
    if has_admin_perm(adm, "manage_deposits"):
      try:
        await bot.send_message(adm, f"📥 <b>طلب شحن رصيد جديد (شامكەش)</b>\n\n👤 المستخدم: <code>{uid}</code> (@{uname})\n💵 المبلغ: <b>{amount}$</b>\n🔢 رقم العملية (TXID): <code>{txid}</code>\n🕒 التاريخ: {date_str}", parse_mode=ParseMode.HTML, reply_markup=akb)
      except Exception:
        pass


@router.callback_query(F.data.startswith("dep_acc:") | F.data.startswith("dep_rej:"))
async def admin_deposit_decision(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_deposits"):
    return await c.answer("غير مسموح", show_alert=True)
  parts = c.data.split(":")
  action, uid, txid = parts[0], int(parts[1]), parts[-1]
  dep = await db_fetchone("SELECT status FROM manual_deposits WHERE txid=$1", (txid,))
  if not dep or dep[0] != "pending":
    return await c.answer("تم معالجة هذا الطلب مسبقاً أو غير موجود.", show_alert=True)
  if action == "dep_acc":
    amount = float(parts[2])
    await db_execute("UPDATE manual_deposits SET status='completed' WHERE txid=$1", (txid,))
    await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (amount, uid))
    await notify_balance_change(uid, amount, f"شحن رصيد شامكەش ({txid})")
    await c.message.edit_text(c.message.html_text + "\n\n<b>✅ تم قبول الطلب وشحن الرصيد بنجاح.</b>", parse_mode=ParseMode.HTML)
    await send_audit_log(uid, "قبول شحن رصيد ✅", f"💵 تمت إضافة: <b>+{amount:.2f}$</b>\n🔢 رقم العملية: <code>{txid}</code>\n👮‍♂️ بواسطة الأدمن: <code>{c.from_user.id}</code>")
    try:
      await bot.send_message(uid, f"🎉 <b>تم قبول طلب الشحن الخاص بك!</b>\n\n💰 تمت إضافة <b>{amount}$</b> لرصيدك.", parse_mode=ParseMode.HTML)
    except Exception:
      pass
  else:
    await db_execute("UPDATE manual_deposits SET status='rejected' WHERE txid=$1", (txid,))
    await c.message.edit_text(c.message.html_text + "\n\n<b>❌ تم رفض الطلب.</b>", parse_mode=ParseMode.HTML)
    await send_audit_log(uid, "رفض شحن رصيد ❌", f"🔢 رقم العملية المرفوضة: <code>{txid}</code>\n👮‍♂️ بواسطة الأدمن: <code>{c.from_user.id}</code>")
    try:
      await bot.send_message(uid, f"❌ <b>عذراً، تم رفض طلب الشحن الخاص بك</b> برقم العملية <code>{txid}</code>.", parse_mode=ParseMode.HTML)
    except Exception:
      pass
  await c.answer()# ====== General Check (فحص عام) Helpers & Handlers ======
ADMIN_PERM_LABELS = {
    "view_stats": "🔍 الفحص العام والإحصائيات",
    "manage_users": "👥 إدارة المستخدمين والرسائل",
    "manage_deposits": "💳 قبول/رفض الإيداعات",
    "manage_sources": "⚙️ إدارة المصادر والأقسام",
    "manage_admins": "👨‍💼 إدارة المشرفين",
}


def _xml_escape(val: Any) -> str:
  s = str(val if val is not None else "")
  s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
  return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")


def _col_letter(col_idx: int) -> str:
  res = ""
  while col_idx > 0:
    col_idx, rem = divmod(col_idx - 1, 26)
    res = chr(65 + rem) + res
  return res


def build_xlsx_bytes(sheets: List[Tuple[str, List[str], List[List[Any]]]]) -> bytes:
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
    ct_overrides = ['<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
    wb_sheets = []
    wb_rels = []
    for idx, (sheet_name, headers, rows) in enumerate(sheets, start=1):
      safe_name = _xml_escape(sheet_name[:31] or f"Sheet{idx}")
      ct_overrides.append(f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
      wb_sheets.append(f'<sheet name="{safe_name}" sheetId="{idx}" r:id="rId{idx}"/>')
      wb_rels.append(f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{idx}.xml"/>')
      xml_rows = []
      all_rows = [headers] + rows
      for r_i, row in enumerate(all_rows, start=1):
        cells = []
        for c_i, val in enumerate(row, start=1):
          ref = f"{_col_letter(c_i)}{r_i}"
          if isinstance(val, (int, float)) and not isinstance(val, bool) and r_i > 1:
            cells.append(f'<c r="{ref}" t="n"><v>{val}</v></c>')
          else:
            cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{_xml_escape(val)}</t></is></c>')
        xml_rows.append(f'<row r="{r_i}">{"".join(cells)}</row>')
      sheet_xml = (
          '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
          f'<sheetData>{"".join(xml_rows)}</sheetData>'
          '</worksheet>'
      )
      zf.writestr(f"xl/worksheets/sheet{idx}.xml", sheet_xml.encode("utf-8"))
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'{"".join(ct_overrides)}</Types>'
    )
    rels_root = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{"".join(wb_sheets)}</sheets></workbook>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'{"".join(wb_rels)}</Relationships>'
    )
    zf.writestr("[Content_Types].xml", content_types.encode("utf-8"))
    zf.writestr("_rels/.rels", rels_root.encode("utf-8"))
    zf.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
    zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels.encode("utf-8"))
  return buf.getvalue()


async def _get_period_metrics(date_prefix: str) -> Dict[str, Any]:
  like_pat = f"{date_prefix}%"
  new_users_row = await db_fetchone("SELECT COUNT(*) AS cnt FROM users WHERE created_at LIKE $1", (like_pat,))
  orders_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(price), 0) AS rev FROM orders WHERE REPLACE(date, '/', '-') LIKE $1", (like_pat,))
  sham_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS s FROM manual_deposits WHERE status='completed' AND REPLACE(date, '/', '-') LIKE $1", (like_pat,))
  ton_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS s FROM ton_deposits WHERE status='completed' AND REPLACE(date, '/', '-') LIKE $1", (like_pat,))
  s1_cost_row = await db_fetchone(
      "SELECT COALESCE(SUM(c.source_price), 0) AS cost FROM provider_source_orders o "
      "LEFT JOIN provider_source_catalog c ON c.source_key=o.source_key AND c.country_code=o.country_code "
      "WHERE o.source_key=$1 AND o.status='completed' AND o.created_at LIKE $2",
      (SOURCE_1_KEY, like_pat),
  )
  s2_cost_row = await db_fetchone("SELECT COALESCE(SUM(base_price), 0) AS cost FROM tartuosi_s2_orders WHERE status='completed' AND refund_status='none' AND created_at LIKE $1", (like_pat,))
  s3_cost_row = await db_fetchone("SELECT COALESCE(SUM(base_price), 0) AS cost FROM source3_tglion_orders WHERE status='completed' AND refund_status='none' AND created_at LIKE $1", (like_pat,))
  sales_rev = float(orders_row["rev"] or 0.0) if orders_row else 0.0
  deposits_sum = (float(sham_row["s"] or 0.0) if sham_row else 0.0) + (float(ton_row["s"] or 0.0) if ton_row else 0.0)
  deposits_cnt = (int(sham_row["cnt"] or 0) if sham_row else 0) + (int(ton_row["cnt"] or 0) if ton_row else 0)
  api_cost = (
      (float(s1_cost_row["cost"] or 0.0) if s1_cost_row else 0.0)
      + (float(s2_cost_row["cost"] or 0.0) if s2_cost_row else 0.0)
      + (float(s3_cost_row["cost"] or 0.0) if s3_cost_row else 0.0)
  )
  return {
      "new_users": int(new_users_row["cnt"] or 0) if new_users_row else 0,
      "orders_cnt": int(orders_row["cnt"] or 0) if orders_row else 0,
      "sales_rev": sales_rev,
      "deposits_sum": deposits_sum,
      "deposits_cnt": deposits_cnt,
      "api_cost": api_cost,
      "net_profit": sales_rev - api_cost,
  }


async def _get_general_check_metrics() -> Dict[str, Any]:
  today_prefix = datetime.now().strftime("%Y-%m-%d")
  active_cutoff = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
  tot_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(balance), 0) AS bal FROM users")
  pos_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(balance), 0) AS bal FROM users WHERE COALESCE(balance, 0) > 0")
  zero_row = await db_fetchone("SELECT COUNT(*) AS cnt FROM users WHERE COALESCE(balance, 0) <= 0")
  act_row = await db_fetchone("SELECT COUNT(*) AS cnt FROM users WHERE last_active IS NOT NULL AND last_active >= $1", (active_cutoff,))
  total_users = int(tot_row["cnt"] or 0) if tot_row else 0
  active_users = int(act_row["cnt"] or 0) if act_row else 0
  today_m = await _get_period_metrics(today_prefix)
  return {
      "total_users": total_users,
      "total_balance": float(tot_row["bal"] or 0.0) if tot_row else 0.0,
      "pos_count": int(pos_row["cnt"] or 0) if pos_row else 0,
      "pos_balance": float(pos_row["bal"] or 0.0) if pos_row else 0.0,
      "zero_count": int(zero_row["cnt"] or 0) if zero_row else 0,
      "active_users": active_users,
      "inactive_users": max(0, total_users - active_users),
      "today": today_m,
  }


@router.callback_query(F.data == "adm_gc_menu")
async def admin_general_check_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return await c.answer("غير مسموح", show_alert=True)
  m = await _get_general_check_metrics()
  td = m["today"]
  bn_icon = "🟢 مفعّل" if balance_notify_cache else "🔴 معطّل"
  text = (
      f"🔍 <b>فحص عام — لوحة الإحصائيات الشاملة</b>\n\n"
      f"👥 إجمالي العملاء: <b>{m['total_users']}</b>\n"
      f"🟢 مسجلون اليوم: <b>{td['new_users']}</b>\n"
      f"🟡 العملاء النشطون (7 أيام): <b>{m['active_users']}</b>\n"
      f"🔴 غير النشطين: <b>{m['inactive_users']}</b>\n\n"
      f"💰 عملاء لديهم رصيد: <b>{m['pos_count']}</b> (إجمالي: <b>{m['pos_balance']:.2f}$</b>)\n"
      f"⚪ عملاء رصيدهم صفر: <b>{m['zero_count']}</b>\n"
      f"💵 مجموع أرصدة جميع العملاء: <b>{m['total_balance']:.2f}$</b>\n\n"
      f"📈 مبيعات اليوم: <b>{td['sales_rev']:.2f}$</b> ({td['orders_cnt']} طلب)\n"
      f"📉 مصروفات وإيرادات اليوم:\n"
      f"   • إيرادات الإيداع اليوم: <b>+{td['deposits_sum']:.2f}$</b> ({td['deposits_cnt']} عملية)\n"
      f"   • تكلفة المزودين اليوم (المصروف): <b>-{td['api_cost']:.2f}$</b>\n"
      f"   • صافي ربح المبيعات اليوم: <b>{td['net_profit']:.2f}$</b>"
  )
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text=f"💰 عملاء برصيد ({m['pos_count']})", callback_data="adm_gc_list:pos:0", style="success"), InlineKeyboardButton(text=f"⚪ رصيد صفر ({m['zero_count']})", callback_data="adm_gc_list:zero:0", style="primary")],
      [InlineKeyboardButton(text=f"🟡 النشطون ({m['active_users']})", callback_data="adm_gc_list:active:0", style="success"), InlineKeyboardButton(text=f"🔴 غير النشطين ({m['inactive_users']})", callback_data="adm_gc_list:inactive:0", style="danger")],
      [InlineKeyboardButton(text="🔍 بحث (ID / اسم / هاتف)", callback_data="adm_gc_search", style="primary")],
      [InlineKeyboardButton(text="📊 تقارير يومي/شهري/سنوي", callback_data="adm_gc_reports", style="primary"), InlineKeyboardButton(text="🏆 الأكثر تداولاً", callback_data="adm_gc_top", style="success")],
      [InlineKeyboardButton(text="🧮 تحليل الدخل والمصروف", callback_data="adm_gc_finance", style="primary"), InlineKeyboardButton(text="📥 تصدير Excel / CSV", callback_data="adm_gc_export", style="success")],
      [InlineKeyboardButton(text=f"🔔 إشعار الرصيد: {bn_icon}", callback_data="adm_gc_bal_notify", style="primary"), InlineKeyboardButton(text="👨‍💼 إدارة المشرفين", callback_data="adm_gc_admins", style="danger")],
      [InlineKeyboardButton(text="🔄 تحديث", callback_data="adm_gc_menu", style="success"), InlineKeyboardButton(text="🔙 عودة", callback_data="admin_panel", style="primary")],
  ])
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=kb)


async def _render_gc_user_list(message: Message, kind: str, page: int = 0):
  active_cutoff = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
  titles = {
      "pos": "💰 العملاء الذين لديهم رصيد",
      "zero": "⚪ العملاء الذين رصيدهم صفر",
      "active": "🟡 العملاء النشطون (آخر 7 أيام)",
      "inactive": "🔴 العملاء غير النشطين",
  }
  if kind == "pos":
    rows = await db_fetchall("SELECT user_id, username, full_name, balance FROM users WHERE COALESCE(balance, 0) > 0 ORDER BY balance DESC")
  elif kind == "zero":
    rows = await db_fetchall("SELECT user_id, username, full_name, balance FROM users WHERE COALESCE(balance, 0) <= 0 ORDER BY user_id DESC")
  elif kind == "active":
    rows = await db_fetchall("SELECT user_id, username, full_name, balance FROM users WHERE last_active IS NOT NULL AND last_active >= $1 ORDER BY last_active DESC", (active_cutoff,))
  else:
    rows = await db_fetchall("SELECT user_id, username, full_name, balance FROM users WHERE last_active IS NULL OR last_active < $1 ORDER BY user_id DESC", (active_cutoff,))
  if not rows:
    return await safe_edit_or_send(message, text=f"{titles.get(kind, 'القائمة')}\n\nلا يوجد عملاء في هذه القائمة.", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_gc_menu"))
  per_page = 12
  total_pages = max(1, (len(rows) + per_page - 1) // per_page)
  page = max(0, min(page, total_pages - 1))
  chunk = rows[page * per_page : (page + 1) * per_page]
  lines = [f"<b>{titles.get(kind, 'القائمة')} ({len(rows)}) — صفحة {page + 1}/{total_pages}</b>", ""]
  kb_rows = []
  for r in chunk:
    uid = r["user_id"]
    bal = float(r["balance"] or 0.0)
    tag = f"@{r['username']}" if r["username"] else (r["full_name"] or "بدون اسم")
    lines.append(f"• <code>{uid}</code> | {html.escape(str(tag)[:20])} | 💰 <b>{bal:.2f}$</b>")
    kb_rows.append([InlineKeyboardButton(text=f"{uid} | {str(tag)[:16]} | {bal:.2f}$", callback_data=f"adm_gc_u:{uid}:{kind}", style="primary")])
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"adm_gc_list:{kind}:{page - 1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"adm_gc_list:{kind}:{page + 1}", style="success"))
  if nav:
    kb_rows.append(nav)
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للفحص العام", callback_data="adm_gc_menu")])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_gc_list:"))
async def admin_gc_list_cb(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  parts = c.data.split(":")
  kind, page = parts[1], int(parts[2])
  await _render_gc_user_list(c.message, kind, page)


async def _render_gc_user_detail(target_msg: Message, uid: int, viewer_uid: int, back_cb: str = "adm_gc_menu", is_reply: bool = False):
  u_row = await db_fetchone("SELECT * FROM users WHERE user_id=$1", (uid,))
  if not u_row:
    txt = f"❌ لم يتم العثور على العميل <code>{uid}</code>."
    return await (target_msg.reply(txt, parse_mode=ParseMode.HTML, reply_markup=back_kb(back_cb)) if is_reply else safe_edit_or_send(target_msg, text=txt, parse_mode=ParseMode.HTML, reply_markup=back_kb(back_cb)))
  u = dict(u_row)
  ord_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(price), 0) AS s FROM orders WHERE user_id=$1", (uid,))
  sham_row = await db_fetchone("SELECT COALESCE(SUM(amount), 0) AS s FROM manual_deposits WHERE user_id=$1 AND status='completed'", (uid,))
  ton_row = await db_fetchone("SELECT COALESCE(SUM(amount), 0) AS s FROM ton_deposits WHERE user_id=$1 AND status='completed'", (uid,))
  bal = float(u.get("balance") or 0.0)
  tot_dep = (float(sham_row["s"] or 0.0) if sham_row else 0.0) + (float(ton_row["s"] or 0.0) if ton_row else 0.0)
  ord_cnt = int(ord_row["cnt"] or 0) if ord_row else 0
  ord_sum = float(ord_row["s"] or 0.0) if ord_row else 0.0
  txt = (
      f"👤 <b>ملف العميل التفصيلي</b>\n\n"
      f"🆔 المعرف: <code>{uid}</code>\n"
      f"👤 الاسم: <b>{html.escape(str(u.get('full_name') or 'غير مسجل'))}</b>\n"
      f"🔗 اليوزر: {'@' + html.escape(str(u['username'])) if u.get('username') else 'لا يوجد'}\n"
      f"📱 الهاتف: <code>{html.escape(str(u.get('phone') or 'غير مسجل'))}</code>\n"
      f"💰 الرصيد الحالي: <b>{bal:.2f}$</b>\n"
      f"🛒 إجمالي المشتريات: <b>{ord_cnt}</b> طلب (<b>{ord_sum:.2f}$</b>)\n"
      f"💳 إجمالي الإيداعات: <b>{tot_dep:.2f}$</b>\n"
      f"📅 تاريخ التسجيل: <code>{html.escape(str(u.get('created_at') or 'غير مسجل'))}</code>\n"
      f"🕒 آخر نشاط: <code>{html.escape(str(u.get('last_active') or 'غير مسجل'))}</code>"
  )
  kb_rows = []
  if has_admin_perm(viewer_uid, "manage_users"):
    kb_rows.append([
        InlineKeyboardButton(text="➕ زيادة رصيد", callback_data=f"bal_add:{uid}", style="success"),
        InlineKeyboardButton(text="➖ إنقاص رصيد", callback_data=f"bal_sub:{uid}", style="danger"),
    ])
    kb_rows.append([InlineKeyboardButton(text="🔄 تصفير الرصيد", callback_data=f"bal_zero:{uid}", style="danger")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة", callback_data=back_cb)])
  kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
  if is_reply:
    await target_msg.reply(txt, parse_mode=ParseMode.HTML, reply_markup=kb)
  else:
    await safe_edit_or_send(target_msg, text=txt, parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data.startswith("adm_gc_u:"))
async def admin_gc_user_detail_cb(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  parts = c.data.split(":")
  uid = int(parts[1])
  kind = parts[2] if len(parts) > 2 else ""
  back_cb = f"adm_gc_list:{kind}:0" if kind in {"pos", "zero", "active", "inactive"} else "adm_gc_menu"
  await _render_gc_user_detail(c.message, uid, c.from_user.id, back_cb=back_cb, is_reply=False)


@router.callback_query(F.data == "adm_gc_search")
async def admin_gc_search_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  await state.set_state(AdminGeneralCheckStates.waiting_for_search)
  await safe_edit_or_send(
      c.message,
      text="🔍 <b>البحث عن عميل (ID / اسم / يوزر / رقم هاتف)</b>\n\nأرسل المعرف الرقمي (ID) أو الاسم أو اسم المستخدم أو رقم الهاتف (أو جزءاً منه):",
      parse_mode=ParseMode.HTML,
      reply_markup=back_kb("adm_gc_menu"),
  )


@router.message(AdminGeneralCheckStates.waiting_for_search)
async def admin_gc_search_process(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "view_stats"):
    return
  q = (msg.text or "").strip()
  await state.clear()
  if not q:
    return await msg.reply("❌ أدخل نصاً للبحث.", reply_markup=back_kb("adm_gc_menu"))
  found_uids: List[int] = []
  seen = set()
  if q.lstrip("+").isdigit():
    num_clean = q.lstrip("+")
    try:
      uid_num = int(num_clean)
      u_exact = await db_fetchone("SELECT user_id FROM users WHERE user_id=$1", (uid_num,))
      if u_exact:
        found_uids.append(int(u_exact["user_id"]))
        seen.add(int(u_exact["user_id"]))
    except Exception:
      pass
    for tbl in ["orders", "provider_source_orders", "tartuosi_s2_orders", "source3_tglion_orders"]:
      for r in await db_fetchall(f"SELECT DISTINCT user_id FROM {tbl} WHERE phone LIKE $1 LIMIT 15", (f"%{num_clean}%",)):
        u_id = int(r["user_id"])
        if u_id not in seen:
          seen.add(u_id)
          found_uids.append(u_id)
  q_like = f"%{q.lstrip('@')}%"
  for r in await db_fetchall("SELECT user_id FROM users WHERE username ILIKE $1 OR full_name ILIKE $1 OR phone ILIKE $1 LIMIT 20", (q_like,)):
    u_id = int(r["user_id"])
    if u_id not in seen:
      seen.add(u_id)
      found_uids.append(u_id)
  if not found_uids:
    return await msg.reply(f"❌ لم يتم العثور على أي عميل مطابق لـ «{html.escape(q)}».", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_gc_menu"))
  if len(found_uids) == 1:
    return await _render_gc_user_detail(msg, found_uids[0], msg.from_user.id, back_cb="adm_gc_menu", is_reply=True)
  kb_rows = []
  for u_id in found_uids[:20]:
    ur = await db_fetchone("SELECT user_id, username, full_name, balance FROM users WHERE user_id=$1", (u_id,))
    if ur:
      tag = f"@{ur['username']}" if ur["username"] else (ur["full_name"] or "عميل")
      bal = float(ur["balance"] or 0.0)
      kb_rows.append([InlineKeyboardButton(text=f"{u_id} | {str(tag)[:18]} | {bal:.2f}$", callback_data=f"adm_gc_u:{u_id}:search", style="primary")])
    else:
      kb_rows.append([InlineKeyboardButton(text=f"ID: {u_id}", callback_data=f"adm_gc_u:{u_id}:search", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للفحص العام", callback_data="adm_gc_menu")])
  await msg.reply(f"🔍 نتائج البحث عن <b>{html.escape(q)}</b> ({len(found_uids)}):", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_gc_reports")
@router.callback_query(F.data.startswith("adm_gc_rep:"))
async def admin_gc_reports(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  period = c.data.split(":", 1)[1] if ":" in c.data else "daily"
  now = datetime.now()
  if period == "monthly":
    prefix, title = now.strftime("%Y-%m"), f"التقرير الشهري ({now.strftime('%Y-%m')})"
  elif period == "yearly":
    prefix, title = now.strftime("%Y"), f"التقرير السنوي ({now.strftime('%Y')})"
  else:
    prefix, title = now.strftime("%Y-%m-%d"), f"التقرير اليومي ({now.strftime('%Y-%m-%d')})"
  rep = await _get_period_metrics(prefix)
  text = (
      f"📊 <b>{title}</b>\n\n"
      f"🟢 عملاء مسجلون جدد: <b>{rep['new_users']}</b>\n"
      f"🛒 عدد المبيعات (الطلبات): <b>{rep['orders_cnt']}</b>\n"
      f"📈 إجمالي المبيعات: <b>{rep['sales_rev']:.2f}$</b>\n"
      f"💳 إجمالي الإيداعات المقبولة: <b>{rep['deposits_sum']:.2f}$</b> ({rep['deposits_cnt']} عملية)\n"
      f"📉 تكلفة المزودين (API): <b>{rep['api_cost']:.2f}$</b>\n"
      f"💵 صافي الربح التقديري: <b>{rep['net_profit']:.2f}$</b>"
  )
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [
          InlineKeyboardButton(text="📅 يومي", callback_data="adm_gc_rep:daily", style=("success" if period == "daily" else "primary")),
          InlineKeyboardButton(text="🗓️ شهري", callback_data="adm_gc_rep:monthly", style=("success" if period == "monthly" else "primary")),
          InlineKeyboardButton(text="📆 سنوي", callback_data="adm_gc_rep:yearly", style=("success" if period == "yearly" else "primary")),
      ],
      [InlineKeyboardButton(text="🔙 عودة للفحص العام", callback_data="adm_gc_menu")],
  ])
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=kb)


@router.callback_query(F.data == "adm_gc_top")
async def admin_gc_top_customers(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  rows = await db_fetchall(
      "SELECT o.user_id, COUNT(*) AS cnt, COALESCE(SUM(o.price), 0) AS spent, u.username, u.full_name, u.balance "
      "FROM orders o LEFT JOIN users u ON u.user_id = o.user_id "
      "GROUP BY o.user_id, u.username, u.full_name, u.balance "
      "ORDER BY spent DESC, cnt DESC LIMIT 15"
  )
  if not rows:
    return await safe_edit_or_send(c.message, text="🏆 <b>أكثر العملاء تداولاً وشراءً</b>\n\nلا توجد عمليات شراء مسجلة بعد.", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_gc_menu"))
  lines = ["🏆 <b>أكثر العملاء تداولاً وشراءً (أعلى 15 عميل)</b>", ""]
  kb_rows = []
  for idx, r in enumerate(rows, start=1):
    uid = r["user_id"]
    tag = f"@{r['username']}" if r["username"] else (r["full_name"] or "عميل")
    spent = float(r["spent"] or 0.0)
    cnt = int(r["cnt"] or 0)
    bal = float(r["balance"] or 0.0)
    lines.append(f"{idx}. <code>{uid}</code> ({html.escape(str(tag)[:18])}) — 🛒 <b>{cnt}</b> طلب | 💵 <b>{spent:.2f}$</b> | رصيد: <b>{bal:.2f}$</b>")
    kb_rows.append([InlineKeyboardButton(text=f"#{idx} {uid} | {spent:.2f}$ ({cnt} طلب)", callback_data=f"adm_gc_u:{uid}:top", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للفحص العام", callback_data="adm_gc_menu")])
  await safe_edit_or_send(c.message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_gc_finance")
async def admin_gc_finance_analysis(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  bal_row = await db_fetchone("SELECT COALESCE(SUM(balance), 0) AS bal FROM users")
  ord_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(price), 0) AS rev FROM orders")
  sham_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS s FROM manual_deposits WHERE status='completed'")
  ton_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(amount), 0) AS s FROM ton_deposits WHERE status='completed'")
  s1_row = await db_fetchone(
      "SELECT COUNT(*) AS cnt, COALESCE(SUM(o.price), 0) AS rev, COALESCE(SUM(c.source_price), 0) AS cost "
      "FROM provider_source_orders o LEFT JOIN provider_source_catalog c ON c.source_key=o.source_key AND c.country_code=o.country_code "
      "WHERE o.source_key=$1 AND o.status='completed'", (SOURCE_1_KEY,)
  )
  s2_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price), 0) AS rev, COALESCE(SUM(base_price), 0) AS cost, COALESCE(SUM(profit), 0) AS prof FROM tartuosi_s2_orders WHERE status='completed' AND refund_status='none'")
  s3_row = await db_fetchone("SELECT COUNT(*) AS cnt, COALESCE(SUM(retail_price), 0) AS rev, COALESCE(SUM(base_price), 0) AS cost, COALESCE(SUM(profit), 0) AS prof FROM source3_tglion_orders WHERE status='completed' AND refund_status='none'")
  sham_sum = float(sham_row["s"] or 0.0) if sham_row else 0.0
  ton_sum = float(ton_row["s"] or 0.0) if ton_row else 0.0
  tot_dep = sham_sum + ton_sum
  tot_sales = float(ord_row["rev"] or 0.0) if ord_row else 0.0
  s1_cost = float(s1_row["cost"] or 0.0) if s1_row else 0.0
  s2_cost = float(s2_row["cost"] or 0.0) if s2_row else 0.0
  s3_cost = float(s3_row["cost"] or 0.0) if s3_row else 0.0
  tot_cost = s1_cost + s2_cost + s3_cost
  held_bal = float(bal_row["bal"] or 0.0) if bal_row else 0.0
  net_profit = tot_sales - tot_cost
  text = (
      f"🧮 <b>التحليل المالي العام (الدخل والمصروفات)</b>\n\n"
      f"📥 <b>الإيداعات المكتملة (السيولة الداخلة):</b>\n"
      f"   • شامكەش: <b>{sham_sum:.2f}$</b> ({int(sham_row['cnt'] or 0) if sham_row else 0} عملية)\n"
      f"   • TON الرقمية: <b>{ton_sum:.2f}$</b> ({int(ton_row['cnt'] or 0) if ton_row else 0} عملية)\n"
      f"   • إجمالي الإيداعات: <b>{tot_dep:.2f}$</b>\n\n"
      f"🛒 <b>المبيعات الإجمالية:</b> <b>{tot_sales:.2f}$</b> ({int(ord_row['cnt'] or 0) if ord_row else 0} طلب)\n\n"
      f"📤 <b>تكاليف المزودين (المصروفات):</b>\n"
      f"   • مصدر أول: <b>{s1_cost:.2f}$</b>\n"
      f"   • مصدر ثاني: <b>{s2_cost:.2f}$</b>\n"
      f"   • مصدر ثالث: <b>{s3_cost:.2f}$</b>\n"
      f"   • إجمالي التكاليف: <b>{tot_cost:.2f}$</b>\n\n"
      f"💳 <b>أرصدة العملاء المحتفظ بها حالياً:</b> <b>{held_bal:.2f}$</b>\n"
      f"🏆 <b>صافي ربح المبيعات الكلي:</b> <b>{net_profit:.2f}$</b>"
  )
  await safe_edit_or_send(c.message, text=text, parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_gc_menu"))


@router.callback_query(F.data == "adm_gc_export")
async def admin_gc_export_reports(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  await c.answer("⏳ جاري تجهيز ملفات Excel و CSV...", show_alert=False)
  users_rows = [dict(r) for r in await db_fetchall("SELECT user_id, username, full_name, phone, balance, created_at, last_active FROM users ORDER BY balance DESC")]
  orders_rows = [dict(r) for r in await db_fetchall("SELECT id, user_id, phone, price, date FROM orders ORDER BY id DESC LIMIT 1000")]
  m = await _get_general_check_metrics()
  ts = datetime.now().strftime("%Y%m%d_%H%M%S")

  csv_buf = io.StringIO()
  writer = csv.writer(csv_buf)
  writer.writerow(["user_id", "username", "full_name", "phone", "balance_usd", "created_at", "last_active"])
  for u in users_rows:
    writer.writerow([u["user_id"], u.get("username") or "", u.get("full_name") or "", u.get("phone") or "", round(float(u.get("balance") or 0.0), 2), u.get("created_at") or "", u.get("last_active") or ""])
  csv_bytes = csv_buf.getvalue().encode("utf-8-sig")

  xlsx_users = [
      [int(u["user_id"]), u.get("username") or "", u.get("full_name") or "", u.get("phone") or "", round(float(u.get("balance") or 0.0), 2), u.get("created_at") or "", u.get("last_active") or ""]
      for u in users_rows
  ]
  xlsx_orders = [
      [int(o["id"]), int(o["user_id"]), o.get("phone") or "", round(float(o.get("price") or 0.0), 2), o.get("date") or ""]
      for o in orders_rows
  ]
  td = m["today"]
  xlsx_summary = [
      ["Total Users", m["total_users"]],
      ["New Today", td["new_users"]],
      ["Active Users (7d)", m["active_users"]],
      ["Inactive Users", m["inactive_users"]],
      ["Users With Balance", m["pos_count"]],
      ["Users Zero Balance", m["zero_count"]],
      ["Total Held Balance ($)", round(m["total_balance"], 2)],
      ["Today Sales ($)", round(td["sales_rev"], 2)],
      ["Today Deposits ($)", round(td["deposits_sum"], 2)],
      ["Today API Cost ($)", round(td["api_cost"], 2)],
      ["Today Net Profit ($)", round(td["net_profit"], 2)],
  ]
  xlsx_bytes = build_xlsx_bytes([
      ("Summary", ["Metric", "Value"], xlsx_summary),
      ("Users", ["User ID", "Username", "Full Name", "Phone", "Balance ($)", "Created At", "Last Active"], xlsx_users),
      ("Orders", ["Order ID", "User ID", "Phone", "Price ($)", "Date"], xlsx_orders),
  ])
  await c.message.answer_document(document=BufferedInputFile(xlsx_bytes, filename=f"Report_{ts}.xlsx"), caption="📊 <b>تقرير Excel الشامل (.xlsx)</b>", parse_mode=ParseMode.HTML)
  await c.message.answer_document(document=BufferedInputFile(csv_bytes, filename=f"Users_{ts}.csv"), caption="📄 <b>تقرير العملاء بصيغة CSV (.csv)</b>", parse_mode=ParseMode.HTML)


@router.callback_query(F.data == "adm_gc_bal_notify")
async def admin_gc_toggle_bal_notify(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "view_stats"):
    return
  ns = not balance_notify_cache
  await set_balance_notify_enabled(ns)
  await c.answer("🔔 تم تفعيل إشعارات تغير الرصيد." if ns else "🔕 تم إيقاف إشعارات تغير الرصيد.", show_alert=True)
  await admin_general_check_menu(c, state)


async def _render_admins_manage_menu(message: Message):
  rows = await db_fetchall("SELECT user_id, role, permissions, added_at FROM bot_admins ORDER BY user_id ASC")
  lines = ["👨‍💼 <b>إدارة المشرفين وتوزيع الصلاحيات</b>", ""]
  kb_rows = []
  for r in rows:
    uid = int(r["user_id"])
    is_owner = uid in ADMIN_IDS
    role_txt = "👑 مالك أساسي" if is_owner else "🛡️ مشرف"
    perms = "كل الصلاحيات" if ("all" in (r["permissions"] or "") or is_owner) else (r["permissions"] or "بدون صلاحيات")
    lines.append(f"• <code>{uid}</code> — {role_txt}\n  الصلاحيات: <code>{html.escape(perms)}</code>")
    kb_rows.append([InlineKeyboardButton(text=f"{'👑' if is_owner else '🛡️'} {uid} ({role_txt})", callback_data=f"adm_gc_admv:{uid}", style="primary")])
  kb_rows.append([InlineKeyboardButton(text="➕ إضافة مشرف جديد", callback_data="adm_gc_adma", style="success")])
  kb_rows.append([InlineKeyboardButton(text="🔙 عودة للفحص العام", callback_data="adm_gc_menu")])
  await safe_edit_or_send(message, text="\n".join(lines)[:3950], parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data == "adm_gc_admins")
async def admin_gc_admins_menu(c: CallbackQuery, state: FSMContext):
  await state.clear()
  if not has_admin_perm(c.from_user.id, "manage_admins"):
    return await c.answer("❌ هذه الميزة متاحة فقط لمن لديه صلاحية إدارة المشرفين.", show_alert=True)
  await _render_admins_manage_menu(c.message)


@router.callback_query(F.data == "adm_gc_adma")
async def admin_gc_add_admin_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_admins"):
    return
  await state.set_state(AdminGeneralCheckStates.waiting_for_add_admin)
  await safe_edit_or_send(c.message, text="➕ <b>إضافة مشرف جديد</b>\n\n🆔 أرسل المعرف الرقمي (ID) للمستخدم الذي تريد منحه صلاحيات الإدارة:", parse_mode=ParseMode.HTML, reply_markup=back_kb("adm_gc_admins"))


@router.message(AdminGeneralCheckStates.waiting_for_add_admin)
async def admin_gc_add_admin_save(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_admins"):
    return
  try:
    new_uid = int((msg.text or "").strip())
  except ValueError:
    return await msg.reply("❌ أدخل رقم ID صحيحاً.")
  await state.clear()
  await db_execute(
      "INSERT INTO bot_admins (user_id, role, permissions, added_by, added_at) VALUES ($1, 'moderator', 'view_stats,manage_users,manage_deposits', $2, NOW()::TEXT) "
      "ON CONFLICT (user_id) DO NOTHING",
      (new_uid, msg.from_user.id),
  )
  await load_admins_from_db()
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="⚙️ ضبط صلاحيات المشرف", callback_data=f"adm_gc_admv:{new_uid}", style="success")],
      [InlineKeyboardButton(text="🔙 قائمة المشرفين", callback_data="adm_gc_admins")],
  ])
  await msg.reply(f"✅ تمت إضافة المشرف <code>{new_uid}</code> بنجاح!", parse_mode=ParseMode.HTML, reply_markup=kb)


async def _render_admin_perm_detail(message: Message, target_uid: int):
  row = await db_fetchone("SELECT role, permissions FROM bot_admins WHERE user_id=$1", (target_uid,))
  if not row:
    return await _render_admins_manage_menu(message)
  is_owner = target_uid in ADMIN_IDS
  cur_perms = {p.strip() for p in (row["permissions"] or "").split(",") if p.strip()}
  kb_rows = []
  if not is_owner:
    for p_key, p_lbl in ADMIN_PERM_LABELS.items():
      has_p = "all" in cur_perms or p_key in cur_perms
      kb_rows.append([InlineKeyboardButton(text=f"{'✅' if has_p else '⬜'} {p_lbl}", callback_data=f"adm_gc_admp:{target_uid}:{p_key}", style=("success" if has_p else "primary"))])
    kb_rows.append([InlineKeyboardButton(text="🗑️ إزالة المشرف", callback_data=f"adm_gc_admd:{target_uid}", style="danger")])
  kb_rows.append([InlineKeyboardButton(text="🔙 قائمة المشرفين", callback_data="adm_gc_admins")])
  txt = (
      f"🛡️ <b>إدارة صلاحيات المشرف</b>\n\n"
      f"🆔 المعرف: <code>{target_uid}</code>\n"
      f"📌 الرتبة: <b>{'👑 مالك أساسي (لا يمكن تعديله أو حذفه)' if is_owner else '🛡️ مشرف مخصص'}</b>\n\n"
      f"اختر الصلاحيات لتفعيلها أو تعطيلها:"
  )
  await safe_edit_or_send(message, text=txt, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))


@router.callback_query(F.data.startswith("adm_gc_admv:"))
async def admin_gc_admin_view(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_admins"):
    return
  await _render_admin_perm_detail(c.message, int(c.data.split(":", 1)[1]))


@router.callback_query(F.data.startswith("adm_gc_admp:"))
async def admin_gc_admin_toggle_perm(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_admins"):
    return
  _, uid_s, p_key = c.data.split(":", 2)
  target_uid = int(uid_s)
  if target_uid in ADMIN_IDS:
    return await c.answer("لا يمكن تعديل صلاحيات المالك الأساسي.", show_alert=True)
  row = await db_fetchone("SELECT permissions FROM bot_admins WHERE user_id=$1", (target_uid,))
  if not row:
    return
  cur = {p.strip() for p in (row["permissions"] or "").split(",") if p.strip() and p.strip() != "all"}
  if p_key in cur:
    cur.remove(p_key)
  else:
    cur.add(p_key)
  await db_execute("UPDATE bot_admins SET permissions=$1 WHERE user_id=$2", (",".join(sorted(cur)), target_uid))
  await load_admins_from_db()
  await c.answer("✅ تم تحديث الصلاحيات.", show_alert=False)
  await _render_admin_perm_detail(c.message, target_uid)


@router.callback_query(F.data.startswith("adm_gc_admd:"))
async def admin_gc_admin_delete(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_admins"):
    return
  target_uid = int(c.data.split(":", 1)[1])
  if target_uid in ADMIN_IDS:
    return await c.answer("❌ لا يمكن حذف المالك الأساسي.", show_alert=True)
  await db_execute("DELETE FROM bot_admins WHERE user_id=$1", (target_uid,))
  await load_admins_from_db()
  await c.answer(f"🗑️ تم إزالة المشرف {target_uid}.", show_alert=True)
  await _render_admins_manage_menu(c.message)


# ====== Admin Panel & Remaining Handlers ======
async def build_admin_panel_view():
  uc = (await db_fetchone("SELECT COUNT(*) FROM users"))[0]
  ac = (await db_fetchone("SELECT COUNT(*) FROM accounts WHERE status='available'"))[0]
  paused = await is_bot_paused()
  maint_btn = InlineKeyboardButton(text=("▶️ تشغيل البوت مجدداً" if paused else "⏸️ إيقاف البوت مؤقتاً"), callback_data="admin_toggle_maintenance", style=("success" if paused else "danger"))
  kb = InlineKeyboardMarkup(inline_keyboard=[
      [InlineKeyboardButton(text="🔍 فحص عام", callback_data="adm_gc_menu", style="success")],
      [InlineKeyboardButton(text="📂 رفع ZIP جماعي", callback_data="admin_bulk_zip", style="success"), InlineKeyboardButton(text="👥 إدارة المستخدمين", callback_data="admin_users_manage", style="primary")],
      [InlineKeyboardButton(text="🌍 إدارة الأقسام والأسعار", callback_data="admin_countries_manage", style="primary"), InlineKeyboardButton(text="📢 إرسال رسالة للكل", callback_data="admin_broadcast", style="success")],
      [InlineKeyboardButton(text="✉️ مراسلة مستخدم بـ ID", callback_data="admin_dm_start", style="primary"), maint_btn],
      [InlineKeyboardButton(text="⚙️ إدارة مصدر اول", callback_data="adm_src1_menu", style="primary"), InlineKeyboardButton(text="⚙️ إدارة المصدر الثاني", callback_data="adm_src2_menu", style="primary")],
      [InlineKeyboardButton(text="⚙️ إدارة المصدر الثالث", callback_data="adm_src3_menu", style="success")],
      [InlineKeyboardButton(text="🔙 خروج", callback_data="main_menu", style="primary")],
  ])
  return f"👑 لوحة التحكم\n📌 حالة البوت: <b>{'🔴 متوقف مؤقتاً' if paused else '🟢 يعمل'}</b>\n👥 المستخدمين: {uc}\n📦 الحسابات المتاحة: {ac}", kb


@router.callback_query(F.data == "admin_panel")
async def admin_panel(c: CallbackQuery):
  if not is_admin(c.from_user.id):
    return
  t, m = await build_admin_panel_view()
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data == "admin_toggle_maintenance")
async def admin_toggle_maintenance(c: CallbackQuery):
  if not is_admin(c.from_user.id):
    return
  ns = not await is_bot_paused()
  await set_bot_paused(ns)
  await c.answer("⏸️ تم إيقاف البوت مؤقتاً للعملاء." if ns else "▶️ تم إعادة تشغيل البوت للعملاء.", show_alert=True)
  await send_audit_log(c.from_user.id, "إيقاف البوت مؤقتاً ⏸️" if ns else "تشغيل البوت مجدداً ▶️", "تم تغيير حالة البوت إلى: <b>متوقف مؤقتاً</b>" if ns else "تم تغيير حالة البوت إلى: <b>يعمل بشكل طبيعي</b>")
  t, m = await build_admin_panel_view()
  await safe_edit_or_send(c.message, text=t, parse_mode=ParseMode.HTML, reply_markup=m)


@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_users"):
    return
  uc = (await db_fetchone("SELECT COUNT(*) FROM users"))[0]
  await state.set_state(AdminBroadcastStates.waiting_for_broadcast)
  await safe_edit_or_send(c.message, text=f"📢 <b>إرسال رسالة جماعية لجميع المستخدمين</b>\n\n👥 إجمالي المستخدمين في قاعدة البيانات: <b>{uc}</b>\n\n✍️ أرسل الآن نص الرسالة أو الصورة أو الملف الذي تريد إرساله إلى جميع العملاء:", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))


@router.message(AdminBroadcastStates.waiting_for_broadcast)
async def admin_broadcast_execute(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_users"):
    return
  await state.clear()
  all_uids = [r["user_id"] for r in await db_fetchall("SELECT user_id FROM users")]
  if not all_uids:
    return await msg.reply("❌ لا يوجد مستخدمون في قاعدة البيانات للإرسال إليهم.", reply_markup=back_kb("admin_panel"))
  sm = await msg.reply(f"⏳ <b>جاري إرسال الرسالة إلى {len(all_uids)} مستخدم...</b>", parse_mode=ParseMode.HTML)
  sc, fc = 0, 0
  for idx, target_uid in enumerate(all_uids, start=1):
    try:
      await msg.copy_to(chat_id=target_uid)
      sc += 1
    except Exception:
      fc += 1
    if idx % 20 == 0 or idx == len(all_uids):
      try:
        await sm.edit_text(f"⏳ <b>جاري الإرسال الجماعي...</b>\n\n📊 التقدم: {idx} / {len(all_uids)}\n✅ تم الإرسال: {sc}\n❌ فشل: {fc}", parse_mode=ParseMode.HTML)
      except Exception:
        pass
    await asyncio.sleep(0.05)
  await sm.edit_text(f"✅ <b>اكتمل الإرسال الجماعي!</b>\n\n👥 إجمالي المستهدفين: <b>{len(all_uids)}</b>\n✅ نجح الإرسال إلى: <b>{sc}</b>\n❌ تعذر الإرسال إلى: <b>{fc}</b>", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))
  await send_audit_log(msg.from_user.id, "إرسال رسالة جماعية للكل 📢", f"👥 الإجمالي: <b>{len(all_uids)}</b>\n✅ وصلت إلى: <b>{sc}</b>\n❌ فشل: <b>{fc}</b>")


@router.callback_query(F.data == "admin_bulk_zip")
async def start_bulk_zip(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await state.set_state(AdminUploadStates.waiting_for_zip)
  await safe_edit_or_send(c.message, text="📂 الرفع الجماعي عبر ZIP\n\nأرسل ملف .zip يحتوي على ملفات .session:", reply_markup=back_kb("admin_panel"))


@router.message(AdminUploadStates.waiting_for_zip, F.document)
async def process_zip_file(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  fname = msg.document.file_name
  if not fname or not fname.endswith(".zip"):
    return await msg.reply("❌ الملف يجب أن يكون بصيغة .zip")
  tmp_path = os.path.join(TEMP_DIR, f"{uuid.uuid4()}_{fname}")
  await bot.download(msg.document, destination=tmp_path)
  sessions, extract_dir = [], os.path.join(TEMP_DIR, str(uuid.uuid4()))
  os.makedirs(extract_dir, exist_ok=True)
  try:
    with zipfile.ZipFile(tmp_path, "r") as zip_ref:
      for name in zip_ref.namelist():
        if name.endswith(".session") and not name.startswith("__MACOSX"):
          zip_ref.extract(name, extract_dir)
          sessions.append(os.path.join(extract_dir, name))
    if not sessions:
      await msg.reply("❌ لم يتم العثور على ملفات .session داخل الـ ZIP")
      shutil.rmtree(extract_dir, ignore_errors=True)
      if os.path.exists(tmp_path):
        os.remove(tmp_path)
      return
    await state.update_data(sessions=sessions, zip_path=tmp_path, extract_dir=extract_dir)
    all_cats = sorted(list(set([r[0] for r in await db_fetchall("SELECT country FROM categories ORDER BY country")] + [r[0] for r in await db_fetchall("SELECT DISTINCT country FROM accounts ORDER BY country")])))
    kb = [[InlineKeyboardButton(text=f"🌍 {rn}", callback_data=f"sel_country:{rn}", style="primary")] for rn in all_cats] + [[InlineKeyboardButton(text="➕ قسم جديد", callback_data="new_country", style="success")], [InlineKeyboardButton(text="🔙 إلغاء", callback_data="admin_panel", style="danger")]]
    await msg.reply(f"✅ تم استخراج {len(sessions)} جلسة.\n\nاختر قسماً موجوداً أو اضغط 'قسم جديد':", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
  except Exception as e:
    await msg.reply(f"❌ خطأ في فك الضغط: {e}")
    shutil.rmtree(extract_dir, ignore_errors=True)
    if os.path.exists(tmp_path):
      os.remove(tmp_path)


@router.callback_query(F.data.startswith("sel_country:"))
async def select_existing_country(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  country = c.data.split(":", 1)[1]
  await state.update_data(country=country)
  await state.set_state(AdminUploadStates.waiting_for_price)
  await c.message.answer(f"💰 أدخل سعر البيع الموحد لقسم '{country}':")
  await c.answer()


@router.callback_query(F.data == "new_country")
async def select_new_country(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await state.set_state(AdminUploadStates.waiting_for_country)
  await c.message.answer("✏️ أدخل اسم القسم/الدولة الجديد:")
  await c.answer()


@router.message(AdminUploadStates.waiting_for_country)
async def set_country(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  cn = msg.text.strip()
  await state.update_data(country=cn)
  await db_execute("INSERT INTO categories (country) VALUES ($1) ON CONFLICT (country) DO NOTHING", (cn,))
  await state.set_state(AdminUploadStates.waiting_for_price)
  await msg.reply("💰 أدخل سعر البيع الموحد لهذه الجلسات:")


@router.message(AdminUploadStates.waiting_for_price)
async def ask_for_2fa_mandatory(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_sources"):
    return
  try:
    price = float(msg.text.strip())
    if price <= 0:
      raise ValueError
    await state.update_data(price=price)
    await state.set_state(AdminUploadStates.waiting_for_2fa_input)
    await msg.reply("🔐 <b>خطوة إلزامية:</b>\n\nهل تحتوي هذه الدفعة من الجلسات على كلمة مرور (2FA)؟\n\n• إذا كانت <b>نعم</b>: أرسل كلمة المرور الآن.\n• إذا كانت <b>لا</b>: اضغط على زر 'تخطي' أدناه.", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⏭️ تخطي (بدون كلمة مرور)", callback_data="skip_2fa_confirm", style="primary")]]))
  except ValueError:
    await msg.reply("❌ أدخل رقماً صحيحاً للسعر.")


@router.message(AdminUploadStates.waiting_for_2fa_input)
async def save_with_provided_2fa(msg: Message, state: FSMContext):
  if has_admin_perm(msg.from_user.id, "manage_sources"):
    await state.update_data(fa=msg.text.strip())
    await finalize_bulk_upload(msg, state)


@router.callback_query(F.data == "skip_2fa_confirm")
async def save_without_2fa_callback(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  await c.answer()
  await state.update_data(fa=None)
  await finalize_bulk_upload(c.message, state)


async def finalize_bulk_upload(message: Message, state: FSMContext):
  data = await state.get_data()
  sessions, country, price, fa, zip_path, extract_dir = data.get("sessions", []), data.get("country", "General"), data.get("price", 1.0), data.get("fa"), data.get("zip_path"), data.get("extract_dir")
  total, success, failed = len(sessions), 0, 0
  status_msg = await message.answer(f"⏳ <b>جاري فحص الجلسات...</b>\n\n0 / {total}", parse_mode=ParseMode.HTML)
  for i, sess_path in enumerate(sessions):
    client = TelegramClient(sess_path, API_ID, API_HASH)
    try:
      await client.connect()
      if await client.is_user_authorized():
        me = await client.get_me()
        if me and me.phone:
          phone = me.phone.replace("+", "")
          final_name = f"{phone}.session"
          await client.disconnect()
          shutil.copy2(sess_path, os.path.join(SESSIONS_DIR, final_name))
          await db_execute("INSERT INTO accounts (phone, session_file, price, country, status, session_2fa_pass) VALUES ($1,$2,$3,$4,$5,$6) ON CONFLICT (phone) DO UPDATE SET session_file=EXCLUDED.session_file, price=EXCLUDED.price, country=EXCLUDED.country, status=EXCLUDED.status, session_2fa_pass=EXCLUDED.session_2fa_pass", (phone, final_name, price, country, "available", fa))
          success += 1
        else:
          failed += 1
      else:
        failed += 1
    except Exception:
      failed += 1
    finally:
      try:
        await client.disconnect()
      except Exception:
        pass
      if os.path.exists(sess_path):
        try:
          os.remove(sess_path)
        except Exception:
          pass
    if (i + 1) % 3 == 0 or (i + 1) == total:
      try:
        await status_msg.edit_text(f"⏳ <b>جاري فحص الجلسات...</b>\n\n✅ ناجح: {success}\n❌ فشل: {failed}\n📊 التقدم: {i + 1} / {total}", parse_mode=ParseMode.HTML)
      except Exception:
        pass
  if zip_path and os.path.exists(zip_path):
    try:
      os.remove(zip_path)
    except Exception:
      pass
  if extract_dir and os.path.exists(extract_dir):
    shutil.rmtree(extract_dir, ignore_errors=True)
  await status_msg.edit_text(f"✅ <b>تم الانتهاء من الرفع!</b>\n\n🔢 العدد الكلي: {total}\n✅ تم إضافته: {success}\n❌ فشل/تالف: {failed}\n🌍 القسم: {country}\n💰 السعر: {price}$\n🔐 2FA: {'نعم' if fa else 'لا'}", parse_mode=ParseMode.HTML, reply_markup=back_kb("admin_panel"))
  await state.clear()


@router.callback_query(F.data == "admin_users_manage")
async def admin_users_search(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_users"):
    return
  await state.set_state(AdminUserStates.search_uid)
  await safe_edit_or_send(c.message, text="🔍 أدخل الـ ID الرقمي للمستخدم:", reply_markup=back_kb("admin_panel"))


@router.message(AdminUserStates.search_uid)
async def admin_show_user(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_users"):
    return
  try:
    uid = int(msg.text.strip())
    user = await db_fetchone("SELECT user_id, username, balance FROM users WHERE user_id=$1", (uid,))
    if not user:
      return await msg.reply("❌ المستخدم غير موجود.")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="➕ زيادة رصيد", callback_data=f"bal_add:{uid}", style="success"), InlineKeyboardButton(text="➖ إنقاص رصيد", callback_data=f"bal_sub:{uid}", style="danger")], [InlineKeyboardButton(text="🔄 تصفير الرصيد", callback_data=f"bal_zero:{uid}", style="danger"), InlineKeyboardButton(text="🔙 بحث جديد", callback_data="admin_users_manage", style="primary")]])
    await msg.reply(f"👤 بيانات المستخدم\n🆔 ID: <code>{user[0]}</code>\n👤 الاسم: {user[1]}\n💰 الرصيد: <b>{user[2]:.2f}$</b>", parse_mode=ParseMode.HTML, reply_markup=kb)
    await state.clear()
  except ValueError:
    await msg.reply("❌ أدخل ID صحيح.")


@router.callback_query(F.data.startswith("bal_add:") | F.data.startswith("bal_sub:") | F.data.startswith("bal_zero:"))
async def admin_balance_action(c: CallbackQuery, state: FSMContext):
  if not has_admin_perm(c.from_user.id, "manage_users"):
    return
  action, uid_str = c.data.split(":")
  uid = int(uid_str)
  if action == "bal_zero":
    old_r = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,))
    old_b = float(old_r["balance"] or 0.0) if old_r else 0.0
    await db_execute("UPDATE users SET balance = 0 WHERE user_id=$1", (uid,))
    await notify_balance_change(uid, -old_b, f"تصفير الرصيد بواسطة الأدمن {c.from_user.id}", old_bal=old_b, new_bal=0.0)
    await c.answer("✅ تم تصفير الرصيد", show_alert=True)
    return await send_audit_log(uid, "تعديل رصيد من الأدمن 🔄", f"🔄 تم تصفير رصيد المستخدم بواسطة الأدمن <code>{c.from_user.id}</code>.")
  await state.update_data(bal_uid=uid, bal_type=action.replace("bal_", ""))
  await state.set_state(AdminUserStates.edit_balance)
  await c.message.answer(f"💰 أدخل المبلغ المراد {'زيادة' if action == 'bal_add' else 'إنقاص'}ه:")
  await c.answer()


@router.message(AdminUserStates.edit_balance)
async def admin_balance_process(msg: Message, state: FSMContext):
  if not has_admin_perm(msg.from_user.id, "manage_users"):
    return
  try:
    amount = float(msg.text.strip())
    data = await state.get_data()
    uid, atype = data["bal_uid"], data["bal_type"]
    if atype == "add":
      await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (amount, uid))
      await notify_balance_change(uid, amount, f"إضافة رصيد من الأدمن {msg.from_user.id}")
      await msg.reply(f"✅ تمت إضافة {amount}$ للمستخدم {uid}", reply_markup=back_kb("admin_panel"))
      await send_audit_log(uid, "إضافة رصيد من الأدمن ➕", f"💵 تمت إضافة: <b>+{amount:.2f}$</b> بواسطة الأدمن <code>{msg.from_user.id}</code>.")
    elif atype == "sub":
      await db_execute("UPDATE users SET balance = balance - $1 WHERE user_id=$2", (amount, uid))
      await notify_balance_change(uid, -amount, f"خصم رصيد من الأدمن {msg.from_user.id}")
      await msg.reply(f"✅ تم خصم {amount}$ من المستخدم {uid}", reply_markup=back_kb("admin_panel"))
      await send_audit_log(uid, "خصم رصيد من الأدمن ➖", f"💵 تم خصم: <b>-{amount:.2f}$</b> بواسطة الأدمن <code>{msg.from_user.id}</code>.")
    await state.clear()
  except ValueError:
    await msg.reply("❌ رقم غير صحيح.")


@router.callback_query(F.data == "admin_countries_manage")
async def admin_countries_list(c: CallbackQuery):
  if not has_admin_perm(c.from_user.id, "manage_sources"):
    return
  all_cats = sorted(list(set([r[0] for r in await db_fetchall("SELECT country FROM categories ORDER BY country")] + [r[0] for r in await db_fetchall("SELECT DISTINCT country FROM accounts ORDER BY country")])))
  kb = [[InlineKeyboardButton(text=f"🌍 {row}", callback_data=f"edit_country:{row}", style="primary")] for row in all_cats] or [[InlineKeyboardButton(text="لا توجد أقسام", callback_data="noop")]]
  kb.append([InlineKeyboardButton(text="🔙 عودة", callback_data="admin_panel", style="primary")])
  await safe_edit_or_send(c.message, text="🌍 اختر القسم للتعديل عليه:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data == "buy_menu")
async def buy_menu(c: CallbackQuery):
  await show_countries_page(c.message, page=0)


async def show_countries_page(message: Message, page=0):
  rows_per_page = 14
  all_countries_names = sorted(list(set([r["country"] for r in await db_fetchall("SELECT country FROM categories ORDER BY country")] + [r["country"] for r in await db_fetchall("SELECT DISTINCT country FROM accounts WHERE status='available' ORDER BY country")])))
  if not all_countries_names:
    return await safe_edit_or_send(message, text="🛒 لا توجد دول متاحة حالياً.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="لا توجد أقسام متاحة حالياً", callback_data="noop")], [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")]]))
  total_pages = (len(all_countries_names) + rows_per_page - 1) // rows_per_page
  page_countries = all_countries_names[page * rows_per_page : (page + 1) * rows_per_page]
  kb, i = [], 0
  while i < len(page_countries):
    c1 = page_countries[i]
    c1c = (await db_fetchone("SELECT COUNT(*) FROM accounts WHERE country=$1 AND status='available'", (c1,)))[0]
    if i + 1 < len(page_countries):
      c2 = page_countries[i + 1]
      c2c = (await db_fetchone("SELECT COUNT(*) FROM accounts WHERE country=$1 AND status='available'", (c2,)))[0]
      if len(c1) > 15 or len(c2) > 15:
        kb.extend([[InlineKeyboardButton(text=f"{c1} | {c1c}", callback_data=f"view_accs:{c1}", style="primary")], [InlineKeyboardButton(text=f"{c2} | {c2c}", callback_data=f"view_accs:{c2}", style="primary")]])
      else:
        kb.append([InlineKeyboardButton(text=f"{c1} | {c1c}", callback_data=f"view_accs:{c1}", style="primary"), InlineKeyboardButton(text=f"{c2} | {c2c}", callback_data=f"view_accs:{c2}", style="primary")])
      i += 2
    else:
      kb.append([InlineKeyboardButton(text=f"{c1} | {c1c}", callback_data=f"view_accs:{c1}", style="primary")])
      i += 1
  nav = []
  if page > 0:
    nav.append(InlineKeyboardButton(text="<< السابق", callback_data=f"countries_page:{page-1}", style="success"))
  if page < total_pages - 1:
    nav.append(InlineKeyboardButton(text="التالي >>", callback_data=f"countries_page:{page+1}", style="success"))
  if nav:
    kb.append(nav)
  kb.extend([[InlineKeyboardButton(text="🔍 بحث عن دولة", callback_data="search_country_start", style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")]])
  await safe_edit_or_send(message, text="اختــر الدولة الــتــي تــريــد شـراء حســاب منهــا:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data.startswith("countries_page:"))
async def countries_pagination(c: CallbackQuery):
  await show_countries_page(c.message, page=int(c.data.split(":")[1]))


@router.callback_query(F.data == "search_country_start")
async def search_country_start(c: CallbackQuery, state: FSMContext):
  await state.set_state(BuySessionStates.select_country)
  await safe_edit_or_send(c.message, text="🔍 أرسل اسم الدولة، رمزها، أو علمها للبحث:", reply_markup=back_kb("buy_menu"))


@router.message(BuySessionStates.select_country)
async def process_search(msg: Message, state: FSMContext):
  query = msg.text.strip()
  matches = await db_fetchall("SELECT DISTINCT country FROM accounts WHERE country LIKE $1", (f"%{query}%",))
  await state.clear()
  if not matches:
    return await msg.reply("❌ لم يتم العثور على نتائج مطابقة.", reply_markup=back_kb("buy_menu"))
  kb = []
  for row in matches:
    cn = row["country"]
    cnt_row = await db_fetchone("SELECT COUNT(*) FROM accounts WHERE country=$1 AND status='available'", (cn,))
    cnt = cnt_row[0] if cnt_row else 0
    kb.append([InlineKeyboardButton(text=f"{cn} | {cnt}", callback_data=f"view_accs:{cn}", style="primary")])
  kb.append([InlineKeyboardButton(text="🔙 عودة للقائمة", callback_data="buy_menu", style="primary")])
  await msg.reply(f"🔍 نتائج البحث عن '{query}':", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data.startswith("view_accs:"))
async def view_accounts(c: CallbackQuery):
  country = c.data.split(":", 1)[1]
  accs = await db_fetchall("SELECT id, phone, price FROM accounts WHERE country=$1 AND status='available' LIMIT 10", (country,))
  kb = [[InlineKeyboardButton(text=f"{mask_phone(acc['phone'])} | {acc['price']}$", callback_data=f"buy_acc:{acc['id']}", style="success")] for acc in accs] or [[InlineKeyboardButton(text="لا توجد حسابات متاحة حالياً (القسم فارغ)", callback_data="noop")]]
  kb.append([InlineKeyboardButton(text="🔙 عودة", callback_data="buy_menu", style="primary")])
  await safe_edit_or_send(c.message, text=f"📱 حسابات {country}:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data.startswith("buy_acc:"))
async def buy_account(c: CallbackQuery):
  aid = int(c.data.split(":", 1)[1])
  acc = await db_fetchone("SELECT phone, price, country, session_2fa_pass FROM accounts WHERE id=$1 AND status='available'", (aid,))
  if not acc:
    return await c.answer("تم بيعه أو لم يعد متاحاً", show_alert=True)
  phone, price, country = acc["phone"], acc["price"], acc["country"]
  uid = c.from_user.id
  bal = await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,))
  if not bal or bal[0] < price:
    return await c.answer("رصيدك غير كافٍ", show_alert=True)
  await db_execute("UPDATE users SET balance = balance - $1 WHERE user_id=$2", (price, uid))
  await db_execute("UPDATE accounts SET status='processing' WHERE id=$1", (aid,))
  await notify_balance_change(uid, -float(price), f"شراء حساب ({country})")
  fp = f"+{phone}" if not phone.startswith("+") else phone
  await send_audit_log(uid, "طلب شراء حساب فردي مكتمل 🛒", f"🌍 الدولة: <b>{country}</b>\n📞 الرقم: <code>{fp}</code>\n💰 السعر المخصوم: <b>{price:.2f}$</b>")
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=" نسخ الرقم", copy_text=CopyTextButton(text=fp), style="success")], [InlineKeyboardButton(text="🔑 جلب الكود", callback_data=f"req:{aid}", style="success"), InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")]])
  await safe_edit_or_send(c.message, text=f"✅ تم الشراء بنجاح!\n\n📞 الرقم: <code>{fp}</code>\n💰 السعر: {price}$\n🌍 القسم: {country}\n\n🔴 اضغط على 'جلب الكود' عندما يطلب التطبيق رمز التحقق.", parse_mode=ParseMode.HTML, reply_markup=kb)


async def get_real_code(msg: Message, phone, aid, country, uid, fa):
  sr = await db_fetchone("SELECT session_file, status FROM accounts WHERE id=$1", (aid,))
  if not sr:
    return
  sess_file, current_status = sr["session_file"], sr["status"]
  client = TelegramClient(os.path.join(SESSIONS_DIR, sess_file), API_ID, API_HASH)
  found = False
  try:
    await client.connect()
    if not await client.is_user_authorized():
      raise Exception("Invalid Session")
    try:
      await client.get_me()
    except SessionPasswordNeededError:
      if fa:
        try:
          await client.sign_in(password=fa)
        except Exception:
          await msg.answer("❌ خطأ في كلمة 2FA المسجلة.")
          if current_status != "sold":
            await refund(aid, uid)
          return
      else:
        await msg.answer("❌ الحساب محمي ولا توجد كلمة مرور مسجلة.")
        if current_status != "sold":
          await refund(aid, uid)
        return
    for _ in range(18):
      await asyncio.sleep(5)
      try:
        async for m in client.iter_messages(777000, limit=5):
          if m.text:
            match = re.search(r"\b(\d{5})\b", m.text)
            if match:
              found, code = True, match.group(1)
              kb_rows = [[InlineKeyboardButton(text=" نسخ الكود", copy_text=CopyTextButton(text=code), style="success")]]
              if fa:
                kb_rows.append([InlineKeyboardButton(text="🔐 نسخ كلمة المرور", copy_text=CopyTextButton(text=fa), style="primary")])
              kb_rows.extend([[InlineKeyboardButton(text="🔄 إعادة جلب الكود", callback_data=f"req:{aid}", style="primary"), InlineKeyboardButton(text="🚪 تسجيل الخروج", callback_data=f"logout:{aid}", style="danger")], [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")]])
              fp = f"+{phone}" if not phone.startswith("+") else phone
              fa_txt = fa or "غير موجودة"
              await safe_edit_or_send(msg, text=f"✅ تم استلام رمز التحقق!\n\n📞 الرقم: <code>{fp}</code>\n🔢 رمز الدخول: <code>{code}</code>\n🔐 كلمة المرور (2FA): <code>{fa_txt}</code>\n\n⚠️ اضغط تسجيل الخروج بعد الانتهاء لحماية الحساب\n⏳ سيتم الخروج تلقائياً بعد 10 دقائق", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows))
              if current_status != "sold":
                acc_price = (await db_fetchone("SELECT price FROM accounts WHERE id=$1", (aid,)))["price"]
                conn = await asyncpg.connect(DATABASE_URL)
                try:
                  order_id = (await conn.fetchrow("INSERT INTO orders (user_id, phone, price, date) VALUES ($1, $2, $3, $4) RETURNING id", uid, phone, acc_price, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))["id"]
                finally:
                  await conn.close()
                try:
                  bot_u = (await bot.get_me()).username
                  now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                  await bot.send_message(NOTIFICATION_CHANNEL, f"✅ تم شراء حساب جديد من البوت\n\n🌍 الدولة : {country}\n📱 المنصة : تليجرام\n📞 الرقم : {fp[:-3]}***\n💰 السعر : ${acc_price}\n👤 العميل : {str(uid)[:-3]}***\n🔢 كود التفعيل : {code}\n🔖 رقم الطلب : {order_id}\n🕒 التاريخ و الوقت : {now_dt}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🤖 الذهاب للبوت", url=f"https://t.me/{bot_u}", style="success")]]))
                except Exception:
                  pass
                await send_audit_log(uid, "اكتمال شراء حساب واستلام الكود ✅", f"🔖 رقم الطلب: <code>{order_id}</code>\n🌍 الدولة: <b>{country}</b>\n📞 الرقم: <code>{fp}</code>\n🔢 الكود: <code>{code}</code>\n🔐 2FA: <code>{fa or 'لا يوجد'}</code>\n💰 السعر: <b>${acc_price:.2f}</b>")
                await db_execute("UPDATE accounts SET status='sold' WHERE id=$1", (aid,))
                if aid in pending_logouts:
                  pending_logouts[aid].cancel()
                pending_logouts[aid] = asyncio.create_task(auto_logout(aid, uid, fp, sess_file))
              break
      except Exception:
        continue
      if found:
        break
    if not found:
      if current_status != "sold":
        await msg.answer("⏰ لم يصل رمز التحقق خلال الوقت المحدد. تم استرجاع الرصيد.")
        await refund(aid, uid)
      else:
        await msg.answer("⏰ لم يصل رمز تحقق جديد.")
  except Exception as e:
    logger.error(f"Login error: {e}")
    if current_status != "sold":
      await msg.answer("❌ حدث خطأ أثناء الدخول للجلسة. تم استرجاع الرصيد.")
      await refund(aid, uid)
    else:
      await msg.answer("❌ تعذر الاتصال بالجلسة.")
  finally:
    try:
      await client.disconnect()
    except Exception:
      pass


@router.callback_query(F.data.startswith("req:"))
async def req_code(c: CallbackQuery):
  aid = int(c.data.split(":", 1)[1])
  acc = await db_fetchone("SELECT phone, country, session_2fa_pass FROM accounts WHERE id=$1", (aid,))
  if not acc:
    return await c.answer("الحساب غير موجود", show_alert=True)
  p_clean = acc["phone"].lstrip("+")
  await safe_edit_or_send(c.message, text=f"⏳ جاري جلب رمز التحقق لـ +{p_clean}...\nقم بطلب الكود في تطبيق تيليجرام الآن.")
  asyncio.create_task(get_real_code(c.message, acc["phone"], aid, acc["country"], c.from_user.id, acc["session_2fa_pass"]))


@router.callback_query(F.data.startswith("logout:"))
async def logout_session(c: CallbackQuery):
  aid = int(c.data.split(":", 1)[1])
  if aid in pending_logouts:
    pending_logouts[aid].cancel()
    del pending_logouts[aid]
  acc = await db_fetchone("SELECT phone, session_file FROM accounts WHERE id=$1", (aid,))
  if not acc:
    return await c.answer("الحساب غير موجود", show_alert=True)
  p_clean = acc["phone"].lstrip("+")
  path = os.path.join(SESSIONS_DIR, acc["session_file"])
  client = TelegramClient(path, API_ID, API_HASH)
  try:
    await client.connect()
    await client.log_out()
    await send_audit_log(c.from_user.id, "تسجيل خروج من الجلسة 🚪", f"📞 الرقم: <code>+{p_clean}</code>\n✅ تم تسجيل الخروج يدوياً.")
    await safe_edit_or_send(c.message, text=f"📞 +{p_clean}\n\n✅ تم تسجيل الخروج بنجاح وحماية الحساب", reply_markup=back_kb("main_menu"))
  except Exception:
    await safe_edit_or_send(c.message, text=f"📞 +{p_clean}\n\n❌ حدث خطأ أثناء تسجيل الخروج أو تم الخروج مسبقاً", reply_markup=back_kb("main_menu"))
  finally:
    try:
      await client.disconnect()
    except Exception:
      pass
    if os.path.exists(path):
      try:
        os.remove(path)
      except Exception:
        pass


async def auto_logout(aid, uid, phone, sess):
  await asyncio.sleep(600)
  if aid not in pending_logouts:
    return
  del pending_logouts[aid]
  path = os.path.join(SESSIONS_DIR, sess)
  client = TelegramClient(path, API_ID, API_HASH)
  try:
    await client.connect()
    await client.log_out()
    await send_audit_log(uid, "تسجيل خروج تلقائي ⏰", f"📞 الرقم: <code>{phone}</code>\n✅ تم الخروج تلقائياً بعد 10 دقائق.")
    try:
      await bot.send_message(uid, f"⏰ تسجيل خروج تلقائي\n\n📞 {phone}\n✅ تم تسجيل الخروج من البوت بعد 10 دقائق لحماية حسابك.")
    except Exception:
      pass
  except Exception:
    pass
  finally:
    try:
      await client.disconnect()
    except Exception:
      pass
    if os.path.exists(path):
      try:
        os.remove(path)
      except Exception:
        pass


async def refund(aid, uid):
  try:
    p_row = await db_fetchone("SELECT price, status, phone FROM accounts WHERE id=$1", (aid,))
    if p_row and p_row["status"] == "processing":
      await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (p_row["price"], uid))
      await db_execute("UPDATE accounts SET status='corrupted' WHERE id=$1", (aid,))
      await notify_balance_change(uid, float(p_row["price"]), f"استرجاع رصيد حساب ({p_row['phone']})")
      await send_audit_log(uid, "استرجاع رصيد تلقائي ↩️", f"📞 الرقم: <code>{p_row['phone']}</code>\n💵 المبلغ المسترجع: <b>+{float(p_row['price']):.2f}$</b>")
  except Exception:
    pass


@router.callback_query(F.data == "settings_menu")
async def settings_menu(c: CallbackQuery):
  kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⚖️ شروط الاستخدام", callback_data="terms_of_use", style="primary"), InlineKeyboardButton(text="🛠️ الدعم الفني", url="https://t.me/hattab7657", style="success")], [InlineKeyboardButton(text="👨‍💻 مطور البوت", url="https://t.me/hattab7657", style="primary")], [InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")]])
  await safe_edit_or_send(c.message, text="⚙️ الإعدادات والمعلومات\n\nاختر الخيار المطلوب: ", reply_markup=kb)


@router.callback_query(F.data == "terms_of_use")
async def show_terms(c: CallbackQuery):
  await safe_edit_or_send(c.message, text="📜 شروط الاستخدام\n\n1️⃣ الاستخدام المشروع: جميع الحسابات المباعة عبر هذا البوت مخصصة للاستخدام في ما يرضي الله تعالى فقط.\n\n2️⃣ إخلاء المسؤولية: البوت ومطوروه يتبرؤون تماماً من أي استخدام مسيء أو غير قانوني للحسابات.\n\n3️⃣ مكافحة الاحتيال: أي محاولة للاحتيال على البوت ستؤدي إلى حظر حسابك نهائياً ومصادرة رصيدك.", reply_markup=back_kb("settings_menu"))


@router.callback_query(F.data == "buy_sessions_zip")
async def buy_sessions_zip_start(c: CallbackQuery, state: FSMContext):
  all_cats_dict = {r["country"]: 0 for r in await db_fetchall("SELECT country FROM categories ORDER BY country")}
  for r in await db_fetchall("SELECT country, COUNT(*) FROM accounts WHERE status='available' GROUP BY country"):
    all_cats_dict[r["country"]] = r["count"] if "count" in r else r[1]
  kb = [[InlineKeyboardButton(text=f"{n} ({cnt} متاح)", callback_data=f"sess_cat:{n}", style="primary")] for n, cnt in sorted(all_cats_dict.items())] or [[InlineKeyboardButton(text="لا يوجد جلسات متاحة حالياً", callback_data="noop")]]
  kb.append([InlineKeyboardButton(text="🔙 عودة", callback_data="main_menu", style="primary")])
  await safe_edit_or_send(c.message, text="📦 شراء جلسات تيليجرام (ZIP)\n\nاختر القسم المطلوب:", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data.startswith("sess_cat:"))
async def sess_cat_select(c: CallbackQuery, state: FSMContext):
  country = c.data.split(":", 1)[1]
  avail = (await db_fetchone("SELECT COUNT(*) FROM accounts WHERE country=$1 AND status='available'", (country,)))[0]
  if avail < 2:
    return await c.answer("❌ عذراً، يجب توفر جلستين على الأقل للشراء", show_alert=True)
  await state.update_data(sess_country=country, max_avail=avail)
  await state.set_state(BuySessionStates.enter_count)
  await safe_edit_or_send(c.message, text=f"🌍 القسم: {country}\n✅ المتاح: {avail}\n\n⚠️ الحد الأدنى للطلب: 2 جلسات\n⚠️ الحد الأقصى: {avail} جلسات\n\n🔢 أرسل العدد المطلوب:", reply_markup=back_kb("buy_sessions_zip"))


@router.message(BuySessionStates.enter_count)
async def process_session_count(msg: Message, state: FSMContext):
  try:
    count = int(msg.text.strip())
  except ValueError:
    return await msg.reply("❌ أرسل رقماً صحيحاً.")
  data = await state.get_data()
  country, max_avail, uid = data.get("sess_country"), data.get("max_avail", 0), msg.from_user.id
  if count < 2:
    return await msg.reply("❌ الحد الأدنى للطلب هو 2 جلسات.")
  if count > max_avail:
    return await msg.reply(f"❌ العدد المطلوب ({count}) أكبر من المتاح ({max_avail}).")
  accs = await db_fetchall("SELECT id, phone, session_file, price FROM accounts WHERE country=$1 AND status='available' LIMIT $2", (country, count))
  if len(accs) < count:
    await state.clear()
    return await msg.reply(f"❌ المتاح حالياً {len(accs)} فقط. حاول مرة أخرى.", reply_markup=main_kb(uid))
  total_price = sum(a["price"] for a in accs)
  bal = (await db_fetchone("SELECT balance FROM users WHERE user_id=$1", (uid,)) or [0])[0]
  if bal < total_price:
    await state.clear()
    return await msg.reply(f"❌ رصيد غير كافٍ.\nالمطلوب: {total_price:.2f}$\nرصيدك: {bal:.2f}$", reply_markup=main_kb(uid))
  await state.clear()
  await db_execute("UPDATE users SET balance = balance - $1 WHERE user_id=$2", (total_price, uid))
  await notify_balance_change(uid, -float(total_price), f"شراء حزمة جلسات ZIP ({country} x{count})")
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    await conn.execute("UPDATE accounts SET status='processing' WHERE id = ANY($1::int[])", [a["id"] for a in accs])
  finally:
    await conn.close()
  processing_msg = await msg.reply("⏳ جاري فحص الجلسات وتجهيز الملف... يرجى الانتظار.")
  asyncio.create_task(prepare_and_send_sessions(msg, uid, accs, country, processing_msg))


async def prepare_and_send_sessions(msg: Message, uid, accs, country, processing_msg: Message):
  valid_sessions, passwords_content, caption_passwords, actual_paid = [], "=== بيانات الجلسات ===\n\n", [], 0.0
  for acc in accs:
    aid, phone, sess_file, price = acc["id"], acc["phone"], acc["session_file"], acc["price"]
    path = os.path.join(SESSIONS_DIR, sess_file)
    if not os.path.exists(path):
      await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (price, uid))
      await db_execute("UPDATE accounts SET status='corrupted' WHERE id=$1", (aid,))
      await notify_balance_change(uid, float(price), f"استرجاع جلسة تالفة ({phone})")
      continue
    is_valid, client = False, TelegramClient(path, API_ID, API_HASH)
    try:
      await client.connect()
      is_valid = await client.is_user_authorized()
    except Exception:
      pass
    finally:
      try:
        await client.disconnect()
      except Exception:
        pass
    if is_valid:
      fa_row = await db_fetchone("SELECT session_2fa_pass FROM accounts WHERE id=$1", (aid,))
      fa = fa_row[0] if fa_row else None
      valid_sessions.append((aid, path, sess_file, phone, fa, price))
      actual_paid += price
      p_clean = phone.lstrip("+")
      fa_txt = fa if fa else "بدون"
      passwords_content += f"Phone: +{p_clean}\n2FA: {fa if fa else 'None'}\n{'-'*30}\n"
      caption_passwords.append(f"📞 +{p_clean} | 🔐 <code>{fa_txt}</code>")
    else:
      await db_execute("UPDATE users SET balance = balance + $1 WHERE user_id=$2", (price, uid))
      await db_execute("UPDATE accounts SET status='corrupted' WHERE id=$1", (aid,))
      await notify_balance_change(uid, float(price), f"استرجاع جلسة غير صالحة ({phone})")
  if not valid_sessions:
    await processing_msg.edit_text("❌ للأسف، جميع الجلسات المختارة كانت غير صالحة. تم إرجاع المبلغ بالكامل.")
    return await send_audit_log(uid, "فشل طلب حزمة ZIP واسترجاع المبلغ ⚠️", f"🌍 القسم: <b>{country}</b>\n❌ لم تكن أي جلسة صالحة وتم إرجاع الرصيد.")
  zip_buffer = io.BytesIO()
  with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
    for _, path, sess_file, _, _, _ in valid_sessions:
      zipf.write(path, arcname=sess_file)
    zipf.writestr("passwords.txt", passwords_content)
  zip_buffer.seek(0)
  zip_filename = f"Sessions_{country}_{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
  conn = await asyncpg.connect(DATABASE_URL)
  try:
    for aid, _, _, phone, _, price in valid_sessions:
      await conn.execute("UPDATE accounts SET status='sold' WHERE id=$1", aid)
      await conn.execute("INSERT INTO orders (user_id, phone, price, date) VALUES ($1, $2, $3, $4)", uid, phone, price, datetime.now().strftime("%Y/%m/%d %H:%M"))
  finally:
    await conn.close()
  pt = "\n".join(caption_passwords[:15]) + ("\n... (باقي التفاصيل داخل ملف passwords.txt)" if len(caption_passwords) > 15 else "")
  try:
    await msg.answer_document(document=BufferedInputFile(zip_buffer.read(), filename=zip_filename), caption=f"✅ تم شراء الجلسات بنجاح!\n\n🌍 القسم: {country}\n🔢 العدد الصالح: {len(valid_sessions)}\n💰 المبلغ المخصوم: {actual_paid:.2f}$\n\n🔐 <b>كلمات المرور (2FA):</b>\n{pt}\n\n📎 تم إرفاق ملف passwords.txt داخل الأرشيف.", parse_mode=ParseMode.HTML)
    await processing_msg.delete()
    try:
      bot_u = (await bot.get_me()).username
      now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
      await bot.send_message(NOTIFICATION_CHANNEL, f"✅ تم شراء حزمة جلسات (ZIP) جديدة من البوت\n\n🌍 القسم : {country}\n📦 العدد : {len(valid_sessions)} جلسة\n💰 السعر الإجمالي : ${actual_paid:.2f}\n👤 العميل : {str(uid)[:-3]}***\n🕒 التاريخ و الوقت : {now_dt}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🤖 الذهاب للبوت", url=f"https://t.me/{bot_u}", style="success")]]))
    except Exception:
      pass
    pl = "\n".join([f"• <code>+{s[3].lstrip('+')}</code>" for s in valid_sessions[:20]]) + (f"\n... (+{len(valid_sessions) - 20} أرقام أخرى)" if len(valid_sessions) > 20 else "")
    await send_audit_log(uid, "شراء حزمة جلسات ZIP مكتمل 📦", f"🌍 القسم: <b>{country}</b>\n📦 العدد الصالح: <b>{len(valid_sessions)}</b>\n💰 المبلغ المخصوم: <b>${actual_paid:.2f}</b>\n📞 الأرقام:\n{pl}")
  except Exception as e:
    logger.error(f"Error sending ZIP: {e}")
    await processing_msg.edit_text("❌ حدث خطأ أثناء إرسال الملف. تواصل مع الدعم.")


async def web_server():

  async def handle(request):
    return web.Response(text="Bot is running!")

  app = web.Application()
  app.router.add_get("/", handle)
  runner = web.AppRunner(app)
  await runner.setup()
  site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 10000)))
  await site.start()
  logger.info("Web server started")


async def main():
  await init_db()
  await load_settings_from_db()
  await load_admins_from_db()
  await web_server()
  await test_audit_group_connection()
  await check_tglion_env_and_notify_admins()
  await dp.start_polling(bot)


if __name__ == "__main__":
  asyncio.run(main())
