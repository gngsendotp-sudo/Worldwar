import asyncio, json, random, logging, traceback, time, os, zipfile, tempfile, shutil, copy, threading, math, re
from pathlib import Path
from datetime import datetime, date, timedelta
from os import system as os_system, name as os_name
from rubka.asynco import Robot
from rubka.context import Message
from rubka.keypad import ChatKeypadBuilder

# ---------- Logging ----------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot_errors.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ارسال گروهی با هم‌زمانی محدود برای کاهش زمان انتظار
BULK_SEND_CONCURRENCY = 12

async def send_many(bot_instance, recipients, message):
    """Send to every unique recipient; normalize escaped newlines and isolate failures."""
    semaphore = asyncio.Semaphore(BULK_SEND_CONCURRENCY)
    clean_message = str(message).replace('\\n', '\n').replace('\\r', '\r')
    unique_recipients = list(dict.fromkeys(str(r) for r in recipients if r is not None and str(r).strip()))

    async def _send(recipient):
        async with semaphore:
            try:
                await bot_instance.send_message(recipient, clean_message)
                return True
            except Exception as exc:
                logger.warning("Bulk message failed for %s: %s", recipient, exc)
                return False

    results = await asyncio.gather(*(_send(recipient) for recipient in unique_recipients))
    return sum(results)


# ---------- تنظیمات اصلی (برای اجرای مستقیم با Python) ----------
# فقط توکن ربات را در همین یک خط وارد کنید.
BOT_TOKEN = 'CJIFCC0FRXNFGLIRJEYLHACTQBBLISUJTQMXADDKGTQLBASKCNTEFPZXDFBQPPGD'.strip()

# فقط دو جایگاه برای شناسه ادمین‌ها:
ADMINS = [
    "b0KPggh0nOE08fffaf81200683b191fd",  # ادمین اول
    "b0KPggh0BTNo0c7ceb3b72df495afbf3",  # ادمین دوم
    "b0K8dPT0BTNo0a52ed14ee708b63a067",  # ادمین سوم
]

# رمز پنل ادمین فقط از این یک خط خوانده می‌شود.
ADMIN_PASSWORD = 'admin090hk989897877'.strip()

# GapGPT advisor (OpenAI-compatible Chat Completions API)
AI_API_BASE = 'https://api.gapgpt.ir/v1'
AI_API_KEY = 'sk-ebo3UB8De0MogU6iBl5d6QicDJ6jz2BKXYnkd9vIVdGGlmuf'.strip()
AI_MODEL = 'gpt-4o-mini'
AI_DAILY_LIMIT = 5
# کلید مستقل برای هوش مصنوعی کشور BOT_AI؛ کلید مشاور و بورس بالا دست‌نخورده می‌ماند.
BOT_AI_API_KEY = 'sk-RPaGvM4GgLT7ktYkrmtB6Z58gzjVLJY2ZHLIH7uBPLcvyd7f'.strip()
BOT_AI_API_MODEL = AI_MODEL
BOT_AI_MAX_CALLS_PER_DAY = 24
ADMIN_USERNAME = "@Admin_GNG"
DATA_FILE = Path("worldwar_data.json")
COUNTRIES_FILE = Path("countries_data.json")
UN_FILE = Path("un_data.json")
ALLIANCE_FILE = Path("alliance_data.json")
BOT_STATUS_FILE = Path("bot_status.json")

F = {"b":"**","i":"_","m":"`","l":"▬"*30,"a":"➤","s":"★","f":"🔥","c":"♛","sh":"🛡","sw":"⚔","co":"💵","d":"◆","ch":"✅","cr":"❌","sk":"💀","t":"🏆","g":"🌐","bo":"💥","h":"🤝","be":"🗡️"}

MAX_WARNINGS = 3
RULES_TEXT = (
    "📜 قوانین World War AM (World War سابق)\n\n"
    "⚠️ هر فحش یا توهین = ۱ اخطار.\n"
    "🔴 مجموع اخطارها حداکثر ۳ عدد است.\n"
    "🚫 با رسیدن به ۳ اخطار، کشور شما ریست و حساب شما مسدود می‌شود.\n"
    "💰 پول پرداخت‌شده برای پک‌ها و خریدها به هیچ عنوان پس داده نمی‌شود.\n"
    "⚔️ سوءاستفاده از باگ، اسپم و ایجاد مزاحمت نیز می‌تواند اخطار داشته باشد.\n"
    "🛡️ قوانین برای همه کاربران یکسان است."
)
# واژه‌های پایه برای تشخیص توهین؛ فهرست عمداً کوتاه نگه داشته شده تا خطای تشخیص کم شود.
BAD_WORDS = {
    "احمق","بی شعور","بی‌شعور","کسخل","کودن","نفهم","حرومزاده","حرامزاده",
    "گمشو","دهنتو ببند","خفه شو","عوضی","فحش","fuck","shit"
}


COUNTRIES = [
    {"code":"US","flag":"🇺🇸","name":"آمریکا","emoji":"🦅","bonus":500},
    {"code":"GB","flag":"🇬🇧","name":"بریتانیا","emoji":"👑","bonus":400},
    {"code":"FR","flag":"🇫🇷","name":"فرانسه","emoji":"🗼","bonus":350},
    {"code":"DE","flag":"🇩🇪","name":"آلمان","emoji":"🦅","bonus":450},
    {"code":"IT","flag":"🇮🇹","name":"ایتالیا","emoji":"🍕","bonus":300},
    {"code":"CA","flag":"🇨🇦","name":"کانادا","emoji":"🍁","bonus":350},
    {"code":"ES","flag":"🇪🇸","name":"اسپانیا","emoji":"💃","bonus":300},
    {"code":"GR","flag":"🇬🇷","name":"یونان","emoji":"🏛","bonus":200},
    {"code":"NL","flag":"🇳🇱","name":"هلند","emoji":"🌷","bonus":250},
    {"code":"NO","flag":"🇳🇴","name":"نروژ","emoji":"🏔","bonus":200},
    {"code":"JP","flag":"🇯🇵","name":"ژاپن","emoji":"🗾","bonus":400},
    {"code":"RU","flag":"🇷🇺","name":"روسیه","emoji":"🐻","bonus":500},
    {"code":"CN","flag":"🇨🇳","name":"چین","emoji":"🐉","bonus":500},
    {"code":"IR","flag":"🇮🇷","name":"ایران","emoji":"🦁","bonus":350},
    {"code":"IN","flag":"🇮🇳","name":"هند","emoji":"🐘","bonus":450},
    {"code":"KP","flag":"🇰🇵","name":"کره شمالی","emoji":"💣","bonus":300},
    {"code":"IL","flag":"✡️","name":"اسرائیل","emoji":"🕎","bonus":350},
    {"code":"SA","flag":"🇸🇦","name":"عربستان","emoji":"🕋","bonus":400},
    {"code":"TR","flag":"🇹🇷","name":"ترکیه","emoji":"🕌","bonus":300},
    {"code":"BR","flag":"🇧🇷","name":"برزیل","emoji":"⚽","bonus":300},
    {"code":"AE","flag":"🇦🇪","name":"امارات","emoji":"🏙","bonus":400},
    {"code":"PK","flag":"🇵🇰","name":"پاکستان","emoji":"⭐","bonus":250},
    {"code":"EG","flag":"🇪🇬","name":"مصر","emoji":"🏺","bonus":250},
    {"code":"KR","flag":"🇰🇷","name":"کره جنوبی","emoji":"🎵","bonus":300},
    {"code":"SY","flag":"🇸🇾","name":"سوریه","emoji":"🏛","bonus":150},
    {"code":"VN","flag":"🇻🇳","name":"ویتنام","emoji":"🌴","bonus":200},
    {"code":"VE","flag":"🇻🇪","name":"ونزوئلا","emoji":"🛢","bonus":200},
    {"code":"CU","flag":"🇨🇺","name":"کوبا","emoji":"🚬","bonus":150},
    {"code":"ET","flag":"🇪🇹","name":"اتیوپی","emoji":"☕","bonus":150},
    {"code":"LB","flag":"🇱🇧","name":"لبنان","emoji":"🌲","bonus":150},
    {"code":"PS","flag":"🇵🇸","name":"فلسطین","emoji":"🕊","bonus":200},
    {"code":"ZA","flag":"🇿🇦","name":"آفریقای جنوبی","emoji":"🦁","bonus":200},
    {"code":"IQ","flag":"🇮🇶","name":"عراق","emoji":"🏛","bonus":200},
    {"code":"AU","flag":"🇦🇺","name":"استرالیا","emoji":"🦘","bonus":350},
    {"code":"NZ","flag":"🇳🇿","name":"نیوزیلند","emoji":"🥝","bonus":220},
    {"code":"MX","flag":"🇲🇽","name":"مکزیک","emoji":"🌵","bonus":280},
    {"code":"AR","flag":"🇦🇷","name":"آرژانتین","emoji":"⚽","bonus":320},
    {"code":"CL","flag":"🇨🇱","name":"شیلی","emoji":"🏔","bonus":220},
    {"code":"CO","flag":"🇨🇴","name":"کلمبیا","emoji":"☕","bonus":240},
    {"code":"PE","flag":"🇵🇪","name":"پرو","emoji":"🦙","bonus":210},
    {"code":"UY","flag":"🇺🇾","name":"اروگوئه","emoji":"⚽","bonus":190},
    {"code":"PY","flag":"🇵🇾","name":"پاراگوئه","emoji":"🌿","bonus":160},
    {"code":"BO","flag":"🇧🇴","name":"بولیوی","emoji":"⛰️","bonus":150},
    {"code":"EC","flag":"🇪🇨","name":"اکوادور","emoji":"🌋","bonus":170},
    {"code":"GY","flag":"🇬🇾","name":"گویان","emoji":"🌴","bonus":130},
    {"code":"SR","flag":"🇸🇷","name":"سورینام","emoji":"🌳","bonus":120},
    {"code":"FJ","flag":"🇫🇯","name":"فیجی","emoji":"🌴","bonus":100},
    {"code":"PT","flag":"🇵🇹","name":"پرتغال","emoji":"⚓","bonus":280},
    {"code":"IE","flag":"🇮🇪","name":"ایرلند","emoji":"☘️","bonus":210},
    {"code":"IS","flag":"🇮🇸","name":"ایسلند","emoji":"❄️","bonus":180},
    {"code":"SE","flag":"🇸🇪","name":"سوئد","emoji":"🛡️","bonus":260},
    {"code":"FI","flag":"🇫🇮","name":"فنلاند","emoji":"❄️","bonus":240},
    {"code":"DK","flag":"🇩🇰","name":"دانمارک","emoji":"⚔️","bonus":230},
    {"code":"PL","flag":"🇵🇱","name":"لهستان","emoji":"🦅","bonus":260},
    {"code":"CZ","flag":"🇨🇿","name":"چک","emoji":"🏰","bonus":210},
    {"code":"SK","flag":"🇸🇰","name":"اسلواکی","emoji":"🏔","bonus":160},
    {"code":"HU","flag":"🇭🇺","name":"مجارستان","emoji":"🦅","bonus":190},
    {"code":"RO","flag":"🇷🇴","name":"رومانی","emoji":"🏰","bonus":200},
    {"code":"BG","flag":"🇧🇬","name":"بلغارستان","emoji":"🌹","bonus":170},
    {"code":"RS","flag":"🇷🇸","name":"صربستان","emoji":"🦅","bonus":180},
    {"code":"HR","flag":"🇭🇷","name":"کرواسی","emoji":"♟️","bonus":200},
    {"code":"HT","flag":"🇭🇹","name":"هائیتی","emoji":"🌴","bonus":110},
    {"code":"SI","flag":"🇸🇮","name":"اسلوونی","emoji":"🏔","bonus":150},
    {"code":"AL","flag":"🇦🇱","name":"آلبانی","emoji":"🦅","bonus":140},
    {"code":"DO","flag":"🇩🇴","name":"جمهوری دومینیکن","emoji":"🌴","bonus":140},
    {"code":"TT","flag":"🇹🇹","name":"ترینیداد و توباگو","emoji":"🌊","bonus":110},
    {"code":"JM","flag":"🇯🇲","name":"جامائیکا","emoji":"🎵","bonus":130},
    {"code":"UA","flag":"🇺🇦","name":"اوکراین","emoji":"🌾","bonus":280},
    {"code":"BY","flag":"🇧🇾","name":"بلاروس","emoji":"🌲","bonus":190},
    {"code":"MD","flag":"🇲🇩","name":"مولداوی","emoji":"🍇","bonus":130},
    {"code":"LT","flag":"🇱🇹","name":"لیتوانی","emoji":"🌲","bonus":150},
    {"code":"LV","flag":"🇱🇻","name":"لتونی","emoji":"🌲","bonus":145},
    {"code":"EE","flag":"🇪🇪","name":"استونی","emoji":"💻","bonus":150},
    {"code":"GE","flag":"🇬🇪","name":"گرجستان","emoji":"🍇","bonus":170},
    {"code":"AM","flag":"🇦🇲","name":"ارمنستان","emoji":"⛰️","bonus":140},
    {"code":"AZ","flag":"🇦🇿","name":"آذربایجان","emoji":"🔥","bonus":190},
    {"code":"KZ","flag":"🇰🇿","name":"قزاقستان","emoji":"🐎","bonus":240},
    {"code":"UZ","flag":"🇺🇿","name":"ازبکستان","emoji":"🏜️","bonus":190},
    {"code":"TM","flag":"🇹🇲","name":"ترکمنستان","emoji":"🐎","bonus":150},
    {"code":"KG","flag":"🇰🇬","name":"قرقیزستان","emoji":"🏔","bonus":140},
    {"code":"TJ","flag":"🇹🇯","name":"تاجیکستان","emoji":"⛰️","bonus":140},
    {"code":"MN","flag":"🇲🇳","name":"مغولستان","emoji":"🐎","bonus":180},
    {"code":"AF","flag":"🇦🇫","name":"افغانستان","emoji":"🏔","bonus":170},
    {"code":"BD","flag":"🇧🇩","name":"بنگلادش","emoji":"🌊","bonus":180},
    {"code":"LK","flag":"🇱🇰","name":"سریلانکا","emoji":"🌴","bonus":170},
    {"code":"NP","flag":"🇳🇵","name":"نپال","emoji":"🏔","bonus":180},
    {"code":"BT","flag":"🇧🇹","name":"بوتان","emoji":"🐉","bonus":110},
    {"code":"MM","flag":"🇲🇲","name":"میانمار","emoji":"🌴","bonus":150},
    {"code":"TH","flag":"🇹🇭","name":"تایلند","emoji":"🐘","bonus":220},
    {"code":"MY","flag":"🇲🇾","name":"مالزی","emoji":"🌴","bonus":230},
    {"code":"SG","flag":"🇸🇬","name":"سنگاپور","emoji":"🏙️","bonus":300},
    {"code":"ID","flag":"🇮🇩","name":"اندونزی","emoji":"🌋","bonus":240},
    {"code":"PH","flag":"🇵🇭","name":"فیلیپین","emoji":"🌊","bonus":200},
    {"code":"KH","flag":"🇰🇭","name":"کامبوج","emoji":"🏯","bonus":130},
    {"code":"LA","flag":"🇱🇦","name":"لائوس","emoji":"🌿","bonus":120},
    {"code":"BN","flag":"🇧🇳","name":"برونئی","emoji":"🛢️","bonus":150},
    {"code":"TL","flag":"🇹🇱","name":"تیمور شرقی","emoji":"🌊","bonus":100},
    {"code":"WS","flag":"🇼🇸","name":"ساموآ","emoji":"🌴","bonus":100},
    {"code":"QA","flag":"🇶🇦","name":"قطر","emoji":"🏙️","bonus":280},
    {"code":"KW","flag":"🇰🇼","name":"کویت","emoji":"🛢️","bonus":260},
    {"code":"BH","flag":"🇧🇭","name":"بحرین","emoji":"🌊","bonus":200},
    {"code":"OM","flag":"🇴🇲","name":"عمان","emoji":"🏜️","bonus":220},
    {"code":"YE","flag":"🇾🇪","name":"یمن","emoji":"🏔","bonus":130},
    {"code":"JO","flag":"🇯🇴","name":"اردن","emoji":"🏜️","bonus":180},
    {"code":"TO","flag":"🇹🇴","name":"تونگا","emoji":"🌊","bonus":95},
    {"code":"MA","flag":"🇲🇦","name":"مراکش","emoji":"🕌","bonus":230},
    {"code":"DZ","flag":"🇩🇿","name":"الجزایر","emoji":"🏜️","bonus":230},
    {"code":"TN","flag":"🇹🇳","name":"تونس","emoji":"🏺","bonus":180},
    {"code":"LY","flag":"🇱🇾","name":"لیبی","emoji":"🛢️","bonus":160},
    {"code":"SD","flag":"🇸🇩","name":"سودان","emoji":"🌾","bonus":140},
    {"code":"SS","flag":"🇸🇸","name":"سودان جنوبی","emoji":"🌿","bonus":120},
    {"code":"SO","flag":"🇸🇴","name":"سومالی","emoji":"🏜️","bonus":120},
    {"code":"DJ","flag":"🇩🇯","name":"جیبوتی","emoji":"⚓","bonus":100},
    {"code":"ER","flag":"🇪🇷","name":"اریتره","emoji":"🏜️","bonus":110},
    {"code":"KE","flag":"🇰🇪","name":"کنیا","emoji":"🦁","bonus":180},
    {"code":"TZ","flag":"🇹🇿","name":"تانزانیا","emoji":"🦒","bonus":170},
    {"code":"UG","flag":"🇺🇬","name":"اوگاندا","emoji":"🦍","bonus":140},
    {"code":"RW","flag":"🇷🇼","name":"رواندا","emoji":"🌋","bonus":120},
    {"code":"GH","flag":"🇬🇭","name":"غنا","emoji":"⭐","bonus":160},
    {"code":"NG","flag":"🇳🇬","name":"نیجریه","emoji":"🦅","bonus":240},
    {"code":"CM","flag":"🇨🇲","name":"کامرون","emoji":"🦁","bonus":130},
    {"code":"SN","flag":"🇸🇳","name":"سنگال","emoji":"🦁","bonus":140},
    {"code":"CI","flag":"🇨🇮","name":"ساحل عاج","emoji":"🐘","bonus":150},
    {"code":"ML","flag":"🇲🇱","name":"مالی","emoji":"🏜️","bonus":120},
    {"code":"NE","flag":"🇳🇪","name":"نیجر","emoji":"🏜️","bonus":110},
    {"code":"MR","flag":"🇲🇷","name":"موریتانی","emoji":"🐪","bonus":110},
    {"code":"ZW","flag":"🇿🇼","name":"زیمبابوه","emoji":"🦁","bonus":130},
    {"code":"ZM","flag":"🇿🇲","name":"زامبیا","emoji":"🦅","bonus":120},
    {"code":"MZ","flag":"🇲🇿","name":"موزامبیک","emoji":"🌊","bonus":130},
    {"code":"AO","flag":"🇦🇴","name":"آنگولا","emoji":"🛢️","bonus":170},
    {"code":"NA","flag":"🇳🇦","name":"نامیبیا","emoji":"🏜️","bonus":120},
    {"code":"BW","flag":"🇧🇼","name":"بوتسوانا","emoji":"🐘","bonus":110},
    {"code":"MG","flag":"🇲🇬","name":"ماداگاسکار","emoji":"🌴","bonus":120},
    {"code":"MU","flag":"🇲🇺","name":"موریس","emoji":"🌊","bonus":100},
    {"code":"SC","flag":"🇸🇨","name":"سیشل","emoji":"🌊","bonus":100},
    {"code":"CD","flag":"🇨🇩","name":"کنگو","emoji":"🌳","bonus":150},
    {"code":"CG","flag":"🇨🇬","name":"کنگو برازاویل","emoji":"🌳","bonus":130},
    {"code":"GA","flag":"🇬🇦","name":"گابن","emoji":"🌳","bonus":120},
    {"code":"GQ","flag":"🇬🇶","name":"گینه استوایی","emoji":"🛢️","bonus":120},
    {"code":"VU","flag":"🇻🇺","name":"وانواتو","emoji":"🌋","bonus":95},
    {"code":"BJ","flag":"🇧🇯","name":"بنین","emoji":"🌴","bonus":110},
    {"code":"TG","flag":"🇹🇬","name":"توگو","emoji":"🌴","bonus":105},
    {"code":"BF","flag":"🇧🇫","name":"بورکینافاسو","emoji":"🏜️","bonus":110},
    {"code":"GN","flag":"🇬🇳","name":"گینه","emoji":"🌿","bonus":110},
    {"code":"SL","flag":"🇸🇱","name":"سیرالئون","emoji":"🌊","bonus":100},
    {"code":"LR","flag":"🇱🇷","name":"لیبریا","emoji":"🌴","bonus":100},
    {"code":"CV","flag":"🇨🇻","name":"کیپ ورد","emoji":"🌊","bonus":95},
    {"code":"GM","flag":"🇬🇲","name":"گامبیا","emoji":"🌊","bonus":95},
    {"code":"BI","flag":"🇧🇮","name":"بوروندی","emoji":"🌿","bonus":100},
    {"code":"MW","flag":"🇲🇼","name":"مالاوی","emoji":"🌿","bonus":100},
]


EQUIP = {
    "اف۲۲":(1600,"🛩","جنگنده",50),"اف۳۵":(1700,"🛩","جنگنده",60),"اف۱۶":(1500,"🛩","جنگنده",40),
    "اف۱۵":(1450,"🛩","جنگنده",35),"تایفون":(1550,"🛩","جنگنده",45),"سوخو۳۵":(1650,"🛩","جنگنده",55),
    "سوخو۵۷":(1800,"🛩","جنگنده",70),"جی۲۰":(1750,"🛩","جنگنده",65),
    "B2":(3100,"💣","بمب‌افکن",200),"B1":(2900,"💣","بمب‌افکن",180),"B52":(2600,"💣","بمب‌افکن",150),
    "موشک":(1400,"🚀","موشکی",30),"خیبرشکن":(1900,"🚀","موشکی",80),"پهپاد":(1350,"🛸","پهپادی",25),
    "تانک":(1500,"🪖","زمینی",40),"بالگرد":(1450,"🚁","هوایی",35),"زیردریایی":(1700,"🌊","دریایی",60),
    "ناو":(2100,"🚢","دریایی",100),"بمب اتم":(10000,"☢️","ویژه",1000),"بمب تزار":(9100,"💥","ویژه",800),
    "پدافند":(1300,"🛡","دفاعی",20),"اس۴۰۰":(1400,"🛡","دفاعی",30),"پاتریوت":(1380,"🛡","دفاعی",28),
    "تاد":(1420,"🛡","دفاعی",32),"گنبد":(1450,"🛡","دفاعی",35),"اس۵۰۰":(1500,"🛡","دفاعی",40),
}

PACKS = {
    "پک جنگنده":(15000,"🛩","ناوگان هوایی",{"اف۲۲":300,"اف۳۵":300,"اف۱۶":300,"اف۱۵":300,"تایفون":300,"سوخو۳۵":300,"سوخو۵۷":300,"جی۲۰":300}),
    "پک نابود":(35000,"💥","بسته قدرت بازی",{"B2":200,"B1":200,"B52":200,"موشک":200,"پهپاد":200,"تانک":100,"بالگرد":50,"زیردریایی":25,"ناو":10}),
    "پک اقتصادی":(35000,"💰","مقرون به صرفه",{"B2":100,"B1":100,"B52":100,"موشک":100,"پدافند":100,"تانک":50,"بالگرد":30,"زیردریایی":20,"ناو":10}),
    "پک افسانه":(35000,"👑","مجموعه ویژه بازی",{"موشک":350,"خیبرشکن":200,"زیردریایی":150,"ناو":100,"پدافند":200,"B2":200,"اف۳۵":200}),
    "پدافند جهان":(30000,"🛡️","تقویت تدریجی دفاع کشور",{"اس۴۰۰":100,"پاتریوت":100,"تاد":100,"گنبد":100,"اس۵۰۰":100}),
    "پک فناوری":(45000,"💻","زیرساخت و پژوهش بازی",{"مرکز تحقیقات":20,"مرکز سایبری":20,"رادار پیشرفته":25,"سامانه ارتباطی":25}),
    "پک اقتصاد":(55000,"🏦","اقتصاد و توسعه",{"بانک مرکزی":30,"بازار جهانی":30,"کارخانه تجهیزات":25,"نیروگاه انرژی":25}),
    "پک لجستیک":(65000,"📦","پشتیبانی و بازسازی بازی",{"انبار لجستیک":40,"پایگاه لجستیک":30,"مرکز پزشکی":30,"سامانه ارتباطی":20}),
    "پک پشتیبانی":(75000,"🏥","ترمیم و پایداری کشور",{"مرکز پزشکی":80,"انبار لجستیک":60,"نیروگاه انرژی":50,"سامانه ارتباطی":50}),
    "پک توسعه":(85000,"🚀","رشد فناوری و اقتصاد",{"مرکز تحقیقات":60,"مرکز سایبری":50,"ماهواره شناسایی":40,"شبکه ماهواره‌ای":30,"بازار جهانی":50,"کارخانه تجهیزات":50}),
}
# امپراتور از ترکیب همه پک‌ها ساخته می‌شود؛ مقادیر تکراری با هم جمع می‌شوند.
_emperor_items = {}
for _pack in PACKS.values():
    for _name, _amount in _pack[3].items():
        _emperor_items[_name] = _emperor_items.get(_name, 0) + _amount
_emperor_items.update({"سپر پلاسما":30, "ناوگان رباتیک":30, "ابررادار":30, "هوش مصنوعی فرماندهی":20})
PACKS["پک امپراتور"] = (150000,"👑","ترکیب کامل پک‌های بازی",_emperor_items)

EQUIP.update({
    "سپر انرژی":(2200,"🛡️","دفاعی",75), "پدافند لیزری":(2600,"🔴","دفاعی",90),
    "رادار پیشرفته":(1800,"📡","اطلاعاتی",45), "ماهواره شناسایی":(3200,"🛰️","اطلاعاتی",110),
    "شبکه ماهواره‌ای":(4800,"🌌","اطلاعاتی",180), "مرکز سایبری":(3500,"💻","فناوری",130),
    "مرکز فرماندهی":(4200,"🏰","زیرساخت",150), "ناوگان دریایی":(5200,"⚓","دریایی",220),
    "کارخانه تجهیزات":(3900,"🏭","اقتصادی",120), "بانک مرکزی":(4500,"🏦","اقتصادی",100),
    "بازار جهانی":(3000,"📈","اقتصادی",80), "انبار لجستیک":(2800,"📦","لجستیک",70),
    "نیروگاه انرژی":(3400,"⚡","زیرساخت",95), "مرکز پزشکی":(2500,"🏥","پشتیبانی",60),
    "سامانه ارتباطی":(2400,"📶","فناوری",65), "هوش مصنوعی فرماندهی":(6500,"🤖","ویژه",250),
    "سپر پلاسما":(7000,"🔰","ویژه",300), "ناوگان رباتیک":(6000,"🤖","ویژه",240),
    "مرکز تحقیقات":(5000,"🧪","فناوری",170), "ابررادار":(5600,"📡","اطلاعاتی",200),
    "پایگاه لجستیک":(3600,"🚚","لجستیک",105),
    "مرکز امداد":(3100,"🚑","پشتیبانی",85),
    "شبکه هشدار":(2700,"🔔","دفاعی",95),
    "شبکه برق هوشمند":(3300,"🔋","زیرساخت",100),
    "مرکز دیپلماسی":(3800,"🕊️","دیپلماسی",115),
    "مخزن راهبردی":(2900,"🛢️","لجستیک",80),
    "سامانه ضد اختلال":(4100,"📡","فناوری",145)
})

# افزایش قیمت تمام تجهیزات تکی؛ قیمت پک‌ها بدون تغییر می‌ماند.
EQUIP = {name: (int(info[0]) + 700, *info[1:]) for name, info in EQUIP.items()}

# فقط تجهیزات رزمیِ تعریف‌شده برای نبرد در فهرست حمله نمایش داده می‌شوند.
# تجهیزات مدیریتی، اقتصادی، دفاعی و پشتیبانی نقش غیرفعال/پسیو دارند.
ATTACK_EQUIPMENT = {
    "اف۲۲","اف۳۵","اف۱۶","اف۱۵","تایفون","سوخو۳۵","سوخو۵۷","جی۲۰",
    "B2","B1","B52","موشک","خیبرشکن","پهپاد","تانک","بالگرد",
    "زیردریایی","ناو","بمب اتم","بمب تزار","ناوگان دریایی","ناوگان رباتیک"
}
# نام‌های کوتاه برای مدیریت موجودی؛ مقدار عددی می‌تواند یک یا چندرقمی باشد.
PACKS["پک پشتیبانی"][3].update({"مرکز امداد":60,"شبکه برق هوشمند":45,"مخزن راهبردی":40})
PACKS["پک توسعه"][3].update({"مرکز دیپلماسی":35,"سامانه ضد اختلال":30,"شبکه هشدار":30})
for _name, _amount in {
    "مرکز امداد":60,"شبکه برق هوشمند":45,"مخزن راهبردی":40,
    "مرکز دیپلماسی":35,"سامانه ضد اختلال":30,"شبکه هشدار":30
}.items():
    _emperor_items[_name]=_emperor_items.get(_name,0)+_amount
PACKS["پک امپراتور"]=(150000,"👑","ترکیب کامل پک‌های بازی",_emperor_items)

# فهرست مشخص تجهیزات رزمی/راهبردی ممتاز؛ زیرساخت‌های اقتصادی و پشتیبانی مسدود نمی‌شوند.
SANCTIONED_EQUIPMENT = {
    "اف۲۲", "اف۳۵", "تایفون", "سوخو۳۵", "سوخو۵۷", "جی۲۰",
    "B2", "B1", "B52", "خیبرشکن", "زیردریایی", "ناو", "بمب اتم", "بمب تزار",
    "اس۴۰۰", "پاتریوت", "تاد", "اس۵۰۰", "سپر انرژی", "پدافند لیزری",
    "ماهواره شناسایی", "شبکه ماهواره‌ای", "مرکز سایبری", "ناوگان دریایی",
    "هوش مصنوعی فرماندهی", "سپر پلاسما", "ناوگان رباتیک", "ابررادار", "سامانه ضد اختلال"
}


# ---------- helpers ----------
def st(t,s="b"): return f"{F[s]}{t}{F[s]}"
def fn(n): return f"{n:,}"
def ml(c="▬",n=30): return c*n
def mh(t,i="🔹"): return f"{i}{ml('═',15)}{i}\n{st('  '+t+'  ','b')}\n{i}{ml('═',15)}{i}"
def mf(txt,title="",icon="📨"):
    lines=txt.split('\n')
    max_len=max((len(l) for l in lines),default=20)
    border="╔"+"═"*(max_len+2)+"╗"
    bottom="╚"+"═"*(max_len+2)+"╝"
    header=f"║ {icon} {title}".ljust(max_len+3)+"║" if title else ""
    content="\n".join("║ "+l.ljust(max_len)+" ║" for l in lines)
    return f"{border}\n{header}\n{content}\n{bottom}" if header else f"{border}\n{content}\n{bottom}"

def gid(msg,uid):
    try:
        if hasattr(msg,'author') and msg.author:
            un=getattr(msg.author,'username',None)
            if un: return f"@{un} | `{uid}`"
            fn=getattr(msg.author,'first_name',None)
            if fn: return f"{fn} | `{uid}`"
    except: pass
    try:
        sn=getattr(msg,'sender_name',None)
        if sn: return f"{sn} | `{uid}`"
    except: pass
    return f"`{uid}`"

def guser(msg):
    try:
        if hasattr(msg,'author') and msg.author:
            return getattr(msg.author,'username',None) or getattr(msg.author,'first_name',None)
    except: pass
    try: return getattr(msg,'sender_name',None)
    except: pass
    return None

def power(data,uid):
    eq=data.get("user_eq",{}).get(uid,{})
    pk=data.get("user_packs",{}).get(uid,[])
    p=0
    for name,count in eq.items():
        try: p += max(0,int(EQUIP.get(name,(0,)*4)[3])) * max(0,int(count))
        except (TypeError,ValueError): continue
    p+=len(set(pk))*500
    return p

def defense_power(data,uid):
    eq=data.get("user_eq",{}).get(uid,{})
    # تجهیزات دفاعی قدیمی + تجهیزات جدیدی که قابلیت دفاعی دارند.
    defensive_names=["پدافند","اس۴۰۰","پاتریوت","تاد","گنبد","اس۵۰۰",
                     "سپر انرژی","پدافند لیزری","مرکز سایبری","مرکز فرماندهی",
                     "نیروگاه انرژی","سپر پلاسما","سامانه ارتباطی","ناوگان رباتیک","انبار لجستیک",
                     "شبکه هشدار","شبکه برق هوشمند","سامانه ضد اختلال"]
    # هر واحد دفاعی به‌تدریج قدرت دفاع را بالا می‌برد؛ سقف مصنوعی ۵ عدد حذف شده است.
    import math
    dp=0
    for item in defensive_names:
        try:
            count=max(0,int(eq.get(item,0)))
        except (TypeError,ValueError):
            count=0
        if count:
            base=max(0,int(EQUIP.get(item,(0,)*4)[3]))
            dp += int(base * math.sqrt(count))
    return dp

def get_coins(data,uid): return data.get("users",{}).get(uid,{}).get("coins",0)

def addc(data,uid,amt,save=True):
    if uid not in data.get("users",{}): return
    try:
        current = int(data["users"][uid].get("coins",0))
        delta = int(amt)
    except (TypeError, ValueError, OverflowError):
        logger.warning("Invalid coin adjustment ignored for user %s", uid)
        return
    data["users"][uid]["coins"] = max(0, current + delta)
    if save: save_data(data)

def remc(data,uid,amt):
    if uid not in data.get("users",{}): return False,"کاربر یافت نشد"
    cur=data["users"][uid].get("coins",0)
    if amt<=0: return False,"مقدار باید مثبت باشد"
    if cur<amt: return False,f"موجودی کافی نیست. موجودی: {fn(cur)}"
    data["users"][uid]["coins"]=cur-amt
    save_data(data)
    return True,"موفق"

def addeq(data,uid,eq,amt,save=True):
    if amt<=0: return
    if "user_eq" not in data: data["user_eq"]={}
    if uid not in data["user_eq"]: data["user_eq"][uid]={}
    data["user_eq"][uid][eq]=data["user_eq"][uid].get(eq,0)+amt
    if save: save_data(data)

def remeq(data,uid,eq,amt):
    try:
        amt=int(str(amt).strip().replace(",","").replace("٬",""))
    except (TypeError,ValueError):
        return False,"تعداد باید عدد صحیح باشد."
    if amt<=0: return False,"مقدار باید مثبت باشد."
    if eq not in EQUIP: return False,"نام تجهیز معتبر نیست."
    inventory=data.setdefault("user_eq",{}).setdefault(str(uid),{})
    try: cur=max(0,int(inventory.get(eq,0)))
    except (TypeError,ValueError): cur=0
    if cur<amt: return False,f"تجهیزات کافی نیست. موجودی: {fn(cur)}"
    left=cur-amt
    if left: inventory[eq]=left
    else: inventory.pop(eq,None)
    save_data(data)
    return True,"موفق"

EQUIP_ALIASES = {
    "f22":"اف۲۲","f-22":"اف۲۲","f35":"اف۳۵","f-35":"اف۳۵","f16":"اف۱۶","f15":"اف۱۵",
    "b2":"B2","b1":"B1","b52":"B52","s400":"اس۴۰۰","s500":"اس۵۰۰","thaad":"تاد",
    "ai":"هوش مصنوعی فرماندهی","radar":"رادار پیشرفته","patriot":"پاتریوت",
    "af22":"اف۲۲","af35":"اف۳۵","af16":"اف۱۶"
}
def normalize_equipment_name(value):
    name=" ".join(str(value).strip().split())
    return EQUIP_ALIASES.get(name.lower(),name)

EQUIP_ALIASES.update({
    "pd":"پدافند","pt":"پاتریوت","s4":"اس۴۰۰","s5":"اس۵۰۰",
    "rd":"رادار پیشرفته","cy":"مرکز سایبری","md":"مرکز پزشکی",
    "lb":"بانک مرکزی","lg":"انبار لجستیک","ai":"هوش مصنوعی فرماندهی"
})

def totaleq(data,uid):
    eq=data.get("user_eq",{}).get(uid,{}).copy()
    return eq

def consume(data,uid,eq,amt,save=True):
    if amt<=0: return 0,False
    total=data.get("user_eq",{}).get(uid,{}).get(eq,0)
    if total<amt: return 0,False
    data["user_eq"][uid][eq]-=amt
    if data["user_eq"][uid][eq]<=0: del data["user_eq"][uid][eq]
    if save: save_data(data)
    return amt,True


def warning_count(data, uid):
    return int(data.get("users", {}).get(uid, {}).get("warnings", 0))

def set_warnings(data, uid, count):
    if uid in data.get("users", {}):
        data["users"][uid]["warnings"] = max(0, min(MAX_WARNINGS, int(count)))
        save_data(data)

async def issue_warning(bot, data, countries, uid, reason="تخلف از قوانین", notify=True):
    """یک اخطار ثبت می‌کند؛ اخطار سوم = ریست کشور + مسدودی."""
    if uid not in data.get("users", {}) or uid in ADMINS:
        return False
    user = data["users"][uid]
    count = warning_count(data, uid) + 1
    user["warnings"] = count
    user.setdefault("warning_log", []).append({
        "reason": reason, "time": datetime.now().isoformat()
    })
    if len(user["warning_log"]) > 20:
        user["warning_log"] = user["warning_log"][-20:]
    save_data(data)
    if count >= MAX_WARNINGS:
        my = next((code for code, info in countries.items() if info.get("owner") == uid), None)
        if my:
            info = countries[my]
            info["owner"] = None
            info["damage_taken"] = 0
        user["has_country"] = False
        user["coins"] = 0
        data.setdefault("user_eq", {})[uid] = {}
        data.setdefault("user_packs", {})[uid] = []
        data.setdefault("banned_users", [])
        if uid not in data["banned_users"]:
            data["banned_users"].append(uid)
        save_data(data)
        save_countries(countries)
        if notify:
            try:
                await bot.send_message(uid,
                    "🚫 اخطار سوم ثبت شد.\n"
                    "💥 کشور شما ریست شد.\n"
                    "🔒 حساب شما مسدود شد.\n\n"
                    "💰 مبالغ پرداخت‌شده برای پک‌ها و خریدها قابل استرداد نیستند.")
            except Exception:
                pass
        return True
    if notify:
        try:
            await bot.send_message(uid,
                f"⚠️ اخطار شماره {count}/{MAX_WARNINGS}\n"
                f"📌 دلیل: {reason}\n"
                f"🔴 اخطار سوم باعث ریست کشور و مسدودی می‌شود.")
        except Exception:
            pass
    return True

def contains_bad_word(text):
    """Detect listed insults as words/phrases, avoiding accidental substring matches."""
    normalized = str(text or "").casefold()
    normalized = normalized.replace("\u200c", " ").replace("\u200d", " ")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    if not normalized:
        return False
    for word in BAD_WORDS:
        candidate = str(word).casefold().replace("\u200c", " ").replace("\u200d", " ")
        candidate = re.sub(r"\s+", " ", candidate).strip()
        pattern = r"(?<!\w)" + re.escape(candidate).replace(r"\ ", r"\s+") + r"(?!\w)"
        if re.search(pattern, normalized, flags=re.UNICODE):
            return True
    return False

def get_rules_menu():
    b = ChatKeypadBuilder()
    b.row(b.button(id="rules", text="📜 قوانین"))
    b.row(b.button(id="back_to_menu", text="🏠 بازگشت"))
    return b.build(resize_keyboard=True, on_time_keyboard=True)

# ---------- alliances ----------
def load_alliance():
    try:
        if ALLIANCE_FILE.exists():
            with ALLIANCE_FILE.open('r',encoding='utf-8') as f: return json.load(f)
    except: pass
    d={"alliances":{},"user_alliance":{},"traitor_until":{}}
    save_alliance(d)
    return d
def save_alliance(d):
    try: atomic_json_write(ALLIANCE_FILE,d)
    except Exception as exc: logger.exception("save_alliance failed: %s",exc)
def get_al(ad,uid):
    name=ad["user_alliance"].get(uid)
    if name and name in ad["alliances"]: return name,ad["alliances"][name]
    return None,None
def is_leader(ad,uid):
    name=ad["user_alliance"].get(uid)
    return name in ad.get("alliances",{}) and ad["alliances"][name]["leader"]==uid

# ---------- file loaders ----------
# Cache فایل‌های JSON: جلوگیری از parse تکراری در هر پیام.
# هر بار فقط امضای فایل بررسی می‌شود؛ با تغییر فایل، cache خودکار تازه می‌شود.
_JSON_CACHE = {}
_JSON_CACHE_LOCK = threading.RLock()

def atomic_json_write(file, payload):
    file=Path(file)
    file.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=file.name+".",suffix=".tmp",dir=str(file.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(payload,stream,ensure_ascii=False,separators=(",", ":"))
            stream.flush(); os.fsync(stream.fileno())
        os.replace(tmp,file)
        stat=file.stat()
        with _JSON_CACHE_LOCK:
            _JSON_CACHE[str(file.resolve())] = ((stat.st_mtime_ns, stat.st_size), copy.deepcopy(payload))
    except Exception:
        try: os.unlink(tmp)
        except OSError: pass
        raise

def safe_json_load(file,default):
    file=Path(file)
    if file.exists():
        try:
            stat=file.stat()
            signature=(stat.st_mtime_ns,stat.st_size)
            cache_key=str(file.resolve())
            with _JSON_CACHE_LOCK:
                cached=_JSON_CACHE.get(cache_key)
                if cached and cached[0]==signature:
                    return copy.deepcopy(cached[1])
            with file.open('r',encoding='utf-8') as f:
                payload=json.load(f)
            with _JSON_CACHE_LOCK:
                _JSON_CACHE[cache_key]=(signature,copy.deepcopy(payload))
            return payload
        except Exception as exc:
            logger.exception("JSON load failed for %s: %s",file,exc)
            try:
                damaged=file.with_name(file.name+f".corrupt_{int(time.time())}.bak")
                shutil.copy2(file,damaged)
                logger.error("Corrupt JSON preserved at %s",damaged)
            except Exception:
                logger.exception("Could not preserve corrupt JSON file %s",file)
    return copy.deepcopy(default)

def load_un():
    if UN_FILE.exists():
        d=safe_json_load(UN_FILE,{})
        if d: return d
    d={"leader":None,"members":[],"requests":[],"resolutions":[],"created_at":datetime.now().isoformat()}
    save_un(d); return d
def save_un(d):
    try: atomic_json_write(UN_FILE,d)
    except Exception as exc: logger.exception("save_un failed: %s",exc)

def load_countries():
    d=safe_json_load(COUNTRIES_FILE,None)
    if d is None:
        d={}
    # Migration: add any newly introduced countries without touching existing ownership.
    for c in COUNTRIES:
        d.setdefault(c["code"],{"flag":c["flag"],"name":c["name"],"emoji":c["emoji"],"owner":None,"damage_taken":0,"power_bonus":c["bonus"]})
    # Add population/economy fields without overwriting existing country ownership or progress.
    for info in d.values():
        if isinstance(info, dict) and info.get("owner"):
            ensure_country_economy(info)
    return d
def save_countries(cd):
    try: atomic_json_write(COUNTRIES_FILE,cd)
    except Exception as exc: logger.exception("save_countries failed: %s",exc)

def load_data():
    d=safe_json_load(DATA_FILE,None)
    if d is None:
        d={"users":{},"banned_users":[],"user_eq":{},"user_packs":{},"attack_logs":[],"bot_country":None,"bot_last_action":None}
    for k,v in {"users":{},"banned_users":[],"user_eq":{},"user_packs":{},"attack_logs":[],"bot_country":None,"bot_last_action":None,"daily_rewards":{},"coin_transfers":[],"transfer_daily":{},"reward_codes":{},"reward_code_claims":{},"trades":[],"market":{},"economy_log":[],"purchase_requests":[],"destroyed_country_snapshots":{},"admin_accounts":{},"sanctions":[]}.items():
        if k not in d: d[k]=v
    for uid,u in d.get("users",{}).items():
        if not isinstance(u,dict):
            d["users"][uid]={}; u=d["users"][uid]
        u.setdefault("warnings",0); u.setdefault("warning_log",[]); u.setdefault("daily_statements",{}); u.setdefault("country_history",[]); u.setdefault("reward_claims",[]); u.setdefault("trade_stats",{"bought":0,"sold":0})
    if not isinstance(d.get("admin_accounts"),dict): d["admin_accounts"]={}
    return d
def save_data(data):
    try: atomic_json_write(DATA_FILE,data)
    except Exception as exc: logger.exception("save_data failed: %s",exc)

def load_bot_status():
    if BOT_STATUS_FILE.exists():
        d=safe_json_load(BOT_STATUS_FILE,{})
        if d: return d
    d={"online":True}; save_bot_status(d); return d
def save_bot_status(s):
    try: atomic_json_write(BOT_STATUS_FILE,s)
    except Exception as exc: logger.exception("save_bot_status failed: %s",exc)

# ---------- Ultimate economy / rewards / trade ----------
MAX_DAILY_TRANSFER = 5000
MARKET_ITEMS = {
    "طلا":{"emoji":"💵","base":500,"min":250,"max":900}, "نفت":{"emoji":"🛢️","base":700,"min":350,"max":1200},
    "غذا":{"emoji":"🌾","base":300,"min":150,"max":600}, "فناوری":{"emoji":"💻","base":1000,"min":500,"max":1800},
    "انرژی":{"emoji":"⚡","base":800,"min":400,"max":1500},
}
def ensure_extra_data(data):
    data.setdefault("transfer_daily",{}); data.setdefault("reward_codes",{}); data.setdefault("reward_code_claims",{}); data.setdefault("trades",[]); data.setdefault("market",{}); data.setdefault("economy_log",[]); data.setdefault("admin_accounts",{})
    data.setdefault("stock_market",{}); data.setdefault("stock_market_history",[]); data.setdefault("stock_market_tick",None); data.setdefault("stock_portfolios",{}); data.setdefault("stock_ai_daily_usage",{})
    if not isinstance(data["economy_log"],list): data["economy_log"]=[]
    if not isinstance(data.get("coin_transfers"),list): data["coin_transfers"]=[]
    if not isinstance(data.get("purchase_requests"),list): data["purchase_requests"]=[]
    if not isinstance(data.get("negotiations"),list): data["negotiations"]=[]
    if not isinstance(data.get("non_aggression_pacts"),list): data["non_aggression_pacts"]=[]
    if not isinstance(data.get("destroyed_country_snapshots"),dict): data["destroyed_country_snapshots"]={}
    if not isinstance(data.get("sanctions"),list): data["sanctions"]=[]
    for k,v in MARKET_ITEMS.items(): data["market"].setdefault(k,v["base"])
    return data
def daily_transfer_used(data,uid):
    ensure_extra_data(data); today=date.today().isoformat(); rec=data["transfer_daily"].get(uid,{})
    return int(rec.get("amount",0)) if rec.get("date")==today else 0
def transfer_coins_safe(data,sender,target,amount):
    ensure_extra_data(data)
    if sender==target:return False,"❌ انتقال به خودتان مجاز نیست."
    if sender not in data.get("users",{}):return False,"❌ حساب فرستنده پیدا نشد."
    if target not in data.get("users",{}):return False,"❌ شناسه مقصد پیدا نشد."
    try:amount=int(amount)
    except:return False,"❌ مقدار نامعتبر است."
    if amount<=0:return False,"❌ مقدار باید بیشتر از صفر باشد."
    used=daily_transfer_used(data,sender)
    if used+amount>MAX_DAILY_TRANSFER:return False,f"❌ سقف انتقال روزانه ۵,۰۰۰ دلار است.\n📊 مصرف امروز: {fn(used)}\n📌 باقی‌مانده: {fn(MAX_DAILY_TRANSFER-used)}"
    if get_coins(data,sender)<amount:return False,f"❌ موجودی کافی نیست. موجودی: {fn(get_coins(data,sender))}"
    data["users"][sender]["coins"]-=amount; data["users"][target]["coins"]=get_coins(data,target)+amount
    today=date.today().isoformat(); rec=data["transfer_daily"].setdefault(sender,{"date":today,"amount":0})
    if rec.get("date")!=today:rec.update({"date":today,"amount":0})
    rec["amount"]+=amount; tid=f"TR-{int(time.time()*1000)}-{random.randint(100,999)}"
    data["coin_transfers"].append({"id":tid,"from":sender,"to":target,"amount":amount,"time":datetime.now().isoformat()}); data["coin_transfers"]=data["coin_transfers"][-1000:]
    save_data(data); return True,tid
def reset_transfer_limit(data,uid=None):
    ensure_extra_data(data)
    if uid and uid in data["transfer_daily"]:data["transfer_daily"].pop(uid,None)
    elif not uid:data["transfer_daily"]={}
    save_data(data)
def create_reward_code(data,code,coins=0,equipment=None,uses=1,expires_days=0):
    ensure_extra_data(data); code=str(code).strip().upper()
    if not code or code in data["reward_codes"]:return False,"❌ کد تکراری یا نامعتبر است."
    try:coins=int(coins);uses=int(uses);expires_days=int(expires_days)
    except:return False,"❌ مقدار نامعتبر است."
    if coins<0 or uses<1:return False,"❌ مقدار یا تعداد استفاده نامعتبر است."
    exp=(datetime.now()+timedelta(days=expires_days)).isoformat() if expires_days>0 else None
    data["reward_codes"][code]={"coins":coins,"equipment":equipment or {},"uses":uses,"used":0,"expires":exp,"created":datetime.now().isoformat()}; save_data(data); return True,code
def redeem_reward_code(data,uid,code):
    ensure_extra_data(data); code=str(code).strip().upper(); rec=data["reward_codes"].get(code)
    if not isinstance(rec,dict):return False,"❌ کد جایزه پیدا نشد."
    if rec.get("expires"):
        try:
            if datetime.now()>datetime.fromisoformat(rec["expires"]):return False,"⏰ این کد منقضی شده است."
        except (TypeError, ValueError):
            return False,"❌ تاریخ انقضای این کد معتبر نیست؛ با پشتیبانی تماس بگیرید."
    try:
        used_count=int(rec.get("used",0)); max_uses=int(rec.get("uses",1))
        coins=int(rec.get("coins",0))
    except (TypeError, ValueError, OverflowError):
        return False,"❌ اطلاعات این کد معتبر نیست؛ با پشتیبانی تماس بگیرید."
    if max_uses<1 or used_count<0 or coins<0:
        return False,"❌ اطلاعات این کد معتبر نیست؛ با پشتیبانی تماس بگیرید."
    if used_count>=max_uses:return False,"❌ ظرفیت استفاده از کد تمام شده است."
    claims=data["reward_code_claims"].setdefault(code,[])
    if not isinstance(claims,list):
        return False,"❌ سابقه استفاده از این کد معتبر نیست؛ با پشتیبانی تماس بگیرید."
    if uid in claims:return False,"⚠️ شما قبلاً این کد را استفاده کرده‌اید."
    if uid not in data.get("users",{}): return False,"❌ ابتدا ربات را با /start فعال کنید."
    equipment=rec.get("equipment",{})
    if not isinstance(equipment,dict):
        return False,"❌ اطلاعات تجهیزات این کد معتبر نیست؛ با پشتیبانی تماس بگیرید."
    valid_equipment={}
    for eq,amount in equipment.items():
        if eq not in EQUIP:
            continue
        try:
            count=int(amount)
        except (TypeError, ValueError, OverflowError):
            continue
        if count>0:
            valid_equipment[eq]=count
    data["users"][uid]["coins"]=get_coins(data,uid)+coins
    user_equipment=data.setdefault("user_eq",{}).setdefault(uid,{})
    for eq,amount in valid_equipment.items():
        user_equipment[eq]=user_equipment.get(eq,0)+amount
    claims.append(uid); rec["used"]=used_count+1; data["users"][uid].setdefault("reward_claims",[]).append(code); save_data(data)
    equipment_text=', '.join(f'{k}×{v}' for k,v in valid_equipment.items()) or 'ندارد'
    return True,f"🎁 پاداش دریافت شد!\n💵 +{fn(coins)} دلار\n🧰 تجهیزات: {equipment_text}"
def market_tick(data):
    ensure_extra_data(data); now=datetime.now(); last=data.get("market_tick")
    if last:
        try:
            if (now-datetime.fromisoformat(last)).total_seconds()<300:return
        except:pass
    for k,meta in MARKET_ITEMS.items():data["market"][k]=max(meta["min"],min(meta["max"],int(data["market"].get(k,meta["base"])*random.uniform(.92,1.08))))
    data["market_tick"]=now.isoformat(); save_data(data)
def trade_item(data,uid,item,qty,side):
    ensure_extra_data(data); market_tick(data)
    if item not in MARKET_ITEMS:return False,"❌ کالای نامعتبر."
    try:qty=int(qty)
    except:return False,"❌ تعداد نامعتبر است."
    if qty<=0 or qty>1000:return False,"❌ تعداد باید بین ۱ تا ۱۰۰۰ باشد."
    price=int(data["market"][item]); total=price*qty; inv=data["users"][uid].setdefault("trade_inventory",{})
    if side=="buy":
        if get_coins(data,uid)<total:return False,f"❌ دلار کافی نیست: {fn(total)}"
        data["users"][uid]["coins"]-=total; inv[item]=inv.get(item,0)+qty; data["users"][uid]["trade_stats"]["bought"]+=qty
    else:
        if inv.get(item,0)<qty:return False,"❌ موجودی کالا کافی نیست."
        inv[item]-=qty; data["users"][uid]["coins"]+=total; data["users"][uid]["trade_stats"]["sold"]+=qty
    data["trades"].append({"uid":uid,"item":item,"qty":qty,"side":side,"price":price,"total":total,"time":datetime.now().isoformat()}); data["trades"]=data["trades"][-1000:]; save_data(data)
    return True,f"✅ {'خرید' if side=='buy' else 'فروش'} انجام شد.\n{MARKET_ITEMS[item]['emoji']} {item} × {fn(qty)}\n💰 مبلغ: {fn(total)}\n💵 موجودی: {fn(get_coins(data,uid))}"


# ---------- بورس سرمایه‌گذاری بازی ----------
STOCK_ITEMS = {
    "فناوری":{"emoji":"💻","base":1200,"min":300,"max":6000},
    "انرژی":{"emoji":"⚡","base":1000,"min":250,"max":5000},
    "صنایع":{"emoji":"🏭","base":900,"min":200,"max":4500},
    "کشاورزی":{"emoji":"🌾","base":800,"min":180,"max":4000},
    "طلا":{"emoji":"💵","base":1500,"min":400,"max":7000},
}

def ensure_stock_data(data):
    data.setdefault("stock_market", {})
    data.setdefault("stock_market_history", [])
    data.setdefault("stock_market_tick", None)
    data.setdefault("stock_portfolios", {})
    data.setdefault("stock_ai_daily_usage", {})
    for name, meta in STOCK_ITEMS.items():
        data["stock_market"].setdefault(name, meta["base"])
    return data

def stock_market_tick(data):
    """Update simulated stock prices once for each elapsed hour."""
    ensure_stock_data(data)
    now = datetime.now()
    last_raw = data.get("stock_market_tick")
    if not last_raw:
        data["stock_market_tick"] = now.isoformat()
        data["stock_market_history"].append({
            "time": now.isoformat(), "prices": dict(data["stock_market"])
        })
        data["stock_market_history"] = data["stock_market_history"][-48:]
        save_data(data)
        return
    try:
        last = datetime.fromisoformat(last_raw)
    except (TypeError, ValueError):
        last = now
        data["stock_market_tick"] = now.isoformat()
        save_data(data)
        return
    elapsed_hours = int((now - last).total_seconds() // 3600)
    if elapsed_hours <= 0:
        return
    # Avoid a huge catch-up loop after a long shutdown; simulate at most 7 days.
    steps = min(elapsed_hours, 168)
    tick_start = now - timedelta(hours=steps)
    for step in range(steps):
        for name, meta in STOCK_ITEMS.items():
            old_price = int(data["stock_market"].get(name, meta["base"]))
            # A genuinely random hourly movement, bounded to keep the game market usable.
            new_price = int(round(old_price * random.uniform(0.90, 1.10)))
            data["stock_market"][name] = max(meta["min"], min(meta["max"], new_price))
        tick_time = tick_start + timedelta(hours=step + 1)
        data["stock_market_history"].append({
            "time": tick_time.isoformat(), "prices": dict(data["stock_market"])
        })
    data["stock_market_history"] = data["stock_market_history"][-48:]
    data["stock_market_tick"] = now.isoformat()
    save_data(data)

def stock_market_text(data):
    ensure_stock_data(data)
    stock_market_tick(data)
    history = data.get("stock_market_history", [])
    previous = history[-2].get("prices", {}) if len(history) >= 2 else {}
    lines = ["📈 بورس جهانی بازی", "", "قیمت هر سهم:"]
    for name, meta in STOCK_ITEMS.items():
        price = int(data["stock_market"].get(name, meta["base"]))
        old = int(previous.get(name, price))
        diff = price - old
        if diff > 0:
            movement = f"🟢 +{fn(diff)} ({(diff / old * 100):.1f}٪)" if old else "🟢 صعودی"
        elif diff < 0:
            movement = f"🔴 {fn(diff)} ({(diff / old * 100):.1f}٪)" if old else "🔴 نزولی"
        else:
            movement = "➖ بدون تغییر"
        lines.append(f"{meta['emoji']} {name}: 💵 {fn(price)} | {movement}")
    last = data.get("stock_market_tick")
    lines += ["", f"🕒 آخرین نوسان: {last[:16].replace('T', ' ') if last else 'هنوز ثبت نشده'}",
              "⏳ قیمت‌ها هر ساعت به‌صورت تصادفی تغییر می‌کنند.",
              "⚠️ این بورس فقط با دلار داخل بازی کار می‌کند؛ سود تضمینی نیست."]
    return "\n".join(lines)

def _parse_stock_number(value):
    value = str(value).strip().replace(",", "").replace("٬", "").replace("٫", ".")
    translate = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    value = value.translate(translate)
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("عدد باید محدود و معتبر باشد.")
    return number

def stock_buy(data, uid, name, amount):
    ensure_stock_data(data)
    stock_market_tick(data)
    if name not in STOCK_ITEMS:
        return False, "❌ نام سهم معتبر نیست. یکی از سهم‌های نمایش‌داده‌شده را وارد کن."
    try:
        amount = int(_parse_stock_number(amount))
    except (TypeError, ValueError, OverflowError):
        return False, "❌ مبلغ باید عدد صحیح باشد."
    if amount <= 0:
        return False, "❌ مبلغ سرمایه‌گذاری باید بیشتر از صفر باشد."
    if amount > get_coins(data, uid):
        return False, f"❌ موجودی کافی نیست. موجودی شما: {fn(get_coins(data, uid))} دلار"
    price = int(data["stock_market"][name])
    shares = amount / price
    data["users"][uid]["coins"] -= amount
    portfolio = data["stock_portfolios"].setdefault(uid, {})
    holding = portfolio.setdefault(name, {"shares": 0.0, "cost": 0})
    holding["shares"] = round(float(holding.get("shares", 0)) + shares, 8)
    holding["cost"] = int(holding.get("cost", 0)) + amount
    save_data(data)
    return True, (f"✅ خرید سهم انجام شد!\n{STOCK_ITEMS[name]['emoji']} {name}\n"
                    f"💰 سرمایه: {fn(amount)} دلار\n📊 قیمت هر سهم: {fn(price)} دلار\n"
                    f"📦 سهم دریافت‌شده: {shares:.6f}\n💵 موجودی باقی‌مانده: {fn(get_coins(data, uid))}")

def stock_sell(data, uid, name, quantity):
    ensure_stock_data(data)
    stock_market_tick(data)
    if name not in STOCK_ITEMS:
        return False, "❌ نام سهم معتبر نیست."
    portfolio = data["stock_portfolios"].setdefault(uid, {})
    holding = portfolio.get(name)
    if not holding or float(holding.get("shares", 0)) <= 0:
        return False, "❌ از این سهم موجودی ندارید."
    available = float(holding.get("shares", 0))
    try:
        qty = available if str(quantity).strip().lower() in {"همه", "all"} else _parse_stock_number(quantity)
    except (TypeError, ValueError, OverflowError):
        return False, "❌ تعداد سهم نامعتبر است."
    if qty <= 0 or qty > available + 1e-9:
        return False, f"❌ تعداد نامعتبر است. موجودی شما: {available:.6f} سهم"
    price = int(data["stock_market"][name])
    payout = max(0, int(round(qty * price)))
    if payout <= 0:
        return False, "❌ مقدار فروش خیلی کم است و دریافتی آن صفر دلار می‌شود؛ تعداد بیشتری سهم وارد کنید."
    proportion = min(1.0, qty / available)
    remaining = max(0.0, available - qty)
    holding["shares"] = round(remaining, 8)
    holding["cost"] = max(0, int(round(int(holding.get("cost", 0)) * (1 - proportion))))
    if remaining <= 1e-8:
        portfolio.pop(name, None)
    data["users"][uid]["coins"] = get_coins(data, uid) + payout
    save_data(data)
    return True, (f"✅ فروش سهم انجام شد!\n{STOCK_ITEMS[name]['emoji']} {name}\n"
                    f"📦 مقدار فروخته‌شده: {qty:.6f} سهم\n📈 قیمت فروش: {fn(price)} دلار\n"
                    f"💰 دریافتی: {fn(payout)} دلار\n💵 موجودی فعلی: {fn(get_coins(data, uid))}")

def stock_portfolio_text(data, uid):
    ensure_stock_data(data)
    stock_market_tick(data)
    portfolio = data["stock_portfolios"].get(uid, {})
    lines = ["📦 سبد سرمایه‌گذاری شما", ""]
    total_cost = 0
    total_value = 0
    for name, holding in portfolio.items():
        if name not in STOCK_ITEMS:
            continue
        shares = float(holding.get("shares", 0))
        if shares <= 0:
            continue
        cost = int(holding.get("cost", 0))
        price = int(data["stock_market"].get(name, STOCK_ITEMS[name]["base"]))
        value = int(round(shares * price))
        profit = value - cost
        sign = "+" if profit >= 0 else ""
        lines.append(f"{STOCK_ITEMS[name]['emoji']} {name}: {shares:.6f} سهم\n   ارزش: {fn(value)} | بهای خرید: {fn(cost)}\n   {'🟢' if profit >= 0 else '🔴'} سود/زیان: {sign}{fn(profit)} دلار")
        total_cost += cost
        total_value += value
    if total_value == 0:
        lines.append("هنوز سهمی خریداری نکرده‌اید.")
    profit = total_value - total_cost
    lines += ["", f"💵 کل سرمایه‌گذاری: {fn(total_cost)} دلار",
              f"📊 ارزش فعلی سبد: {fn(total_value)} دلار",
              f"{'🟢' if profit >= 0 else '🔴'} سود/زیان کل: {'+' if profit >= 0 else ''}{fn(profit)} دلار"]
    return "\n".join(lines)

def build_stock_ai_context(data, uid):
    ensure_stock_data(data)
    stock_market_tick(data)
    lines = ["وضعیت بورس مجازی بازی:"]
    history = data.get("stock_market_history", [])[-12:]
    for name, meta in STOCK_ITEMS.items():
        prices = [int(item.get("prices", {}).get(name, meta["base"])) for item in history]
        current = int(data["stock_market"].get(name, meta["base"]))
        movement = "، ".join(str(price) for price in prices[-6:]) or str(current)
        lines.append(f"{name}: قیمت فعلی {current} دلار؛ قیمت‌های ثبت‌شده اخیر: {movement}")
    lines.append("سبد بازیکن:")
    portfolio = data["stock_portfolios"].get(uid, {})
    if not portfolio:
        lines.append("بازیکن هنوز سهمی ندارد.")
    else:
        for name, holding in portfolio.items():
            if name in STOCK_ITEMS:
                lines.append(f"{name}: {float(holding.get('shares', 0)):.6f} سهم، بهای خرید {int(holding.get('cost', 0))} دلار")
    lines.append(f"موجودی نقدی: {fn(get_coins(data, uid))} دلار")
    return "\n".join(lines)

async def ask_gapgpt_stock_advisor(data, uid, question):
    context = build_stock_ai_context(data, uid)
    messages = [
        {"role": "system", "content": (
            "تو مشاور بورسِ مجازی بازی هستی. فقط درباره همین بورس و دلار‌های داخل بازی صحبت کن. "
            "قیمت سهم‌ها در این بازی هر ساعت با الگوریتم تصادفی بین حدود ۱۰٪ کاهش یا افزایش پیدا می‌کند؛ "
            "بنابراین از تاریخچه گذشته نمی‌توان آینده را قطعی دانست و تو به عدد تصادفی بعدی دسترسی نداری. "
            "با توجه به قیمت فعلی و داده‌های تاریخی، روند گذشته را توضیح بده و بگو چه سناریوهایی ممکن است؛ "
            "احتمال یا درصد ساختگی نساز، افزایش یا سود را تضمین نکن و ریسک افت را هم روشن بگو. "
            "اگر کاربر درباره سهم مشخصی پرسید، همان سهم را تحلیل کن. پاسخ فارسی و کاربردی باشد."
        )},
        {"role": "user", "content": f"{context}\n\nسؤال بازیکن: {question}"}
    ]
    return await asyncio.to_thread(_gapgpt_request_sync, messages)

# ---------- population, taxes and public satisfaction ----------
BASE_DAILY_TAX = 300
TAX_RATES = (5, 10, 15, 20, 25)

def ensure_country_economy(country):
    """Idempotent migration for country population and public satisfaction."""
    if not isinstance(country, dict): return
    country.setdefault("population", 1_000_000)
    country.setdefault("satisfaction", 100)
    country.setdefault("inflation", 0)
    country.setdefault("tax_rate", 10)
    country.setdefault("last_tax_date", None)
    country.setdefault("economy_created", datetime.now().isoformat())
    country.setdefault("last_welfare_date", str(country.get("economy_created", datetime.now().isoformat()))[:10])
    country.setdefault("last_economy_update", date.today().isoformat())
    try: country["population"] = max(100_000, min(500_000_000, int(country["population"])))
    except (TypeError, ValueError): country["population"] = 1_000_000
    try: country["satisfaction"] = max(0, min(100, int(country["satisfaction"])))
    except (TypeError, ValueError): country["satisfaction"] = 75
    try: country["inflation"] = max(0, min(100, int(country.get("inflation", 0))))
    except (TypeError, ValueError, OverflowError): country["inflation"] = 0
    try: country["tax_rate"] = int(country["tax_rate"])
    except (TypeError, ValueError): country["tax_rate"] = 10
    if country["tax_rate"] not in TAX_RATES: country["tax_rate"] = 10

def country_for_user(countries, uid):
    for code, info in countries.items():
        if info.get("owner") == str(uid):
            ensure_country_economy(info)
            return code, info
    return None, None

def estimated_daily_tax(country):
    ensure_country_economy(country)
    population_factor = country["population"] / 1_000_000
    satisfaction_factor = 0.5 + (country["satisfaction"] / 200.0)
    return max(25, int(BASE_DAILY_TAX * population_factor * (country["tax_rate"] / 10.0) * satisfaction_factor))

def change_satisfaction(country, amount):
    ensure_country_economy(country)
    before = country["satisfaction"]
    country["satisfaction"] = max(0, min(100, before + int(amount)))
    return country["satisfaction"] - before


# ---------- sanctions / embargo system ----------
SANCTION_TYPES = {
    "tax": {
        "name": "تحریم مالیاتی", "emoji": "💸",
        "description": "دریافت مالیات روزانه تا پایان تحریم غیرفعال می‌شود."
    },
    "income": {
        "name": "تحریم درآمد دلاری", "emoji": "📉",
        "description": "درآمد مالیاتی روزانه کشور هدف ۵۰٪ کاهش پیدا می‌کند."
    },
    "popularity": {
        "name": "تحریم محبوبیت", "emoji": "📢",
        "description": "در هر روز فعال بودن تحریم، ۴ واحد از رضایت مردم کم می‌شود."
    },
    "inflation": {
        "name": "تحریم تورمی", "emoji": "📈",
        "description": "در هر روز فعال بودن تحریم، تورم ۵ واحد بالا می‌رود و قیمت خرید تجهیزات به همان نسبت افزایش می‌یابد (تا سقف ۱۰۰٪)."
    },
    "military": {
        "name": "تحریم نظامی", "emoji": "🛡️",
        "description": "اگر کشور هدف به هر کشوری حمله کند، به صادرکننده تحریم هشدار ارسال می‌شود. حمله مسدود نمی‌شود."
    },
    "equipment": {
        "name": "تحریم تجهیزات", "emoji": "🧰",
        "description": "خرید تجهیزات پیشرفته و گران‌قیمت فهرست تحریم‌شده و پک‌های حاوی آن‌ها ممنوع می‌شود."
    },
}
SANCTION_DURATION_PRICES = {8: 25000, 12: 40000, 24: 65000, 48: 115000}


def active_sanctions(data, target_uid=None, sanction_type=None, now=None):
    """Return currently active sanctions; expired or malformed dates never enforce."""
    ensure_extra_data(data)
    now = now or datetime.now()
    result = []
    for record in data.get("sanctions", []):
        if not isinstance(record, dict) or record.get("status", "active") != "active":
            continue
        if target_uid is not None and str(record.get("target_uid")) != str(target_uid):
            continue
        if sanction_type is not None and record.get("type") != sanction_type:
            continue
        try:
            expiry = datetime.fromisoformat(str(record.get("until", "")))
        except (TypeError, ValueError):
            continue
        if now < expiry:
            result.append(record)
    return result


def cleanup_expired_sanctions(data):
    """Mark elapsed sanctions as expired without deleting their history."""
    ensure_extra_data(data)
    now = datetime.now()
    changed = False
    for record in data.get("sanctions", []):
        if not isinstance(record, dict) or record.get("status", "active") != "active":
            continue
        try:
            expired = now >= datetime.fromisoformat(str(record.get("until", "")))
        except (TypeError, ValueError):
            expired = True
        if expired:
            record["status"] = "expired"
            record["expired_at"] = now.isoformat()
            changed = True
    if changed:
        save_data(data)
    return changed


def leaderboard_records(data, countries):
    """Use exactly the existing top-owner ranking metric: equipment power."""
    records = []
    for code, info in countries.items():
        owner = info.get("owner")
        if not owner:
            continue
        owner = str(owner)
        records.append({"code": code, "owner": owner, "power": power(data, owner)})
    records.sort(key=lambda item: item["power"], reverse=True)
    return records


def sanction_rank(data, countries, uid):
    for index, record in enumerate(leaderboard_records(data, countries), start=1):
        if record["owner"] == str(uid):
            return index
    return None


def country_for_owner(countries, owner_uid):
    for code, info in countries.items():
        if str(info.get("owner")) == str(owner_uid):
            return code, info
    return None, None


def find_player_country(countries, value):
    """Accept a player's exact user ID or a country code."""
    value = str(value or "").strip()
    if not value:
        return None, None, None
    for code, info in countries.items():
        if str(info.get("owner")) == value and info.get("owner") not in (None, "BOT_AI"):
            return str(info.get("owner")), code, info
    code = value.upper()
    info = countries.get(code)
    if info and info.get("owner") not in (None, "BOT_AI"):
        return str(info["owner"]), code, info
    return None, None, None


def create_sanction(data, countries, issuer_uid, issuer_country, target_uid, target_code,
                    sanction_type, duration_hours, charge=True):
    """Create a sanction after validating rank, ownership, price and duplicate type."""
    ensure_extra_data(data)
    if sanction_type not in SANCTION_TYPES:
        return False, "نوع تحریم معتبر نیست."
    try:
        duration_hours = int(duration_hours)
    except (TypeError, ValueError, OverflowError):
        return False, "مدت تحریم معتبر نیست."
    if duration_hours not in SANCTION_DURATION_PRICES:
        return False, "مدت تحریم معتبر نیست."
    issuer_uid = str(issuer_uid)
    target_uid = str(target_uid)
    target_code = str(target_code)
    target_info = countries.get(target_code)
    if not target_info or str(target_info.get("owner")) != target_uid or target_uid == "BOT_AI":
        return False, "کشور هدف دیگر در اختیار آن بازیکن نیست."
    if issuer_uid == target_uid:
        return False, "نمی‌توانید کشور خودتان را تحریم کنید."
    if issuer_country and str(countries.get(issuer_country, {}).get("owner")) != issuer_uid:
        issuer_country = None
    existing = active_sanctions(data, target_uid, sanction_type)
    if existing:
        expiry = str(existing[0].get("until", ""))[:16].replace("T", " ")
        return False, f"این نوع تحریم از قبل فعال است و در {expiry} پایان می‌یابد."

    price = SANCTION_DURATION_PRICES[duration_hours] if charge else 0
    if charge:
        if issuer_uid not in data.get("users", {}):
            return False, "حساب صادرکننده پیدا نشد."
        if get_coins(data, issuer_uid) < price:
            return False, f"موجودی کافی نیست؛ هزینه این تحریم {fn(price)} دلار است."
        data["users"][issuer_uid]["coins"] = get_coins(data, issuer_uid) - price

    now = datetime.now()
    sanction_id = f"SN-{int(time.time() * 1000)}-{random.randint(100, 999)}"
    while any(str(x.get("id")) == sanction_id for x in data["sanctions"] if isinstance(x, dict)):
        sanction_id = f"SN-{random.randint(10000000, 99999999)}"
    record = {
        "id": sanction_id,
        "type": sanction_type,
        "issuer_uid": issuer_uid,
        "issuer_country": issuer_country,
        "target_uid": target_uid,
        "target_country": target_code,
        "created_at": now.isoformat(),
        "until": (now + timedelta(hours=duration_hours)).isoformat(),
        "duration_hours": duration_hours,
        "price": price,
        "source": "player" if charge else "admin",
        "status": "active",
        "last_daily_effect": None,
    }
    data["sanctions"].append(record)
    save_data(data)
    return True, record


def equipment_is_embargoed(data, uid, equipment_name):
    if equipment_name not in SANCTIONED_EQUIPMENT:
        return False
    return bool(active_sanctions(data, str(uid), "equipment"))


def apply_daily_sanction_effects(data, uid, country):
    """Apply popularity/inflation effects at most once per calendar day per sanction."""
    today = date.today().isoformat()
    changed = False
    for record in active_sanctions(data, str(uid)):
        if record.get("type") not in {"popularity", "inflation"}:
            continue
        if record.get("last_daily_effect") == today:
            continue
        if record.get("type") == "popularity":
            change_satisfaction(country, -4)
        elif record.get("type") == "inflation":
            ensure_country_economy(country)
            country["inflation"] = min(100, max(0, int(country.get("inflation", 0))) + 5)
        record["last_daily_effect"] = today
        changed = True
    if changed:
        save_data(data)
    return changed


def process_daily_sanction_effects(data, countries):
    """Apply daily sanctions to every owned target once on the first bot activity of a day."""
    changed = False
    seen_targets = set()
    for record in active_sanctions(data):
        if record.get("type") not in {"popularity", "inflation"}:
            continue
        target_uid = str(record.get("target_uid", ""))
        if not target_uid or target_uid in seen_targets:
            continue
        seen_targets.add(target_uid)
        target_code = record.get("target_country")
        country = countries.get(target_code) if target_code else None
        if not isinstance(country, dict) or str(country.get("owner")) != target_uid:
            target_code, country = country_for_owner(countries, target_uid)
        if country and apply_daily_sanction_effects(data, target_uid, country):
            changed = True
    if changed:
        save_countries(countries)
    return changed


def equipment_purchase_price(data, countries, uid, equipment_name):
    """Apply the player's country inflation index to the equipment purchase price."""
    base_price = int(EQUIP[equipment_name][0])
    _, country = country_for_owner(countries, str(uid))
    if not country:
        return base_price
    ensure_country_economy(country)
    inflation = max(0, min(100, int(country.get("inflation", 0))))
    return int(math.ceil(base_price * (100 + inflation) / 100.0))


def format_sanction_active_text(data, uid):
    records = active_sanctions(data, str(uid))
    if not records:
        return "✅ تحریم فعالی روی کشور شما ثبت نشده است."
    lines = ["🚫 تحریم‌های فعال روی کشور شما:"]
    for record in records[:10]:
        meta = SANCTION_TYPES.get(record.get("type"), {"name": "تحریم نامشخص", "emoji": "🚫"})
        expiry = str(record.get("until", ""))[:16].replace("T", " ")
        lines.append(f"• {meta['emoji']} {meta['name']} | پایان: {expiry}")
    return "\n".join(lines)


def get_sanction_type_keyboard(prefix="san_type_"):
    b = ChatKeypadBuilder()
    for key, meta in SANCTION_TYPES.items():
        b.row(b.button(id=f"{prefix}{key}", text=f"{meta['emoji']} {meta['name']}"))
    b.row(b.button(id="cancel", text="❌ لغو"))
    return b.build(resize_keyboard=True, on_time_keyboard=True)


def get_sanction_duration_keyboard(prefix="san_duration_", show_price=True):
    b = ChatKeypadBuilder()
    for hours, price in SANCTION_DURATION_PRICES.items():
        label = f"⏳ {hours} ساعت | 💵 {fn(price)} دلار" if show_price else f"⏳ {hours} ساعت | مدیریتی"
        b.row(b.button(id=f"{prefix}{hours}", text=label))
    b.row(b.button(id="cancel", text="❌ لغو"))
    return b.build(resize_keyboard=True, on_time_keyboard=True)


def get_admin_sanctions_keyboard(data, countries):
    b = ChatKeypadBuilder()
    cleanup_expired_sanctions(data)
    active = active_sanctions(data)
    for record in active[-12:]:
        code = record.get("target_country", "")
        country_name = countries.get(code, {}).get("name", code or "کشور")
        meta = SANCTION_TYPES.get(record.get("type"), {"name": "تحریم"})
        label = f"🧹 {country_name[:10]} | {meta['name'][:10]}"
        b.row(b.button(id=f"ad_san_remove_{record.get('id')}", text=label))
    b.row(b.button(id="ad_san_add", text="➕ ثبت تحریم مدیریتی"))
    b.row(b.button(id="ad_back_to_admin", text="👑 پنل ادمین"))
    return b.build(resize_keyboard=True, on_time_keyboard=True)


def notify_military_sanction_violations(bot, data, attacker_uid, attacker_country_code, target_code, countries):
    """Schedule-free async notification helper; caller awaits it after an actual battle."""
    return _notify_military_sanction_violations(bot, data, attacker_uid, attacker_country_code, target_code, countries)


async def _notify_military_sanction_violations(bot, data, attacker_uid, attacker_country_code, target_code, countries):
    notified = set()
    attacker_info = countries.get(attacker_country_code, {})
    attacked_info = countries.get(target_code, {})
    for record in active_sanctions(data, str(attacker_uid), "military"):
        issuer = str(record.get("issuer_uid", ""))
        if not issuer or issuer == str(attacker_uid) or issuer in notified:
            continue
        notified.add(issuer)
        text = (
            "🚨 نقض تحریم نظامی!\n\n"
            f"کشور {attacker_info.get('flag', '🌍')} {attacker_info.get('name', 'نامشخص')} "
            f"به کشور {attacked_info.get('flag', '🌍')} {attacked_info.get('name', target_code)} حمله کرد.\n"
            "کشور هدفِ تحریم، محدودیت نظامی را نقض کرده است."
        )
        try:
            await bot.send_message(issuer, text)
        except Exception as exc:
            logger.warning("Military sanction alert failed for %s: %s", issuer, exc)


def apply_war_impact(country, damage):
    """Apply civilian casualties and public anger after a country is attacked."""
    ensure_country_economy(country)
    damage = max(0, int(damage or 0))
    if damage <= 0:
        return 0, 0
    # Damage is measured against the 200,000-point destruction threshold.
    loss_rate = min(0.08, (damage / 200_000.0) * 0.02)
    casualties = min(max(0, country["population"] - 100_000), int(country["population"] * loss_rate))
    country["population"] = max(100_000, country["population"] - casualties)
    approval_loss = max(1, min(8, (damage + 24_999) // 25_000))
    satisfaction_change = change_satisfaction(country, -approval_loss)
    country["last_war_impact"] = datetime.now().isoformat()
    return casualties, abs(satisfaction_change)

def advance_country_economy(country, today=None):
    """Advance population and public satisfaction once for each elapsed game day."""
    ensure_country_economy(country)
    today = today or date.today()
    try:
        last_day = date.fromisoformat(str(country.get("last_economy_update", today.isoformat()))[:10])
    except (TypeError, ValueError):
        last_day = today
    elapsed = max(0, min(30, (today - last_day).days))
    if elapsed <= 0:
        return False

    rate = int(country.get("tax_rate", 10))
    damage = max(0, min(200_000, int(country.get("damage_taken", 0) or 0)))
    welfare_age = 99
    try:
        welfare_day = date.fromisoformat(str(country.get("last_welfare_date", ""))[:10])
        welfare_age = max(0, (today - welfare_day).days)
    except (TypeError, ValueError):
        pass

    for day_offset in range(1, elapsed + 1):
        day = last_day + timedelta(days=day_offset)
        days_since_welfare = 99
        try:
            welfare_day = date.fromisoformat(str(country.get("last_welfare_date", ""))[:10])
            days_since_welfare = max(0, (day - welfare_day).days)
        except (TypeError, ValueError):
            pass

        # Tax burden, public services and war damage all affect public approval.
        mood = {5: 1, 10: 0, 15: -1, 20: -2, 25: -3}.get(rate, 0)
        if days_since_welfare <= 2:
            mood += 1
        else:
            mood -= 1
        if damage >= 140_000:
            mood -= 2
        elif damage >= 60_000:
            mood -= 1
        change_satisfaction(country, mood)

        # Population growth depends on public approval and is slowed by war damage.
        approval = country["satisfaction"]
        growth = (approval - 50) * 0.000025
        growth -= (damage / 200_000) * 0.0005
        growth = max(-0.002, min(0.0015, growth))
        country["population"] = max(
            100_000,
            min(500_000_000, int(country["population"] * (1.0 + growth)))
        )

    country["last_economy_update"] = today.isoformat()
    return True

def daily_tax_claim(data, countries, uid):
    code, country = country_for_user(countries, uid)
    if not country: return False, "❌ ابتدا باید یک کشور داشته باشید."
    advance_country_economy(country)
    effects_changed = apply_daily_sanction_effects(data, uid, country)
    if effects_changed:
        save_countries(countries)
    active_for_user = active_sanctions(data, str(uid))
    if any(s.get("type") == "tax" for s in active_for_user):
        expiry = next(s.get("until", "") for s in active_for_user if s.get("type") == "tax")
        save_countries(countries)
        return False, f"🚫 تحریم مالیاتی فعال است؛ فعلاً نمی‌توانید مالیات روزانه دریافت کنید.\n⏳ پایان تحریم: {str(expiry)[:16].replace('T', ' ')}"
    today = date.today().isoformat()
    if country.get("last_tax_date") == today:
        return False, "⏳ مالیات امروز را قبلاً دریافت کرده‌اید. فردا دوباره سر بزنید."

    # Daily public mood: high taxes, inactivity and weak infrastructure reduce satisfaction.
    rate = int(country.get("tax_rate", 10))
    mood_delta = 2 if rate <= 5 else (1 if rate <= 10 else (-2 if rate <= 15 else -4))
    # Public satisfaction follows the tax burden and whether the government
    # has funded a public-service plan recently. This is an economic mechanic.
    last_welfare = country.get("last_welfare_date")
    try:
        welfare_age = (date.today() - date.fromisoformat(last_welfare)).days if last_welfare else 99
    except (TypeError, ValueError): welfare_age = 99
    if welfare_age >= 3: mood_delta -= 1
    elif welfare_age == 0: mood_delta += 1

    change_satisfaction(country, mood_delta)
    # Population follows public satisfaction gradually; it never collapses in one day.
    if country["satisfaction"] >= 75:
        country["population"] = min(500_000_000, int(country["population"] * 1.002))
    elif country["satisfaction"] < 40:
        country["population"] = max(100_000, int(country["population"] * 0.997))

    amount = estimated_daily_tax(country)
    if any(s.get("type") == "income" for s in active_for_user):
        amount = max(1, amount // 2)
    country["last_tax_date"] = today
    data["users"][str(uid)]["coins"] = get_coins(data, str(uid)) + amount
    save_countries(countries); save_data(data)
    mood = "📈 بهتر شد" if mood_delta > 0 else ("📉 کاهش یافت" if mood_delta < 0 else "➖ ثابت ماند")
    return True, (f"🏛 درآمد مالیاتی امروز دریافت شد!\n💵 +{fn(amount)} دلار\n\n"
                   f"👥 جمعیت: {fn(country['population'])}\n😊 رضایت مردم: {country['satisfaction']}٪ ({mood})\n"
                   f"📊 نرخ مالیات: {rate}٪\n💵 موجودی: {fn(get_coins(data, str(uid)))}")

def get_people_menu(country):
    ensure_country_economy(country)
    b=ChatKeypadBuilder()
    b.row(b.button(id="people_collect_tax",text="💵 دریافت مالیات روزانه"))
    b.row(*(b.button(id=f"people_tax_{rate}",text=f"مالیات {rate}٪" + (" ✓" if country["tax_rate"]==rate else "")) for rate in TAX_RATES))
    b.row(b.button(id="people_welfare_250",text="🏥 رفاه عمومی | ۲۵۰ دلار"))
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def people_summary(country, data=None, uid=None):
    ensure_country_economy(country)
    estimated = estimated_daily_tax(country)
    sanction_lines = ""
    if data is not None and uid is not None:
        active = active_sanctions(data, str(uid))
        if any(s.get("type") == "income" for s in active):
            estimated = max(1, estimated // 2)
        if active:
            sanction_lines = "\n🚫 تحریم‌های فعال: " + "، ".join(
                SANCTION_TYPES.get(s.get("type"), {}).get("name", "تحریم") for s in active
            )
    return (f"🏛 مردم و اقتصاد کشور\n\n👥 جمعیت: {fn(country['population'])}\n"
            f"😊 رضایت مردم: {country['satisfaction']}٪\n📈 تورم: {country.get('inflation', 0)}٪\n💸 مالیات: {country['tax_rate']}٪\n"
            f"💵 درآمد تخمینی روزانه: {fn(estimated)} دلار\n"
            f"📅 دریافت امروز: {'✅ انجام شده' if country.get('last_tax_date')==date.today().isoformat() else '⏳ آماده دریافت'}"
            f"{sanction_lines}\n\n"
            "مالیات بالا درآمد را بیشتر می‌کند، اما در بلندمدت رضایت مردم را پایین می‌آورد.\n"
            "قدرت و زیرساخت بهتر، فعالیت کشور و رسیدگی به رفاه مردم رضایت را تقویت می‌کند.")
def country_details(data,countries,code):
    i=countries.get(code)
    if not i:return "❌ کشور پیدا نشد."
    owner=i.get("owner"); owner_name="🤖 ربات" if owner=="BOT_AI" else (data.get("users",{}).get(owner,{}).get("username",owner or "آزاد") if owner else "آزاد")
    economy = ""
    if owner and owner != "BOT_AI":
        ensure_country_economy(i)
        economy=f"\n👥 جمعیت: {fn(i['population'])}\n😊 رضایت مردم: {i['satisfaction']}٪\n📈 تورم: {i.get('inflation', 0)}٪\n💸 مالیات: {i['tax_rate']}٪"
    return f"🌍 {i['flag']} {i['name']}\n\n🆔 کد: {code}\n👤 رئیس: {owner_name}\n🔑 شناسه: `{owner or '-'}`\n📈 امتیاز پایداری: {fn(defense_power(data, owner)) if owner else 0}\n💥 خسارت: {fn(i.get('damage_taken',0))}\n⚡ پاداش قدرت: {fn(i.get('power_bonus',0))}{economy}"

def get_admin_country_detail_kb(code):
    b=ChatKeypadBuilder(); b.row(b.button(id=f"ad_country_owner_{code}",text="🔄 تغییر رئیس"),b.button(id=f"ad_country_reset_{code}",text="♻️ ریست")); b.row(b.button(id="ad_countries",text="🌍 بازگشت به کشورها"),b.button(id="ad_back_to_admin",text="👑 ادمین")); return b.build(resize_keyboard=True,on_time_keyboard=True)

def build_ai_player_summary(data, countries, uid):
    user = data.get("users", {}).get(str(uid), {})
    code, nation = country_for_user(countries, str(uid))
    alliance_name = data.get("_unused", None)
    if nation:
        ensure_country_economy(nation)
        country_summary = (
            f"کشور: {nation.get('flag','')} {nation.get('name', code)}\n"
            f"جمعیت: {fn(nation.get('population', 0))} نفر\n"
            f"رضایت مردم: {nation.get('satisfaction', 0)} از ۱۰۰\n"
            f"نرخ مالیات: {nation.get('tax_rate', 10)} درصد\n"
            f"درآمد مالیاتی تخمینی روزانه: {fn(estimated_daily_tax(nation))} دلار\n"
            f"وضعیت دریافت مالیات امروز: {'دریافت شده' if nation.get('last_tax_date') == date.today().isoformat() else 'دریافت نشده'}\n"
            f"طرح رفاه امروز: {'اجرا شده' if nation.get('last_welfare_date') == date.today().isoformat() else 'اجرا نشده'}"
        )
    else:
        country_summary = "بازیکن هنوز کشوری انتخاب نکرده است."
    return (
        f"شناسه بازیکن: {uid}\n"
        f"نام داخل بازی: {user.get('username', 'نامشخص')}\n"
        f"تاریخ عضویت: {str(user.get('join_date', 'نامشخص'))[:10]}\n"
        f"موجودی: {fn(get_coins(data, str(uid)))} دلار\n"
        f"تعداد اخطارها: {warning_count(data, str(uid))}/{MAX_WARNINGS}\n"
        f"وضعیت کشور:\n{country_summary}"
    )


def _gapgpt_urlopen_with_key_fallback(payload, model, primary_key, fallback_key, timeout, ssl_context, user_agent):
    """فقط در صورت Timeout، یک بار با کلید جایگزین تلاش می‌کند؛ خطاهای دیگر دست‌نخورده می‌مانند."""
    import urllib.request, urllib.error, socket
    keys = [primary_key]
    if fallback_key and fallback_key != primary_key:
        keys.append(fallback_key)
    last_timeout = None
    url = AI_API_BASE.rstrip("/") + "/chat/completions"
    for index, key in enumerate(keys):
        request = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": user_agent,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout, context=ssl_context) as response:
                return json.loads(response.read().decode("utf-8"))
        except (TimeoutError, socket.timeout) as exc:
            last_timeout = exc
            if index + 1 >= len(keys):
                raise
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (TimeoutError, socket.timeout)):
                last_timeout = exc
                if index + 1 < len(keys):
                    continue
            raise
    if last_timeout:
        raise last_timeout
    raise RuntimeError("درخواست هوش مصنوعی انجام نشد.")


def _gapgpt_request_sync(messages):
    import urllib.request, urllib.error, ssl
    # Use a maintained CA bundle when available. This keeps certificate
    # verification enabled while fixing missing CA roots on some Windows/Python installs.
    try:
        import certifi
        ssl_context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ssl_context = ssl.create_default_context()

    url = AI_API_BASE.rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.65,
        "max_tokens": 650
    }).encode("utf-8")
    try:
        result = _gapgpt_urlopen_with_key_fallback(
            payload, AI_MODEL, AI_API_KEY, BOT_AI_API_KEY, 18, ssl_context,
            "WorldWarBot/AIAdvisor"
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:700]
        raise RuntimeError(f"GapGPT HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, ssl.SSLCertVerificationError):
            raise RuntimeError(
                "گواهی SSL تأیید نشد. در ترمینال همین محیط اجرا کنید: "
                "python -m pip install --upgrade certifi"
            ) from exc
        if isinstance(reason, (TimeoutError, __import__("socket").timeout)):
            raise RuntimeError("مهلت پاسخ هر دو API مشاور تمام شد؛ دوباره تلاش کنید.") from exc
        raise RuntimeError(f"خطای اتصال به GapGPT: {reason}") from exc
    except (TimeoutError, __import__("socket").timeout) as exc:
        raise RuntimeError("مهلت پاسخ هر دو API مشاور تمام شد؛ دوباره تلاش کنید.") from exc
    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("پاسخ GapGPT فاقد choices است.")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
    content = str(content).strip()
    if not content:
        raise RuntimeError("پاسخ هوش مصنوعی خالی بود.")
    return content[:3500]


async def ask_gapgpt_advisor(data, countries, uid, question):
    summary = build_ai_player_summary(data, countries, uid)
    messages = [
        {
            "role": "system",
            "content": (
                "تو مشاور فارسی‌زبان بازی متنی جنگ جهانی هستی. فقط درباره مدیریت اقتصادی و غیرخشونت‌آمیزِ "
                "داخل بازی راهنمایی بده: جمعیت، رضایت مردم، مالیات، درآمد، رفاه، مدیریت منابع و برنامه‌ریزی "
                "عمومی کشور. از اطلاعات خلاصه‌شده استفاده کن، عدد یا قابلیت ساختگی نساز، اگر داده‌ای موجود نیست "
                "صریح بگو. درباره سلاح، ساخت یا به‌کارگیری تجهیزات، تاکتیک حمله، هدف‌گیری یا اجرای خشونت "
                "راهنمایی نده. پاسخ را فارسی، روشن، کاربردی و متناسب با وضعیت همین بازیکن بنویس."
            )
        },
        {"role": "user", "content": f"اطلاعات بازیکن در بازی:\n{summary}\n\nسؤال بازیکن:\n{question}"}
    ]
    return await asyncio.to_thread(_gapgpt_request_sync, messages)


def get_trade_menu():
    b=ChatKeypadBuilder(); b.row(b.button(id="trade_market",text="📈 بازار"),b.button(id="trade_buy",text="🛒 خرید")); b.row(b.button(id="trade_sell",text="💰 فروش"),b.button(id="trade_inventory",text="📦 انبار")); b.row(b.button(id="back_to_menu",text="🏠 بازگشت")); return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_stock_menu():
    b=ChatKeypadBuilder()
    b.row(b.button(id="stock_market",text="📈 قیمت سهام"),b.button(id="stock_portfolio",text="📦 سبد من"))
    b.row(b.button(id="stock_buy",text="🟢 سرمایه‌گذاری"),b.button(id="stock_sell",text="🔴 فروش سهم"))
    b.row(b.button(id="stock_ai",text="🤖 مشاور بورس"))
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

# ---------- bot AI ----------
def _bot_ai_request_sync(messages):
    """درخواست مستقل برای مدیر هوشمند ایتالیا؛ کلید مشاور/بورس را مصرف نمی‌کند."""
    if not BOT_AI_API_KEY or BOT_AI_API_KEY == "PASTE_NEW_ROTATED_API_KEY_HERE":
        raise RuntimeError("کلید جدید هوش مصنوعی کشور را در محل BOT_AI_API_KEY وارد کنید.")
    import urllib.request, urllib.error, ssl
    try:
        import certifi
        ssl_context = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ssl_context = ssl.create_default_context()
    payload = json.dumps({
        "model": BOT_AI_API_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 450
    }).encode("utf-8")
    try:
        result = _gapgpt_urlopen_with_key_fallback(
            payload, BOT_AI_API_MODEL, BOT_AI_API_KEY, AI_API_KEY, 55, ssl_context,
            "WorldWarBot/AutonomousItaly"
        )
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"خطای API هوش مصنوعی کشور: HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, (TimeoutError, __import__("socket").timeout)):
            raise RuntimeError("مهلت پاسخ هر دو API هوش مصنوعی کشور تمام شد.") from exc
        raise RuntimeError(f"خطای اتصال هوش مصنوعی کشور: {reason}") from exc
    except (TimeoutError, __import__("socket").timeout) as exc:
        raise RuntimeError("مهلت پاسخ هر دو API هوش مصنوعی کشور تمام شد.") from exc
    choices = result.get("choices") or []
    if not choices:
        raise RuntimeError("پاسخ هوش مصنوعی کشور خالی است.")
    content = choices[0].get("message", {}).get("content", "")
    if isinstance(content, list):
        content = "\n".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    content = str(content).strip()
    # سازگاری با ارائه‌دهنده‌هایی که response_format را نادیده می‌گیرند.
    if content.startswith("```"):
        content = content.strip("`").strip()
        if content.lower().startswith("json"):
            content = content[4:].strip()
    first, last = content.find("{"), content.rfind("}")
    if first < 0 or last <= first:
        raise RuntimeError("پاسخ هوش مصنوعی کشور JSON معتبر ندارد.")
    try:
        parsed = json.loads(content[first:last + 1])
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ساختار JSON پاسخ هوش مصنوعی کشور نامعتبر است.") from exc
    if not isinstance(parsed, dict):
        raise RuntimeError("ساختار تصمیم هوش مصنوعی کشور باید یک شیء JSON باشد.")
    return parsed


async def _bot_ai_locked(bot,data,countries):
    """مدیریت خودکار و مستقل ایتالیا؛ تصمیم‌ها فقط اقتصادی و دیپلماتیکِ بی‌خطرند."""
    now = datetime.now()
    today = date.today().isoformat()

    # ایتالیا به‌صورت ثابت به BOT_AI اختصاص داده می‌شود؛ کشورِ بازیکن تصاحب نمی‌شود.
    if "IT" not in countries:
        logger.error("کشور ایتالیا با کد IT در داده‌های کشورها پیدا نشد؛ مدیر هوشمند اجرا نشد.")
        return
    italy = countries["IT"]
    existing_ai = next((code for code, info in countries.items() if info.get("owner") == "BOT_AI"), None)
    # انتقال یک‌باره مالکیت BOT_AI به ایتالیا؛ کشور قبلی آزاد می‌شود.
    # اگر ایتالیا متعلق به بازیکن باشد، هرگز مالکیت او را نمی‌گیریم.
    if italy.get("owner") not in (None, "BOT_AI"):
        logger.warning("ایتالیا در حال حاضر مالک انسانی دارد؛ ربات مالکیت کشور را تغییر نمی‌دهد.")
        return
    if existing_ai and existing_ai != "IT":
        previous_country = countries.get(existing_ai)
        if previous_country and previous_country.get("owner") == "BOT_AI":
            previous_country["owner"] = None
            for key in ("population", "satisfaction", "inflation", "tax_rate", "last_tax_date", "last_welfare_date", "economy_created", "last_economy_update"):
                previous_country.pop(key, None)
            logger.info("کشور قبلی مدیر هوشمند (%s) آزاد شد.", existing_ai)
    italy["owner"] = "BOT_AI"
    data["bot_country"] = "IT"

    # موجودی قدیمی دست‌نخورده می‌ماند؛ فقط مقادیر پیش‌فرضِ مفقود اضافه می‌شوند.
    data.setdefault("user_eq", {}).setdefault("BOT_AI", {})
    ensure_country_economy(italy)
    save_data(data)
    save_countries(countries)

    # محدودیت زمانی و سهمیه روزانه فقط برای API مدیر هوشمند است.
    last = data.get("bot_ai_last_attempt") or data.get("bot_ai_last_action")
    if last:
        try:
            if (now - datetime.fromisoformat(last)).total_seconds() < 3600:
                return
        except (TypeError, ValueError):
            pass
    usage = data.setdefault("bot_ai_api_usage", {"date": today, "count": 0})
    if usage.get("date") != today:
        usage["date"] = today
        usage["count"] = 0
    if int(usage.get("count", 0) or 0) >= BOT_AI_MAX_CALLS_PER_DAY:
        logger.warning("سهمیه روزانه API مدیر هوشمند ایتالیا تکمیل شده است.")
        return

    context = (
        f"کشور: {italy.get('flag','🇮🇹')} {italy.get('name','ایتالیا')}\n"
        f"جمعیت: {fn(italy.get('population', 0))}\n"
        f"رضایت مردم: {italy.get('satisfaction', 0)} از ۱۰۰\n"
        f"نرخ مالیات فعلی: {italy.get('tax_rate', 10)} درصد\n"
        f"درآمد مالیاتی تخمینی روزانه: {fn(estimated_daily_tax(italy))} دلار\n"
        f"وضعیت رفاه امروز: {'انجام شده' if italy.get('last_welfare_date') == today else 'انجام نشده'}\n"
        f"تعداد بازیکنان: {len(data.get('users', {}))}\n"
        f"تاریخ: {today}"
    )
    messages = [
        {"role": "system", "content": (
            "تو مدیر خودکار کشور ایتالیا در یک بازی متنی هستی. هر بار فقط یک تصمیم مدیریتی برای یک ساعت آینده بگیر. "
            "تمرکز فقط بر اقتصاد، مالیات، رفاه عمومی، رضایت مردم، رشد جمعیت و دیپلماسی/بیانیه عمومی است. "
            "هیچ دستور، تاکتیک یا توصیه مربوط به سلاح، حمله، هدف‌گیری یا خشونت تولید نکن. "
            "فقط یک شیء JSON معتبر با کلیدهای tax_rate و statement برگردان. "
            "tax_rate باید دقیقاً یکی از 5، 10، 15، 20، 25 باشد. "
            "statement یک بیانیه فارسی کوتاه و محترمانه حداکثر ۲۲۰ نویسه باشد؛ اگر بیانیه لازم نیست رشته خالی بده. "
            "عدد و قابلیت ساختگی نساز و بر اساس وضعیت واقعی کشور تصمیم بگیر."
        )},
        {"role": "user", "content": f"وضعیت فعلی ایتالیا:\n{context}\nتصمیم یک‌ساعته را در JSON بده."}
    ]
    # ثبت زمان شروع برای جلوگیری از درخواست تکراری هم‌زمان از زمان‌بند و پیام‌های کاربران.
    data["bot_ai_last_attempt"] = now.isoformat()
    save_data(data)
    try:
        decision = await asyncio.to_thread(_bot_ai_request_sync, messages)
        rate = decision.get("tax_rate", italy.get("tax_rate", 10))
        try:
            rate = int(rate)
        except (TypeError, ValueError):
            rate = int(italy.get("tax_rate", 10))
        if rate in TAX_RATES:
            italy["tax_rate"] = rate
        statement = decision.get("statement", "")
        if not isinstance(statement, str):
            statement = ""
        statement = statement.strip()[:220]

        # زمان و مصرف API پس از دریافت پاسخ ثبت می‌شوند تا خطای موقت، سهمیه را نسوزاند.
        data["bot_ai_last_action"] = now.isoformat()
        usage["count"] = int(usage.get("count", 0) or 0) + 1
        save_data(data)
        save_countries(countries)

        if statement:
            recipients = list(data.get("users", {}).keys())
            if recipients:
                announcement = f"🇮🇹 بیانیه دولت ایتالیا\n\n{statement}"
                sent = await send_many(bot, recipients, announcement)
                logger.info("بیانیه هوشمند ایتالیا برای %s کاربر ارسال شد.", sent)
        logger.info("مدیر هوشمند ایتالیا تصمیم گرفت؛ نرخ مالیات فعلی: %s%%", italy.get("tax_rate", 10))
    except Exception as exc:
        logger.error("خطا در تصمیم‌گیری هوشمند ایتالیا: %s", exc)


_BOT_AI_LOCK = asyncio.Lock()

async def bot_ai(bot,data,countries):
    """قفل مشترک برای جلوگیری از اجرای هم‌زمان از زمان‌بند و هندلر پیام‌ها."""
    async with _BOT_AI_LOCK:
        await _bot_ai_locked(bot,data,countries)

# ---------- BOT counterattack ----------
async def _bot_counterattack_body(bot, data, countries, attacked_uid, reason="", attacked_eq="", attacked_amount=0):
    """اجرای پاسخ هوشمند پس از مکث اولیه و داخل قفل وضعیت بازی."""
    try:
        latest_data = load_data()
        latest_countries = load_countries()
        if isinstance(latest_data, dict):
            data = latest_data
        if isinstance(latest_countries, dict):
            countries = latest_countries

        if attacked_uid == "BOT_AI":
            return
        bot_country = data.get("bot_country")
        if not bot_country or bot_country not in countries or countries[bot_country].get("owner") != "BOT_AI":
            bot_country = next((c for c, info in countries.items() if info.get("owner") == "BOT_AI"), None)
        if not bot_country:
            logger.warning("ضدپاسخ هوشمند لغو شد؛ کشور BOT_AI پیدا نشد.")
            return

        target_code = next((c for c, info in countries.items() if info.get("owner") == attacked_uid), None)
        if not target_code or target_code == bot_country:
            return

        today = date.today().isoformat()
        usage = data.setdefault("bot_ai_combat_usage", {"date": today, "count": 0})
        if usage.get("date") != today:
            usage["date"] = today
            usage["count"] = 0
        if int(usage.get("count", 0) or 0) >= 50:
            logger.warning("سهمیه روزانه تصمیم‌های واکنشی هوش مصنوعی تکمیل شده است.")
            try:
                await bot.send_message(attacked_uid, "🤖 دولت ایتالیا به دلیل محدودیت روزانه تصمیم‌های هوش مصنوعی، فعلاً پاسخ خودکار صادر نمی‌کند.")
            except Exception:
                pass
            return

        # در ضدحمله، همان تجهیزی استفاده می‌شود که بازیکن در حمله به کار برده است.
        # مقدار پاسخ برای تمام تجهیزات رزمی، ۱۵۰٪ مقدار حمله (با گرد کردن رو به بالا) است.
        response_equipment = str(attacked_eq or "").strip()
        try:
            incoming_amount = max(0, int(attacked_amount or 0))
        except (TypeError, ValueError, OverflowError):
            incoming_amount = 0
        if response_equipment not in ATTACK_EQUIPMENT or response_equipment not in EQUIP or incoming_amount <= 0:
            logger.warning("ضدپاسخ انجام نشد؛ تجهیز یا تعداد حمله ورودی معتبر نیست.")
            return
        required_response_amount = max(1, (incoming_amount * 3 + 1) // 2)

        bot_eq = data.setdefault("user_eq", {}).setdefault("BOT_AI", {})
        try:
            current_response_stock = max(0, int(bot_eq.get(response_equipment, 0)))
        except (TypeError, ValueError, OverflowError):
            current_response_stock = 0
        # موجودی کشور تحت مدیریت هوش مصنوعی برای اجرای پاسخ کامل تأمین می‌شود.
        bot_eq[response_equipment] = max(current_response_stock, required_response_amount)

        available = [
            {"name": name, "stock": int(amount), "game_power": int(EQUIP[name][3])}
            for name, amount in bot_eq.items()
            if name in ATTACK_EQUIPMENT and int(amount) > 0 and name in EQUIP
        ]
        if not available:
            # موجودی پایه داخل بازی؛ انتخاب نوع و مقدار پاسخ بعداً کاملاً با AI است.
            starter_inventory = {"اف۲۲": 200, "موشک": 500, "پدافند": 600, "تانک": 150,
                                 "پهپاد": 200, "بمب اتم": 20, "خیبرشکن": 100, "ناو": 50}
            for item_name, item_amount in starter_inventory.items():
                if item_name in ATTACK_EQUIPMENT and item_name in EQUIP:
                    bot_eq[item_name] = item_amount
            available = [
                {"name": name, "stock": int(amount), "game_power": int(EQUIP[name][3])}
                for name, amount in bot_eq.items()
                if name in ATTACK_EQUIPMENT and int(amount) > 0 and name in EQUIP
            ]
        if not available:
            logger.warning("ضدپاسخ هوشمند انجام نشد؛ موجودی تجهیزات بازی ایتالیا خالی است.")
            try:
                await bot.send_message(attacked_uid, "🤖 دولت ایتالیا در حال حاضر موجودی کافی برای پاسخ در بازی ندارد.")
            except Exception:
                pass
            return

        target_info = countries[target_code]
        defense = int(defense_power(data, attacked_uid))
        bot_info = countries[bot_country]
        context = {
            "bot_country": {"code": bot_country, "name": bot_info.get("name"), "damage": int(bot_info.get("damage_taken", 0))},
            "attacker_country": {"code": target_code, "name": target_info.get("name"), "damage": int(target_info.get("damage_taken", 0)), "defense": defense},
            "reason": str(reason)[:80],
            "incoming_player_attack": {"equipment": response_equipment, "amount": incoming_amount},
            "required_counterattack": {"equipment": response_equipment, "amount": required_response_amount},
            "available_game_inventory": available,
            "allowed_equipment_names": [item["name"] for item in available]
        }
        messages = [
            {"role": "system", "content": (
                "تو هوش مصنوعی زنده و مستقل دولت ایتالیا در یک بازی متنی خیالی هستی. پس از حمله به کشور تحت مدیریتت، "
                "با توجه به وضعیت واقعی همین لحظه بازی، موجودی، خسارت و قدرت دفاعی طرف مقابل تصمیم بگیر. "
                "هیچ برنامه یا انتخاب از پیش‌تعیین‌شده‌ای برای بیانیه و تحلیل نداری؛ هر بار وضعیت را بررسی کن. "
                "برای پاسخ رزمی، دقیقاً همان تجهیز ثبت‌شده در required_counterattack.equipment و دقیقاً همان تعداد "
                "ثبت‌شده در required_counterattack.amount را به کار ببر؛ این قانون برای همه تجهیزات مجاز حمله یکسان است "
                "و نباید تجهیز یا تعداد را تغییر بدهی. فقط برای مکانیک‌های همین بازی تصمیم بگیر. "
                "یک بیانیه فارسی طبیعی بنویس که از مهاجم بپرسد چرا حمله کرده و موضع دولت ایتالیا چیست؛ "
                "حداکثر ۳۰۰ نویسه. فقط JSON معتبر با کلیدهای equipment، amount، statement و reasoning برگردان."
            )},
            {"role": "user", "content": "وضعیت لحظه‌ای بازی و تصمیم مستقل تو:\n" + json.dumps(context, ensure_ascii=False)}
        ]

        # انتخاب تجهیز و تعداد پاسخ از قانون ۱۵۰٪ می‌آید؛ API فقط متن بیانیه و تحلیل را می‌سازد.
        try:
            decision = await asyncio.to_thread(_bot_ai_request_sync, messages)
            if not isinstance(decision, dict):
                decision = {}
        except Exception as ai_exc:
            logger.warning("تولید بیانیه ضدحمله با API ناموفق بود؛ پاسخ بازی طبق قانون ادامه می‌یابد: %s", ai_exc)
            decision = {}
        selected = response_equipment
        use = required_response_amount
        stock_map = {item["name"]: item["stock"] for item in available}
        if selected not in stock_map or stock_map[selected] < use:
            # اطمینان نهایی از موجودی کافی برای تجهیزِ مورد استفاده در حمله.
            bot_eq[selected] = max(0, use)
            stock_map[selected] = int(bot_eq[selected])
        statement = decision.get("statement", "")
        if not isinstance(statement, str):
            statement = ""
        statement = statement.strip()[:300]
        reasoning = decision.get("reasoning", "")
        if not isinstance(reasoning, str):
            reasoning = ""
        reasoning = reasoning.strip()[:350]

        usage["count"] = int(usage.get("count", 0) or 0) + 1
        bot_eq[selected] = max(0, stock_map[selected] - use)
        eq_power = max(1, int(EQUIP[selected][3]))
        attack_power = int(use * eq_power * 0.75)
        win_ch = max(0.20, min(0.92, attack_power / (attack_power + defense))) if defense > 0 else 0.85
        won = False if target_code == "US" else random.random() < win_ch
        damage = max(1, int(attack_power * (0.55 if won else 0.12)))
        target_info["damage_taken"] = int(target_info.get("damage_taken", 0)) + damage

        destroyed = False
        if target_code != "US" and target_info["damage_taken"] >= 200000:
            await destroy(bot, data, countries, target_code, attacked_uid)
            destroyed = True

        save_countries(countries)
        save_data(data)
        flag = target_info.get("flag", "🌍")
        name = target_info.get("name", "کشور")
        result = (
            "🤖🇮🇹 پاسخ هوشمند دولت ایتالیا\n\n"
            f"🗣 بیانیه دولت: {statement or 'دولت ایتالیا حمله اخیر را بی‌پاسخ نمی‌گذارد.'}\n\n"
            f"🎯 کشور هدف: {flag} {name}\n"
            f"🧠 تحلیل تصمیم هوش مصنوعی: {reasoning or 'تصمیم بر اساس وضعیت لحظه‌ای بازی گرفته شد.'}\n"
            f"🎮 انتخاب هوش مصنوعی: {selected} × {fn(use)}\n"
            f"💥 نتیجه بازی: {fn(damage)} امتیاز خسارت\n"
            f"📊 خسارت کل کشور: {fn(target_info.get('damage_taken', 0))}/۲۰۰,۰۰۰\n"
        )
        if destroyed:
            result += "🏳️ کشور شما طبق قوانین بازی از دست رفت."
        elif won:
            result += "🔴 پاسخ ایتالیا در نبرد بازی موفق بود."
        else:
            result += "🟡 پاسخ اجرا شد، اما نتیجه نبرد به نفع ایتالیا نبود."

        try:
            await bot.send_message(attacked_uid, result, chat_keypad=get_main_menu())
        except Exception:
            pass
        try:
            recipients = list(data.get("users", {}).keys())
            if recipients and statement:
                await send_many(bot, recipients, f"🇮🇹 بیانیه پس از حمله\n\n{statement}")
        except Exception:
            pass
        try:
            await broadcast_war(
                bot, data, countries, "BOT_AI", target_code,
                selected, use, damage, won,
                "🤖 پاسخ بازی با تصمیم زنده هوش مصنوعی و پس از ۳۰ ثانیه اجرا شد."
            )
        except Exception:
            pass
        logger.info("پاسخ زنده AI برای %s اجرا شد؛ انتخاب=%s، تعداد=%s", target_code, selected, use)
    except Exception as e:
        logger.error("خطا در پاسخ زنده هوش مصنوعی: %s\n%s", e, traceback.format_exc())
        try:
            await bot.send_message(attacked_uid, "⚠️ هوش مصنوعی نتوانست تصمیم معتبر بسازد؛ برای جلوگیری از اجرای تصمیم از پیش‌تعیین‌شده، ضدپاسخ خودکار انجام نشد.")
        except Exception:
            pass


async def bot_counterattack(bot, data, countries, attacked_uid, reason="", attacked_eq="", attacked_amount=0):
    """مکث ۳۰ ثانیه‌ای بازی حفظ می‌شود؛ سپس تغییرات ضدحمله اتمیک اجرا می‌شوند."""
    await asyncio.sleep(30)
    async with _GAME_STATE_LOCK:
        await _bot_counterattack_body(bot, data, countries, attacked_uid, reason, attacked_eq, attacked_amount)

# ---------- destroy country ----------
async def destroy(bot,data,countries,code,owner):
    info=countries[code]
    if owner and owner!="BOT_AI" and owner in data.get("users",{}):
        data.setdefault("destroyed_country_snapshots",{})[owner] = {
            "code": code, "country": dict(info),
            "user": dict(data["users"].get(owner,{})),
            "equipment": dict(data.get("user_eq",{}).get(owner,{})),
            "packs": list(data.get("user_packs",{}).get(owner,[])),
            "saved_at": datetime.now().isoformat()
        }
        data["users"][owner]["has_country"]=False
        data["users"][owner]["coins"]=0
        data.setdefault("user_eq",{})[owner]={}
        data.setdefault("user_packs",{})[owner]=[]
    countries[code]["owner"]=None; countries[code]["damage_taken"]=0
    for key in ("population","satisfaction","inflation","tax_rate","last_tax_date","last_welfare_date","economy_created","last_economy_update"): countries[code].pop(key,None)
    save_data(data); save_countries(countries)
    if owner and owner!="BOT_AI":
        try: await bot.send_message(owner,f"💥 کشور {info['flag']} {info['name']} نابود شد!\nتمامی دارایی‌ها پاک شد.",chat_keypad=get_main_menu())
        except: pass
    asyncio.create_task(send_many(bot, list(data["users"]), f"☠️ کشور {info['flag']} {info['name']} نابود شد!"))

# ---------- broadcast ----------
async def broadcast_war(bot,data,countries,attacker_uid,target,eq_name,amt,damage,won,extra=""):
    tinfo=countries.get(target,{})
    ac=None
    for c,i in countries.items():
        if i.get("owner")==attacker_uid: ac=i; break
    if not ac or not tinfo: return
    aname=data["users"].get(attacker_uid,{}).get("username","نامشخص")
    towner=tinfo.get("owner")
    tname="🤖 ربات" if towner=="BOT_AI" else data["users"].get(towner,{}).get("username","نامشخص")
    emoji="🏆" if won else "💀"
    txt=f"{st('پیروز شد!','b')}" if won else f"{st('شکست خورد!','b')}"
    col="🟢" if won else "🔴"
    msg=f"🌐 {mh('خبر فوری','📡')}\n\n{col} {ac['flag']} {ac['name']} به {tinfo['flag']} {tinfo['name']} حمله کرد!\n⚔️ مهاجم: {aname}\n🛡 مدافع: {tname}\n💣 سلاح: {eq_name} × {fn(amt)}\n💥 خسارت: {fn(damage)}\n{extra}\nنتیجه: {emoji} {txt}"
    await send_many(bot, list(data["users"]), msg)

# ---------- attack ----------
def record_battle(data, uid, target, won, damage, eq, amount, opponent_owner):
    """Store a small bounded battle history; never raises into the battle flow."""
    try:
        logs=data.setdefault("attack_logs",[])
        logs.append({
            "uid":str(uid), "target":str(target), "won":bool(won),
            "damage":int(damage), "equipment":str(eq), "amount":int(amount),
            "opponent":str(opponent_owner), "time":datetime.now().isoformat()
        })
        if len(logs)>100:
            del logs[:-100]
    except Exception as e:
        logger.error(f"battle history error: {e}")


# ---------- تجهیزات ویژه ----------
# هر تجهیز علاوه بر قدرت پایه، یک قابلیت واقعی در نبرد دارد.
EQUIP_ABILITIES = {
    "سپر انرژی": {"dmg_reduce": 0.12, "desc": "🛡️ ۱۲٪ کاهش خسارت دریافتی"},
    "پدافند لیزری": {"def_mult": 1.18, "desc": "🔴 ۱۸٪ افزایش پدافند"},
    "رادار پیشرفته": {"win_bonus": 0.04, "desc": "📡 ۴٪ افزایش شانس برد"},
    "ماهواره شناسایی": {"win_bonus": 0.07, "desc": "🛰️ ۷٪ افزایش شانس برد"},
    "شبکه ماهواره‌ای": {"win_bonus": 0.10, "loot_bonus": 0.12, "desc": "🌌 ۱۰٪ شانس برد + ۱۲٪ شانس غنیمت"},
    "مرکز سایبری": {"attack_mult": 1.10, "def_mult": 1.06, "desc": "💻 ۱۰٪ افزایش قدرت حمله + ۶٪ پدافند"},
    "مرکز فرماندهی": {"attack_mult": 1.08, "def_mult": 1.10, "desc": "🏰 ۸٪ حمله + ۱۰٪ پدافند"},
    "ناوگان دریایی": {"attack_mult": 1.14, "desc": "⚓ ۱۴٪ افزایش قدرت حمله"},
    "کارخانه تجهیزات": {"attack_mult": 1.06, "loot_bonus": 0.10, "desc": "🏭 ۶٪ حمله + ۱۰٪ غنیمت"},
    "بانک مرکزی": {"coin_bonus": 50, "desc": "🏦 هنگام برد ۵۰ دلار اضافه"},
    "بازار جهانی": {"coin_bonus": 80, "desc": "📈 هنگام برد ۸۰ دلار اضافه"},
    "انبار لجستیک": {"dmg_reduce": 0.08, "desc": "📦 ۸٪ کاهش خسارت دریافتی"},
    "نیروگاه انرژی": {"attack_mult": 1.05, "def_mult": 1.05, "desc": "⚡ ۵٪ افزایش حمله و پدافند"},
    "مرکز پزشکی": {"repair": 350, "desc": "🏥 پس از نبرد ۳۵۰ خسارت کشور خودی را ترمیم می‌کند"},
    "سامانه ارتباطی": {"win_bonus": 0.06, "dmg_reduce": 0.04, "desc": "📶 ۶٪ شانس برد + ۴٪ کاهش خسارت"},
    "هوش مصنوعی فرماندهی": {"win_bonus": 0.03, "loot_bonus": 0.05, "desc": "🤖 ۳٪ بهبود شانس نتیجه + ۵٪ شانس پاداش؛ ابزار مدیریتی بازی"},
    "سپر پلاسما": {"dmg_reduce": 0.25, "def_mult": 1.08, "desc": "🔰 ۲۵٪ کاهش خسارت + ۸٪ پدافند"},
    "ناوگان رباتیک": {"attack_mult": 1.18, "dmg_reduce": 0.05, "desc": "🤖 ۱۸٪ حمله + ۵٪ کاهش خسارت"},
    "مرکز تحقیقات": {"attack_mult": 1.12, "win_bonus": 0.04, "desc": "🧪 ۱۲٪ حمله + ۴٪ شانس برد"},
    "ابررادار": {"win_bonus": 0.12, "desc": "📡 ۱۲٪ افزایش شانس برد"},
    "پایگاه لجستیک": {"dmg_reduce": 0.08, "desc": "🚚 ۸٪ کاهش خسارت دریافتی"},
    "مرکز امداد": {"repair": 700, "desc": "🚑 پس از نبرد ۷۰۰ واحد از خسارت کشور را ترمیم می‌کند"},
    "شبکه هشدار": {"def_mult": 1.10, "win_bonus": 0.02, "desc": "🔔 ۱۰٪ پایداری دفاعی + ۲٪ شانس نتیجه"},
    "شبکه برق هوشمند": {"def_mult": 1.08, "repair": 150, "desc": "🔋 ۸٪ پایداری دفاعی + ترمیم ۱۵۰"},
    "مرکز دیپلماسی": {"coin_bonus": 120, "desc": "🕊️ هنگام پیروزی ۱۲۰ دلار اضافه"},
    "مخزن راهبردی": {"dmg_reduce": 0.06, "desc": "🛢️ ۶٪ کاهش خسارت دریافتی"},
    "سامانه ضد اختلال": {"def_mult": 1.12, "dmg_reduce": 0.05, "desc": "📡 ۱۲٪ پایداری دفاعی + ۵٪ کاهش خسارت"},
}

def equipment_effects(data, uid):
    """قابلیت‌های تجهیزاتی که در موجودی کاربر فعال هستند؛ برای جلوگیری از اعداد افراطی، اثر هر نوع حداکثر ۵ بار لحاظ می‌شود."""
    eq = data.get("user_eq", {}).get(uid, {})
    out = {"attack_mult": 1.0, "def_mult": 1.0, "win_bonus": 0.0,
           "dmg_reduce": 0.0, "loot_bonus": 0.0, "coin_bonus": 0,
           "repair": 0}
    for name, ability in EQUIP_ABILITIES.items():
        try: n = min(5, max(0, int(eq.get(name, 0))))
        except (TypeError,ValueError): n=0
        if not n: continue
        # درصدهای دفاع/حمله و شانس برد به صورت خطی و کنترل‌شده جمع می‌شوند.
        out["attack_mult"] *= 1 + (ability.get("attack_mult", 1.0)-1.0) * n
        out["def_mult"] *= 1 + (ability.get("def_mult", 1.0)-1.0) * n
        out["win_bonus"] += ability.get("win_bonus", 0.0) * n
        out["dmg_reduce"] += ability.get("dmg_reduce", 0.0) * n
        out["loot_bonus"] += ability.get("loot_bonus", 0.0) * n
        out["coin_bonus"] += ability.get("coin_bonus", 0) * n
        out["repair"] += ability.get("repair", 0) * n
    out["dmg_reduce"] = min(0.60, out["dmg_reduce"])
    out["win_bonus"] = min(0.25, out["win_bonus"])
    out["loot_bonus"] = min(0.75, out["loot_bonus"])
    return out

def equipment_special_for_attack(eq):
    return EQUIP_ABILITIES.get(eq, {}).get("desc", "⚔️ اثر ویژه ندارد")

async def do_attack(bot,cid,data,countries,uid,target,eq,amt):
    if amt<=0: return await bot.send_message(cid,"❌ تعداد باید مثبت باشد.")
    last_attack = data["users"][uid].get("last_attack")
    if last_attack:
        try:
            last_time = datetime.fromisoformat(last_attack)
            if (datetime.now() - last_time).total_seconds() < 300:
                remaining = int(300 - (datetime.now() - last_time).total_seconds())
                return await bot.send_message(cid, f"⏳ {remaining} ثانیه تا حمله بعدی صبر کنید.")
        except: pass

    attacker_code = None
    for c,i in countries.items():
        if i.get("owner")==uid: attacker_code=c; break
    if not attacker_code: return await bot.send_message(cid,"❌ کشور ندارید!",chat_keypad=get_main_menu())
    tinfo=countries.get(target)
    if not tinfo or not tinfo.get("owner"): return await bot.send_message(cid,"❌ هدف نامعتبر!")
    if attacker_code==target: return await bot.send_message(cid,"❌ به خودتان نمی‌توانید حمله کنید!")
    now=datetime.now()
    active_pacts=[]
    for pact in data.get("non_aggression_pacts",[]):
        try:
            if now < datetime.fromisoformat(pact.get("until","")):
                active_pacts.append(pact)
                if {pact.get("a"),pact.get("b")}=={uid,tinfo.get("owner")}:
                    return await bot.send_message(cid,f"🕊️ میان کشور شما و {tinfo.get('name','کشور هدف')} توافق عدم حمله فعال است.\n⏳ پایان توافق: {pact.get('until','')[:16].replace('T',' ')}")
        except Exception:
            continue
    if len(active_pacts)!=len(data.get("non_aggression_pacts",[])):
        data["non_aggression_pacts"]=active_pacts
        save_data(data)

    if eq not in ATTACK_EQUIPMENT: return await bot.send_message(cid,"❌ این مورد تجهیز پشتیبانی/مدیریتی است و برای حمله استفاده نمی‌شود!")
    total = totaleq(data,uid).get(eq,0)
    if total<amt: return await bot.send_message(cid,f"❌ موجودی کافی نیست! (داری: {fn(total)})")

    user = data["users"][uid]
    atk_bonus = 1.0  # سیستم گروهک حذف شده است.
    towner = tinfo["owner"]
    attacker_fx = equipment_effects(data, uid)
    defender_fx = equipment_effects(data, towner)
    tdef = int(defense_power(data,towner) * defender_fx["def_mult"])
    eq_power = EQUIP[eq][3]
    attack_power = int(amt*eq_power*atk_bonus*attacker_fx["attack_mult"])
    base_win = (attack_power/(attack_power+tdef)) if tdef>0 else 0.9
    win_ch = max(0.2, min(0.92, base_win + attacker_fx["win_bonus"]))
    # قانون ویژه بازی: آمریکا در هر نبرد نتیجه را به نفع خود می‌گیرد.
    won = True if (attacker_code=="US" or target=="US") else random.random()<win_ch

    used,ok = consume(data,uid,eq,amt,save=False)
    if not ok: return await bot.send_message(cid,"❌ مصرف تجهیزات با خطا مواجه شد.")
    remaining = totaleq(data,uid).get(eq,0)
    data["users"][uid]["last_attack"] = datetime.now().isoformat()

    attacker_flag = countries[attacker_code]["flag"]
    attacker_name = countries[attacker_code]["name"]
    target_flag = tinfo["flag"]
    target_name = tinfo["name"]

    if won:
        dmg = int(attack_power*0.7)
        # دفاع‌های ویژه کشور هدف قبل از ثبت خسارت اعمال می‌شوند.
        dmg = int(dmg * (1 - defender_fx["dmg_reduce"]))
        countries[target]["damage_taken"] = countries[target].get("damage_taken",0)+dmg
        casualties, approval_loss = apply_war_impact(countries[target], dmg)
        destroyed = False
        if target!="US" and countries[target]["damage_taken"]>=200000:
            if towner in data.get("users",{}):
                await destroy(bot,data,countries,target,towner)
                destroyed=True
        loot_text = f"\n👥 تلفات غیرنظامی: {fn(casualties)} نفر\n😊 کاهش رضایت: {approval_loss} واحد"
        if not destroyed and towner!="BOT_AI" and random.random()<min(0.95, 0.4 + attacker_fx["loot_bonus"]):
            loot_item = random.choice(list(EQUIP.keys()))
            loot_amt = random.randint(1,5)
            addeq(data,uid,loot_item,loot_amt,save=False)
            loot_text += f"\n🎁 غنیمت: {loot_item} × {loot_amt}"
        if destroyed: loot_text += "\n☠️ کشور هدف نابود شد!"
        addc(data,uid,100 + attacker_fx["coin_bonus"],save=False)
        # مرکز پزشکی کشور خودی بخشی از خسارت قبلی را ترمیم می‌کند.
        if attacker_fx["repair"] and attacker_code in countries:
            countries[attacker_code]["damage_taken"] = max(0, countries[attacker_code].get("damage_taken",0) - attacker_fx["repair"])
        record_battle(data, uid, target, True, dmg, eq, used, towner)
        save_countries(countries); save_data(data)
        user_coins = get_coins(data,uid)
        result = f"{mh('گزارش نبرد','⚔️')}\n\n🏆 پیروز شدید!\n\n🗡 {attacker_flag} {attacker_name}\n🎯 {target_flag} {target_name}\n💣 {eq} × {fn(used)}\n📦 موجودی: {fn(remaining)}\n⚔️ قدرت حمله: {fn(attack_power)}\n🛡 پدافند دشمن: {fn(tdef)}\n📊 شانس برد: {int(win_ch*100)}٪\n✨ قابلیت فعال: {equipment_special_for_attack(eq)}\n💥 خسارت: {fn(dmg)} (کل: {fn(countries[target].get('damage_taken',0))}/۲۰۰,۰۰۰)\n{loot_text}\n💵 +۱۰۰ دلار\n💵 موجودی: {fn(user_coins)}"
        await bot.send_message(cid, result, chat_keypad=get_main_menu())
        asyncio.create_task(broadcast_war(bot,data,countries,uid,target,eq,used,dmg,True,loot_text))
        await notify_military_sanction_violations(bot, data, uid, attacker_code, target, countries)
        if towner=="BOT_AI":
            asyncio.create_task(bot_counterattack(bot,data,countries,uid,"player_won",eq,used))
    else:
        dmg = int(attack_power*0.15)
        countries[target]["damage_taken"] = countries[target].get("damage_taken",0)+dmg
        casualties, approval_loss = apply_war_impact(countries[target], dmg)
        destroyed = False
        if target!="US" and countries[target]["damage_taken"]>=200000:
            if towner in data.get("users",{}):
                await destroy(bot,data,countries,target,towner)
                destroyed=True
        casualty = f"\n👥 تلفات غیرنظامی: {fn(casualties)} نفر\n😊 کاهش رضایت: {approval_loss} واحد"
        if destroyed: casualty += "\n☠️ کشور هدف نابود شد!"
        addc(data,uid,-20,save=False)
        record_battle(data, uid, target, False, dmg, eq, used, towner)
        save_countries(countries); save_data(data)
        user_coins = get_coins(data,uid)
        result = f"{mh('گزارش نبرد','⚔️')}\n\n💀 شکست خوردید!\n\n🗡 {attacker_flag} {attacker_name}\n🎯 {target_flag} {target_name}\n💣 {eq} × {fn(used)}\n📦 موجودی: {fn(remaining)}\n⚔️ قدرت حمله: {fn(attack_power)}\n🛡 پدافند دشمن: {fn(tdef)}\n📊 شانس برد: {int(win_ch*100)}٪\n✨ قابلیت فعال: {equipment_special_for_attack(eq)}\n💥 خسارت: {fn(dmg)} (کل: {fn(countries[target].get('damage_taken',0))}/۲۰۰,۰۰۰)\n{casualty}\n💵 -۲۰ دلار\n💵 موجودی: {fn(user_coins)}"
        await bot.send_message(cid, result, chat_keypad=get_main_menu())
        asyncio.create_task(broadcast_war(bot,data,countries,uid,target,eq,used,dmg,False,casualty))
        await notify_military_sanction_violations(bot, data, uid, attacker_code, target, countries)
        if towner=="BOT_AI":
            asyncio.create_task(bot_counterattack(bot,data,countries,uid,"player_lost",eq,used))

async def send_battle_report(bot, cid, data, countries, uid):
    logs=[x for x in data.get("attack_logs",[]) if str(x.get("uid"))==str(uid)]
    logs=logs[-10:][::-1]
    if not logs:
        return await bot.send_message(cid,"📜 هنوز هیچ نبردی در تاریخچه شما ثبت نشده است.",chat_keypad=get_main_menu())
    wins=sum(1 for x in logs if x.get("won"))
    total_damage=sum(int(x.get("damage",0)) for x in logs)
    lines=["📜 گزارش ۱۰ نبرد اخیر","","🏆 پیروزی: %d"%wins,"⚔️ نبردها: %d"%len(logs),f"💥 مجموع خسارت: {fn(total_damage)}",""]
    for x in logs:
        target=x.get("target","?")
        name=countries.get(target,{}).get("name",target)
        icon="🏆" if x.get("won") else "💀"
        lines.append(f"{icon} {name} | {x.get('equipment','-')} × {x.get('amount',0)} | 💥{fn(int(x.get('damage',0)))}")
    await bot.send_message(cid,"\n".join(lines),chat_keypad=get_main_menu())

# ---------- daily reward / leave ----------
async def daily(bot,cid,data,uid):
    today=date.today().isoformat()
    if "daily_rewards" not in data: data["daily_rewards"]={}
    if data["daily_rewards"].get(uid)==today: return await bot.send_message(cid,"❌ امروز دریافت کرده‌اید!")
    data["daily_rewards"][uid]=today
    addc(data,uid,500)
    await bot.send_message(cid,f"🎁 ۵۰۰ دلار دریافت کردید!\n💵 موجودی: {fn(get_coins(data,uid))}",chat_keypad=get_main_menu())

async def leave_country(bot,cid,data,countries,uid):
    my=None
    for c,i in countries.items():
        if i.get("owner")==uid: my=c; break
    if not my: return await bot.send_message(cid,"❌ کشوری ندارید!")
    info=countries[my]
    data["users"][uid]["has_country"]=False
    data["users"][uid]["coins"]=0
    data.setdefault("user_eq",{})[uid]={}
    data.setdefault("user_packs",{})[uid]=[]
    countries[my]["owner"]=None; countries[my]["damage_taken"]=0
    for key in ("population","satisfaction","inflation","tax_rate","last_tax_date","last_welfare_date","economy_created","last_economy_update"): countries[my].pop(key,None)
    save_data(data); save_countries(countries)
    await bot.send_message(cid,f"🚪 کشور {info['flag']} {info['name']} را ترک کردید!\n💀 تمام دارایی‌ها پاک شد.",chat_keypad=get_main_menu())


async def admin_reset_user(bot, data, countries, uid):
    if uid not in data.get("users",{}): return False
    for code,info in countries.items():
        if info.get("owner")==uid:
            info["owner"]=None; info["damage_taken"]=0
            for key in ("population","satisfaction","inflation","tax_rate","last_tax_date","last_welfare_date","economy_created","last_economy_update"): info.pop(key,None)
    u=data["users"][uid]
    u.update({"coins":0,"has_country":False,"warnings":0,"warning_log":[]})
    data.setdefault("user_eq",{})[uid]={}
    data.setdefault("user_packs",{})[uid]=[]
    save_data(data); save_countries(countries)
    try: await bot.send_message(uid,"👑 ادمین حساب شما را ریست کرد.")
    except Exception: pass
    return True

# ---------- admin functions ----------
async def admin_change_owner(bot,cid,data,countries,country_code,new_owner_uid):
    if country_code not in countries:
        await bot.send_message(cid,"❌ کشور نامعتبر!")
        return
    info=countries[country_code]
    old_owner=info.get("owner")
    if old_owner and old_owner!="BOT_AI" and old_owner in data.get("users",{}):
        data["users"][old_owner]["has_country"]=False
    if new_owner_uid not in data.get("users",{}):
        await bot.send_message(cid,"❌ کاربر مقصد وجود ندارد!")
        return
    for c,i in countries.items():
        if i.get("owner")==new_owner_uid and c!=country_code:
            await bot.send_message(cid,"❌ کاربر مقصد قبلاً یک کشور دارد!")
            return
    info["owner"]=new_owner_uid
    info.update({"population":1_000_000,"satisfaction":100,"inflation":0,"tax_rate":10,"last_tax_date":None,"last_welfare_date":date.today().isoformat(),"economy_created":datetime.now().isoformat(),"last_economy_update":date.today().isoformat()})
    if "has_country" not in data["users"][new_owner_uid]: data["users"][new_owner_uid]["has_country"]=True
    data["users"][new_owner_uid]["has_country"]=True
    save_data(data); save_countries(countries)
    new_name=data["users"][new_owner_uid].get("username",new_owner_uid[:10])
    await bot.send_message(cid,f"✅ مالک {info['flag']} {info['name']} به {new_name} (`{new_owner_uid}`) تغییر یافت.")

async def admin_reset_country(bot,cid,data,countries,country_code):
    if country_code not in countries:
        await bot.send_message(cid,"❌ کشور نامعتبر!")
        return
    info=countries[country_code]
    old_owner=info.get("owner")
    if old_owner and old_owner!="BOT_AI" and old_owner in data.get("users",{}):
        data["users"][old_owner]["has_country"]=False
        data["users"][old_owner]["coins"]=0
        data.setdefault("user_eq",{})[old_owner]={}
        data.setdefault("user_packs",{})[old_owner]=[]
    info["owner"]=None; info["damage_taken"]=0
    for key in ("population","satisfaction","inflation","tax_rate","last_tax_date","last_welfare_date","economy_created","last_economy_update"): info.pop(key,None)
    save_data(data); save_countries(countries)
    await bot.send_message(cid,f"✅ کشور {info['flag']} {info['name']} کاملاً ریست شد.")

# ---------- diplomatic negotiation ----------
def get_negotiation_country_kb(countries, uid, page=0):
    b=ChatKeypadBuilder()
    active=[(code,info) for code,info in countries.items()
            if info.get("owner") and info.get("owner") not in {uid,"BOT_AI"}]
    per_page=9; start=page*per_page; current=active[start:start+per_page]
    row=[]
    for code,info in current:
        row.append(b.button(id=f"nego_target_{code}",text=f"{info.get('flag','🌍')} {str(info.get('name','کشور'))[:16]}"))
        if len(row)==3:
            b.row(*row); row=[]
    if row: b.row(*row)
    nav=[]
    if page>0: nav.append(b.button(id=f"nego_page_{page-1}",text="◀️ قبل"))
    nav.append(b.button(id="negotiation_menu",text="🔙 بازگشت"))
    if start+per_page<len(active): nav.append(b.button(id=f"nego_page_{page+1}",text="بعد ▶️"))
    b.row(*nav)
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def negotiation_decision_keyboard(req_id, peace=False):
    b=ChatKeypadBuilder()
    if peace:
        b.row(b.button(id=f"nego_deal_accept_{req_id}",text="✅ قبول آتش‌بس"),
              b.button(id=f"nego_deal_reject_{req_id}",text="❌ رد"))
    else:
        b.row(b.button(id=f"nego_deal_accept_{req_id}",text="✅ قبول"),
              b.button(id=f"nego_deal_reject_{req_id}",text="❌ رد"))
    b.row(b.button(id=f"nego_room_{req_id}",text="🕊️ ورود به میز مذاکره"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def negotiation_room_keyboard(req, uid):
    b=ChatKeypadBuilder()
    other=req.get("to") if req.get("from")==uid else req.get("from")
    if req.get("status")=="active":
        b.row(b.button(id=f"nego_offer_{req['id']}",text="💵 پیشنهاد پرداخت"))
        b.row(b.button(id=f"nego_demand_{req['id']}",text="💵 غرامت برای عدم حمله"))
        b.row(b.button(id=f"nego_peace_{req['id']}",text="🕊️ پیشنهاد آتش‌بس"))
    b.row(b.button(id="negotiation_menu",text="🔙 میز مذاکره"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def negotiation_room_text(req, data, uid):
    other=req.get("to") if req.get("from")==uid else req.get("from")
    other_name=data.get("users",{}).get(other,{}).get("username",other[:12])
    my_country=req.get("from_country") if req.get("from")==uid else req.get("to_country")
    other_country=req.get("to_country") if req.get("from")==uid else req.get("from_country")
    status={"active":"🟢 در حال مذاکره","pending":"🟡 در انتظار پاسخ","peace":"🕊️ آتش‌بس پذیرفته شد","declined":"❌ رد شده"}.get(req.get("status"),"⚪ پایان‌یافته")
    out=[f"🕊️ میز مذاکره | {req.get('id')}",f"🌍 کشور شما: {my_country}",f"🌐 طرف مذاکره: {other_country} ({other_name})",status,"","📋 سوابق مذاکره:"]
    events=req.get("events",[])
    for ev in events[-12:]:
        kind=ev.get("kind")
        if kind=="offer":
            label="پیشنهاد پرداخت"
        elif kind=="demand":
            label="درخواست پرداخت"
        elif kind=="peace":
            label="پیشنهاد آتش‌بس"
        elif kind=="accepted":
            label="توافق مالی انجام شد"
        elif kind=="rejected":
            label="پیشنهاد رد شد"
        else:
            label=ev.get("label","رویداد")
        amount=f" | 💵 {fn(ev.get('amount',0))}" if ev.get("amount") else ""
        out.append(f"• {ev.get('by_name','فرمانده')}: {label}{amount}")
    if not events: out.append("هنوز پیامی ثبت نشده است.")
    pending=req.get("pending_offer")
    if pending and pending.get("to")==uid:
        kind=pending.get("kind")
        if kind=="offer":
            desc=f"💵 {fn(pending['amount'])} دلار به شما پیشنهاد شده است."
        elif kind=="demand":
            desc=f"💵 درخواست غرامت {fn(pending['amount'])} دلار برای عدم حمله ثبت شده است."
        else:
            desc="🕊️ طرف مقابل پیشنهاد آتش‌بس داده است."
        out.extend(["",desc])
    if req.get("status")!="active":
        out.extend(["","این میز مذاکره فعال نیست."])
    else:
        out.extend(["","پیام آزاد غیرفعال است؛ فقط گزینه‌های آماده و مقدار عددی قابل ارسال است."])
    return "\n".join(out)

# ---------- keyboards ----------
def get_main_menu():
    b=ChatKeypadBuilder()
    b.row(b.button(id="buy_country",text="🌍 کشورگیری"),b.button(id="attack",text="⚔️ حمله"))
    b.row(b.button(id="my_info",text="👤 پروفایل"),b.button(id="equipment_shop",text="🛒 فروشگاه"))
    b.row(b.button(id="buy_single",text="🎯 خرید تجهیزات"),b.button(id="send_message",text="📨 بیانیه"))
    b.row(b.button(id="top_owners",text="🏆 رتبه‌بندی"),b.button(id="ai_advisor",text="🤖 مشاور هوش مصنوعی"))
    b.row(b.button(id="daily_reward",text="🎁 پاداش روزانه"),b.button(id="people_economy",text="🏛 مردم و مالیات"))
    b.row(b.button(id="stock_exchange",text="📈 بورس جهانی"),b.button(id="alliance_menu",text="🤝 اتحادها"))
    b.row(b.button(id="battle_report",text="📜 گزارش جنگ"))
    b.row(b.button(id="redeem_code",text="🎁 کد جایزه"))
    b.row(b.button(id="transfer_coins",text="💵 انتقال دلار"),b.button(id="transfer_status",text="📊 سقف انتقال"))
    b.row(b.button(id="rules",text="📜 قوانین"),b.button(id="my_warnings",text="⚠️ اخطارهای من"))
    b.row(b.button(id="negotiation_menu",text="🕊️ میز مذاکره"))
    b.row(b.button(id="sanctions",text="🚫 تحریم کشورها"))
    b.row(b.button(id="restore_country_request",text="♻️ درخواست برگشت کشور"))
    b.row(b.button(id="leave_country",text="🚪 خروج از کشور"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_alliance_menu(is_member,is_leader):
    b=ChatKeypadBuilder()
    b.row(b.button(id="alliance_list",text="📋 لیست اتحادها"))
    if not is_member:
        b.row(b.button(id="alliance_create",text="📝 ایجاد اتحاد"))
    else:
        b.row(b.button(id="alliance_info",text="🔍 اتحاد من"))
        b.row(b.button(id="alliance_chat",text="💬 چت اتحاد"))
        b.row(b.button(id="alliance_leave",text="🚪 خروج"))
        b.row(b.button(id="alliance_betray",text="💀 خیانت"))
        if is_leader:
            b.row(b.button(id="alliance_manage",text="👥 مدیریت اعضا"))
            b.row(b.button(id="alliance_disband",text="❌ انحلال"))
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_countries_kb(countries,page=0):
    b=ChatKeypadBuilder()
    lst=list(countries.items())
    start=page*12; end=start+12; cur=lst[start:end]
    row=[]
    for code,info in cur:
        st="🟢" if info.get("owner") else "⚪"
        bt="🤖" if info.get("owner")=="BOT_AI" else ""
        row.append(b.button(id=f"country_{code}",text=f"{info['flag']} {st}{bt}"))
        if len(row)==3: b.row(*row); row=[]
    if row: b.row(*row)
    nav=[]
    if page>0: nav.append(b.button(id=f"countries_page_{page-1}",text="◀️ قبل"))
    nav.append(b.button(id="back_to_menu",text="🏠 خانه"))
    if end<len(lst): nav.append(b.button(id=f"countries_page_{page+1}",text="بعد ▶️"))
    if nav: b.row(*nav)
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_attack_countries_kb(countries,page=0):
    b=ChatKeypadBuilder()
    active=[(c,i) for c,i in countries.items() if i.get("owner")]
    start=page*9; end=start+9; cur=active[start:end]
    row=[]
    for code,info in cur:
        bt=" 🤖" if info.get("owner")=="BOT_AI" else ""
        row.append(b.button(id=f"attack_{code}",text=f"{info['flag']} {info['name']}{bt}"))
        if len(row)==3: b.row(*row); row=[]
    if row: b.row(*row)
    nav=[]
    if page>0: nav.append(b.button(id=f"attack_page_{page-1}",text="◀️"))
    nav.append(b.button(id="back_to_menu",text="🏠"))
    if end<len(active): nav.append(b.button(id=f"attack_page_{page+1}",text="▶️"))
    if nav: b.row(*nav)
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_admin_country_kb(countries,action_prefix,page=0):
    b=ChatKeypadBuilder(); lst=list(countries.items()); start=page*12; cur=lst[start:start+12]; row=[]
    for code,info in cur:
        owner="🟢" if info.get("owner") else "⚪"; row.append(b.button(id=f"{action_prefix}{code}",text=f"{info['flag']} {owner} {info['name'][:9]}"))
        if len(row)==3:b.row(*row); row=[]
    if row:b.row(*row)
    nav=[]
    if page>0:nav.append(b.button(id=f"ad_view_c_page_{page-1}",text="◀️ قبل"))
    nav.append(b.button(id="ad_back_to_admin",text="👑 ادمین"))
    if start+12<len(lst):nav.append(b.button(id=f"ad_view_c_page_{page+1}",text="بعد ▶️"))
    b.row(*nav); return b.build(resize_keyboard=True,on_time_keyboard=True)


def get_attack_eq_kb(ueq,upacks,target):
    b=ChatKeypadBuilder()
    items={}
    for eq,cnt in ueq.items():
        if cnt>0 and eq in ATTACK_EQUIPMENT: items[eq]=items.get(eq,0)+cnt
    row=[]
    for eq,cnt in list(items.items())[:24]:
        short=eq[:10]+".." if len(eq)>10 else eq
        row.append(b.button(id=f"eq_{target}_{eq}",text=f"🔸 {short} ({cnt})"))
        if len(row)==2: b.row(*row); row=[]
    if row: b.row(*row)
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_attack_amt_kb(target,eq,max_cnt):
    b=ChatKeypadBuilder()
    amounts=[1,5,10,25,50,100,200,500]
    row=[]
    for amt in amounts:
        if amt<=max_cnt: row.append(b.button(id=f"amt_{target}_{eq}_{amt}",text=f"🎯 {amt}"))
        if len(row)==4: b.row(*row); row=[]
    if row: b.row(*row)
    b.row(b.button(id=f"custom_{target}_{eq}",text="✏️ تعداد دلخواه"),b.button(id="back_to_menu",text="🏠"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_single_eq_kb(uid=None, data=None, countries=None):
    b=ChatKeypadBuilder()
    cats={}
    for eq,info in EQUIP.items():
        cats.setdefault(info[2],[]).append((eq,info))
    for cat,items in cats.items():
        row=[]
        for eq,info in items[:4]:
            embargo = equipment_is_embargoed(data, uid, eq) if data is not None and uid is not None else False
            marker = " | ⛔ تحریم" if embargo else ""
            shown_price = equipment_purchase_price(data, countries, uid, eq) if data is not None and uid is not None and countries is not None else info[0]
            row.append(b.button(id=f"buyeq_{eq}",text=f"{info[1]} {eq} | 💵{shown_price}{marker}"))
            if len(row)==3: b.row(*row); row=[]
        if row: b.row(*row)
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_shop_menu(uid=None, data=None):
    b=ChatKeypadBuilder()
    for pn,pi in PACKS.items():
        blocked_items = set(pi[3]) & SANCTIONED_EQUIPMENT if len(pi) > 3 else set()
        embargoed = bool(blocked_items and data is not None and uid is not None and active_sanctions(data, str(uid), "equipment"))
        marker = " | ⛔ تحریم تجهیزات" if embargoed else ""
        b.row(b.button(id=f"shop_{pn}",text=f"{pi[1]} {pn} | 💰{fn(pi[0])}{marker}"))
    b.row(b.button(id="restore_country_request",text="♻️ پک برگشتن کشور | ۱۰۰,۰۰۰ تومان"))
    b.row(b.button(id="buy_coins_request",text="💵 درخواست خرید دلار"))
    b.row(b.button(id="back_to_menu",text="🏠 بازگشت"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def get_admin_panel(bs, data=None, uid=None):
    data = data or {"admin_accounts":{}}
    uid = str(uid or "")
    b=ChatKeypadBuilder(); rows=[
        ("stats",[("ad_stats","📊 آمار"),("ad_system","🛡 وضعیت سیستم")]),
        ("countries",[("ad_countries","🌍 کشورها"),("ad_change_owner","🔄 تغییر مالک"),("ad_reset_country","♻️ ریست کشور"),("ad_reset_damage","💥 ریست خسارت"),("ad_give_country","🌍 اعطای کشور")]),
        ("users",[("ad_users","👥 کاربران"),("ad_user_search","🔎 جستجوی کاربر"),("ad_give_bonus","🎁 پاداش کاربر"),("ad_reset_user","👑 ریست کاربر")]),
        ("economy",[("ad_economy","💰 اقتصاد"),("ad_add_coins","💵 +دلار"),("ad_remove_coins","💵 -دلار"),("ad_transfer_reset","💵 ریست سقف انتقال"),("ad_trade_stats","📈 تجارت")]),
        ("inventory",[("ad_promo","📦 تبلیغ پک"),("ad_add_pack","🎁 +پک"),("ad_add_eq","➕ +تجهیزات"),("ad_remove_eq","➖ -تجهیزات")]),
        ("moderation",[("ad_ban","🚫 مسدود"),("ad_unban","✅ رفع مسدود"),("ad_warn","⚠️ اخطار"),("ad_unwarn","🧹 حذف اخطار")]),
        ("broadcast",[("ad_broadcast","📣 همگانی")]),
        ("rewards",[("ad_reward_code","🎟️ ساخت کد"),("ad_reward_list","📋 کدها"),("ad_reward_delete","🗑 حذف کد")]),
        ("purchases",[("ad_purchases","🧾 سفارش‌ها")]),
        ("sanctions",[("ad_sanctions","🚫 مدیریت تحریم‌ها")]),
        ("backup",[("ad_backup","💾 دریافت بکاپ"),("ad_restore","♻️ بازیابی بکاپ")]),
    ]
    for perm,items in rows:
        if admin_can(uid,data,perm):
            visible=[b.button(id=i,text=t) for i,t in items]
            for j in range(0,len(visible),2): b.row(*visible[j:j+2])
    if is_full_admin(uid,data):
        b.row(b.button(id="ad_admins",text="👑 مدیران و دسترسی‌ها"))
    if admin_can(uid,data,"bot"):
        b.row(b.button(id="ad_bot_off" if bs.get("online",True) else "ad_bot_on",text="🔴 خاموش کردن ربات" if bs.get("online",True) else "🟢 روشن کردن ربات"))
    b.row(b.button(id="ad_to_main_menu",text="🏠 منوی اصلی"),b.button(id="ad_close",text="🔒 خروج"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)


def get_admin_back():
    b=ChatKeypadBuilder(); b.row(b.button(id="ad_back_to_admin",text="🔙 پنل ادمین"),b.button(id="ad_to_main_menu",text="🏠 منوی اصلی")); return b.build(resize_keyboard=True,on_time_keyboard=True)
def get_admin_back_cancel():
    b=ChatKeypadBuilder(); b.row(b.button(id="ad_back_to_admin",text="🔙 پنل ادمین"),b.button(id="cancel",text="❌ لغو")); return b.build(resize_keyboard=True,on_time_keyboard=True)
def get_back():
    b=ChatKeypadBuilder(); b.row(b.button(id="back_to_menu",text="🏠 بازگشت")); return b.build(resize_keyboard=True,on_time_keyboard=True)
def get_cancel():
    b=ChatKeypadBuilder(); b.row(b.button(id="cancel",text="❌ لغو")); return b.build(resize_keyboard=True,on_time_keyboard=True)

# ---------- secure backup / restore ----------
BACKUP_VERSION = 2
BACKUP_FILES = {
    "data": DATA_FILE, "countries": COUNTRIES_FILE,
    "un": UN_FILE, "alliance": ALLIANCE_FILE, "status": BOT_STATUS_FILE
}

def create_backup_file():
    files = {key: safe_json_load(path, {}) for key, path in BACKUP_FILES.items()}
    canonical = json.dumps(files, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    import hashlib
    payload = {
        "format": "worldwar-backup", "version": BACKUP_VERSION,
        "created_at": datetime.now().isoformat(),
        "sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files
    }
    name = f"worldwar_backup_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
    out = Path(name)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out

def restore_backup_file(source):
    source=Path(source)
    if not source.is_file() or source.stat().st_size>50*1024*1024:
        raise ValueError("فایل بکاپ وجود ندارد یا اندازه آن بیش از حد مجاز است.")
    raw = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or raw.get("format") != "worldwar-backup" or raw.get("version") not in (1, BACKUP_VERSION):
        raise ValueError("ساختار یا نسخه فایل بکاپ معتبر نیست.")
    files = raw.get("files")
    required = set(BACKUP_FILES)
    if not isinstance(files, dict) or not required.issubset(files):
        raise ValueError("فایل بکاپ ناقص است.")
    if raw.get("version") == BACKUP_VERSION:
        import hashlib
        canonical = json.dumps(files, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if not raw.get("sha256") or not __import__("hmac").compare_digest(str(raw["sha256"]), hashlib.sha256(canonical).hexdigest()):
            raise ValueError("اعتبارسنجی سلامت بکاپ ناموفق بود؛ فایل دستکاری یا خراب شده است.")
    validators = {"data": dict, "countries": dict, "un": dict, "alliance": dict, "status": dict}
    for key, typ in validators.items():
        if not isinstance(files[key], typ):
            raise ValueError(f"بخش {key} ساختار معتبری ندارد.")
    if not isinstance(files["data"].get("users",{}),dict) or not isinstance(files["countries"],dict):
        raise ValueError("ساختار داده‌های کاربران یا کشورها معتبر نیست.")
    # Preserve the current live state before replacing anything.
    safety = create_backup_file()
    staged = {}
    try:
        for key, target in BACKUP_FILES.items():
            temp = target.with_suffix(target.suffix + ".restore.tmp")
            temp.write_text(json.dumps(files[key], ensure_ascii=False, indent=2), encoding="utf-8")
            staged[key] = (temp, target)
        for temp, target in staged.values():
            temp.replace(target)
    except Exception:
        # Roll back any target already replaced, using the safety snapshot.
        try:
            previous = json.loads(safety.read_text(encoding="utf-8"))
            for key, target in BACKUP_FILES.items():
                rollback_temp = target.with_suffix(target.suffix + ".rollback.tmp")
                rollback_temp.write_text(json.dumps(previous["files"][key], ensure_ascii=False, indent=2), encoding="utf-8")
                rollback_temp.replace(target)
        except Exception as rollback_error:
            logger.error(f"Backup restore rollback failed: {rollback_error}")
        for temp, _ in staged.values():
            try: temp.unlink(missing_ok=True)
            except Exception: pass
        raise
    return safety

async def deliver_backup(bot_instance, chat_id, path):
    """Send the already-created JSON backup using Rubka's documented file API."""
    path=Path(path)
    if not path.is_file() or path.stat().st_size <= 0:
        return False
    sender=getattr(bot_instance,"send_document",None)
    if not callable(sender):
        sender=getattr(bot_instance,"send_file",None)
    if not callable(sender):
        return False
    try:
        try:
            result=sender(chat_id, path=str(path), text="💾 نسخه پشتیبان اطلاعات ربات", file_name=path.name)
        except TypeError:
            # Compatibility fallback for Rubka builds exposing send_file instead.
            result=sender(chat_id, path=str(path), caption="💾 نسخه پشتیبان اطلاعات ربات", file_name=path.name)
        if hasattr(result,"__await__"): result=await result
        if isinstance(result,dict):
            status=str(result.get("status", "OK")).upper()
            if status not in ("OK","SUCCESS","TRUE"):
                logger.error("Rubika backup upload returned status=%s details=%s",status,result.get("status_det"))
                return False
        return True
    except Exception as exc:
        logger.exception("Backup file delivery failed: %s",exc)
        return False

async def attachment_local_path(msg, bot_instance):
    """Download the attached Rubika file to a temporary local JSON file."""
    import urllib.request
    item = getattr(msg, "file", None)
    if not item:
        return None
    def field(obj, key):
        if isinstance(obj, dict): return obj.get(key)
        return getattr(obj, key, None)
    file_id = field(item, "file_id") or field(item, "id")
    file_name = field(item, "file_name") or field(item, "name") or "backup.json"
    if not file_id or not str(file_name).lower().endswith(".json"):
        return None
    target = Path(tempfile.gettempdir()) / f"worldwar_restore_{int(time.time())}.json"
    downloader = getattr(bot_instance, "download_file", None)
    if callable(downloader):
        result = downloader(file_id, save_as=str(target))
        if hasattr(result, "__await__"): result = await result
        if isinstance(result, (str, Path)) and Path(result).is_file(): return Path(result)
        if target.is_file(): return target
    getter = getattr(bot_instance, "get_file", None) or getattr(bot_instance, "get_url_file", None)
    if callable(getter):
        info = getter(file_id)
        if hasattr(info, "__await__"): info = await info
        url = info.get("download_url") if isinstance(info, dict) else info
        if url:
            with urllib.request.urlopen(url, timeout=30) as response, target.open("wb") as out:
                shutil.copyfileobj(response, out)
            if target.is_file() and target.stat().st_size <= 50 * 1024 * 1024:
                return target
    return None

# ---------- admin accounts ----------
def _hash_admin_password(password,salt=None):
    import hashlib,base64,secrets
    salt=salt or secrets.token_bytes(16); digest=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,120000); return base64.b64encode(salt).decode()+":"+base64.b64encode(digest).decode()
def _verify_admin_password(password,stored):
    import hashlib,base64,hmac
    try:salt_b,digest_b=stored.split(":",1); salt=base64.b64decode(salt_b); digest=base64.b64decode(digest_b); test=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,120000); return hmac.compare_digest(test,digest)
    except:return False
ADMIN_PERMISSION_LABELS = {
    "stats":"آمار و وضعیت", "countries":"مدیریت کشورها", "users":"مدیریت کاربران",
    "economy":"اقتصاد و دلار", "inventory":"پک و تجهیزات", "moderation":"اخطار و مسدودی",
    "broadcast":"پیام همگانی", "rewards":"کدهای جایزه", "purchases":"سفارش‌ها",
    "backup":"بکاپ و بازیابی", "bot":"خاموش/روشن ربات", "sanctions":"مدیریت تحریم‌ها"
}

def is_full_admin(uid,data): return str(uid) in ADMINS
def admin_account_exists(uid,data): return str(uid) in data.get("admin_accounts",{})
def admin_can(uid,data,perm="full"):
    if str(uid) in ADMINS: return True
    acc=data.get("admin_accounts",{}).get(str(uid),{})
    perms=acc.get("permissions",[]) if isinstance(acc,dict) else []
    return bool("full" in perms or perm in perms)
def new_admin_password():
    return f"ADM-{random.randint(100000,999999)}"

def admin_permission_for_callback(cb):
    if cb in {"ad_to_main_menu","ad_back_to_admin","ad_close"}: return None
    if cb in {"ad_stats","ad_system"}: return "stats"
    if cb=="ad_admins" or cb.startswith(("ad_admin_create","ad_admin_remove","ad_perm_","ad_reset_admin_pass")): return "admins"
    if cb in {"ad_countries","ad_change_owner","ad_reset_country","ad_give_country","ad_reset_damage"} or cb.startswith(("ad_view_c_","ad_country_","ad_chg_c_","ad_rst_c_","ad_give_c_")): return "countries"
    if cb in {"ad_users","ad_user_search","ad_give_bonus","ad_reset_user"}: return "users"
    if cb in {"ad_add_coins","ad_remove_coins","ad_economy","ad_trade_stats","ad_transfer_reset"}: return "economy"
    if cb in {"ad_add_pack","ad_add_eq","ad_remove_eq"}: return "inventory"
    if cb in {"ad_ban","ad_unban","ad_warn","ad_unwarn"}: return "moderation"
    if cb=="ad_broadcast": return "broadcast"
    if cb in {"ad_reward_code","ad_reward_list","ad_reward_delete"}: return "rewards"
    if cb in {"ad_purchases"} or cb.startswith(("ad_pr_ok_","ad_pr_no_")): return "purchases"
    if cb in {"ad_backup","ad_restore"}: return "backup"
    if cb == "ad_sanctions" or cb == "ad_san_add" or cb.startswith(("ad_san_", "ad_san_type_", "ad_san_duration_")): return "sanctions"
    if cb in {"ad_bot_off","ad_bot_on"}: return "bot"
    if cb=="ad_promo": return "inventory"
    return None

def get_admin_permissions_keyboard(target,permissions):
    b=ChatKeypadBuilder()
    for key,label in ADMIN_PERMISSION_LABELS.items():
        mark="✅" if key in permissions else "▫️"
        b.row(b.button(id=f"ad_perm_toggle_{key}",text=f"{mark} {label}"))
    b.row(b.button(id="ad_perm_done",text="💾 ثبت دسترسی‌ها"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def create_purchase_request(data, uid, kind, **details):
    requests=data.setdefault("purchase_requests",[])
    rid=f"P{int(time.time()*1000)%100000000:08d}"
    while any(str(r.get("id"))==rid for r in requests):
        rid=f"P{random.randint(10000000,99999999)}"
    record={"id":rid,"uid":str(uid),"type":kind,"status":"pending","created_at":datetime.now().isoformat(),**details}
    requests.append(record); save_data(data)
    return record

def get_purchase_requests_keyboard(data):
    b=ChatKeypadBuilder()
    pending=[r for r in data.get("purchase_requests",[]) if r.get("status")=="pending"][-12:]
    for r in pending:
        label={"pack":"📦","equipment":"🧰","coins":"💵","country_restore":"♻️"}.get(r.get("type"),"🧾")
        title=str(r.get("item") or r.get("equipment") or r.get("type"))[:18]
        b.row(b.button(id=f"ad_pr_ok_{r.get('id')}",text=f"✅ {label} {title}"),
              b.button(id=f"ad_pr_no_{r.get('id')}",text=f"❌ رد {str(r.get('id'))[-4:]}"))
    b.row(b.button(id="ad_back_to_admin",text="👑 پنل ادمین"))
    return b.build(resize_keyboard=True,on_time_keyboard=True)

def apply_purchase_request(data,countries,request):
    uid=str(request.get("uid","")); kind=request.get("type")
    if uid not in data.get("users",{}): return False,"کاربر دیگر در داده‌ها وجود ندارد."
    if kind=="pack":
        name=request.get("item")
        if name not in PACKS: return False,"پک در نسخه فعلی پیدا نشد."
        embargoed_items = sorted(set(PACKS[name][3]) & SANCTIONED_EQUIPMENT)
        if embargoed_items and active_sanctions(data, uid, "equipment"):
            return False, "خرید این پک به‌دلیل تحریم تجهیزات ممکن نیست. اقلام تحریم‌شده: " + "، ".join(embargoed_items[:8])
        data.setdefault("user_packs",{}).setdefault(uid,[])
        data.setdefault("user_eq",{}).setdefault(uid,{})
        if name in data["user_packs"][uid]: return False,"این پک قبلاً به کاربر داده شده است."
        data["user_packs"][uid].append(name)
        for eq_name,amount in PACKS[name][3].items():
            if eq_name in EQUIP:
                data["user_eq"][uid][eq_name]=int(data["user_eq"][uid].get(eq_name,0))+int(amount)
        return True,f"پک «{name}» و تجهیزات آن اعمال شد."
    if kind=="equipment":
        name=normalize_equipment_name(request.get("item",""))
        amount=int(request.get("amount",0))
        if name not in EQUIP or amount<=0: return False,"تجهیز یا تعداد درخواست معتبر نیست."
        if equipment_is_embargoed(data, uid, name): return False, f"خرید {name} به‌دلیل تحریم تجهیزات ممنوع است."
        addeq(data,uid,name,amount)
        return True,f"{name} × {fn(amount)} به موجودی اضافه شد."
    if kind=="coins":
        amount=int(request.get("amount",0))
        if amount<=0 or amount>100000000: return False,"مقدار دلار نامعتبر است."
        data["users"][uid]["coins"]=get_coins(data,uid)+amount
        return True,f"{fn(amount)} دلار به حساب کاربر اضافه شد."
    if kind=="country_restore":
        snap=data.get("destroyed_country_snapshots",{}).get(uid)
        if not snap: return False,"اطلاعات کشور نابودشده برای بازیابی موجود نیست."
        code=snap.get("code")
        if code not in countries or countries[code].get("owner"): return False,"کشور قبلی در دسترس نیست؛ ابتدا یک کشور آزاد کنید."
        countries[code]=dict(snap.get("country",{}))
        countries[code]["owner"]=uid
        countries[code]["damage_taken"]=0
        data["users"][uid]["has_country"]=True
        data.setdefault("user_eq",{})[uid]=dict(snap.get("equipment",{}))
        data.setdefault("user_packs",{})[uid]=list(snap.get("packs",[]))
        data["destroyed_country_snapshots"].pop(uid,None)
        save_countries(countries)
        return True,f"کشور {countries[code].get('name',code)} با تجهیزات قبلی بازیابی شد."
    return False,"نوع درخواست ناشناخته است."

# ---------- bot instance ----------
bot = Robot(token=BOT_TOKEN)
user_states={}
admin_session={}
_GAME_STATE_LOCK = asyncio.Lock()

def _extract_button_id(msg):
    """Read button IDs across Rubka Message/InlineMessage payload variants."""
    def _read(obj):
        if obj is None:
            return None
        if isinstance(obj, dict):
            for key in ("button_id", "buttonId", "id", "data"):
                value = obj.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
            for key in ("aux_data", "aux", "button", "callback_data", "query"):
                value = _read(obj.get(key))
                if value:
                    return value
            return None
        for key in ("button_id", "buttonId", "id", "data"):
            value = getattr(obj, key, None)
            if isinstance(value, str) and value.strip():
                return value.strip()
        for key in ("aux_data", "aux", "button", "callback_data", "query"):
            value = _read(getattr(obj, key, None))
            if value:
                return value
        return None

    for candidate in (getattr(msg, "aux_data", None), getattr(msg, "raw_data", None),
                      getattr(msg, "data", None), getattr(msg, "raw", None)):
        value = _read(candidate)
        if value:
            return value
    return None


_MAIN_BUTTON_TEXT_IDS = {
    "🌍 کشورگیری":"buy_country", "⚔️ حمله":"attack", "👤 پروفایل":"my_info",
    "🛒 فروشگاه":"equipment_shop", "🎯 خرید تجهیزات":"buy_single", "📨 بیانیه":"send_message",
    "🏆 رتبه‌بندی":"top_owners", "🤖 مشاور هوش مصنوعی":"ai_advisor",
    "🎁 پاداش روزانه":"daily_reward", "🏛 مردم و مالیات":"people_economy",
    "📈 بورس جهانی":"stock_exchange", "🤝 اتحادها":"alliance_menu",
    "📜 گزارش جنگ":"battle_report", "🎁 کد جایزه":"redeem_code",
    "💵 انتقال دلار":"transfer_coins", "📊 سقف انتقال":"transfer_status",
    "📜 قوانین":"rules", "⚠️ اخطارهای من":"my_warnings",
    "🕊️ میز مذاکره":"negotiation_menu", "🚫 تحریم کشورها":"sanctions",
    "♻️ درخواست برگشت کشور":"restore_country_request", "🚪 خروج از کشور":"leave_country",
    "🏠 بازگشت":"back_to_menu", "🏠 خانه":"back_to_menu",
    "🔙 بازگشت":"back_to_menu", "❌ لغو":"cancel"
}


async def _handler_body(bot_instance:Robot,msg:Message):
    global user_states,admin_session
    try:
        cid=getattr(msg, "chat_id", None)
        if cid is None:
            raw = getattr(msg, "raw_data", None) or {}
            if isinstance(raw, dict):
                cid = raw.get("chat_id") or raw.get("user_id") or raw.get("sender_id")
        if cid is None:
            logger.error("Button/message update has no chat_id: %r", getattr(msg, "raw_data", None))
            return
        raw_text = getattr(msg, "text", None)
        if not raw_text:
            raw = getattr(msg, "raw_data", None) or {}
            if isinstance(raw, dict):
                raw_text = raw.get("text") or raw.get("button_text") or raw.get("button")
        text=str(raw_text or "").strip()
        cb=_extract_button_id(msg)
    except Exception as e:
        logger.exception("Error in handler initial block: %s", e)
        return

    try:
        uid=str(cid)
        # Rubika may expose the sender separately from chat_id. Resolve both so
        # an authorized administrator is still recognized in a private chat.
        sender_id = str(
            getattr(msg, "sender_id", None)
            or getattr(msg, "user_id", None)
            or getattr(getattr(msg, "author", None), "user_id", None)
            or getattr(getattr(msg, "author", None), "id", None)
            or cid
        )
        bs, data = await asyncio.gather(
            asyncio.to_thread(load_bot_status),
            asyncio.to_thread(load_data)
        )
        ensure_extra_data(data)
        # Market prices are updated only when their interval expires.
        await asyncio.to_thread(stock_market_tick, data)
        admin_id = str(cid) if str(cid) in ADMINS or str(cid) in data.get("admin_accounts", {}) else sender_id
        is_admin = (
            str(cid) in ADMINS or sender_id in ADMINS
            or (str(cid) in data.get("admin_accounts",{}) and bool(data["admin_accounts"][str(cid)].get("permissions")))
            or (sender_id in data.get("admin_accounts",{}) and bool(data["admin_accounts"][sender_id].get("permissions")))
        )
        if not bs.get("online",True) and not is_admin:
            if text=="/start" or cb: await bot_instance.send_message(cid,"😴 ربات در حال استراحت است.")
            return
        # Re-check delegated-admin permissions on every message, including multi-step forms.
        pending_state = user_states.get(cid,{})
        if admin_id not in ADMINS and pending_state:
            state_permissions = {
                "wait_change_owner_uid":"countries", "confirm_reset":"countries",
                "reset_transfer":"economy", "reward_code":"rewards", "delete_reward":"rewards",
                "reset_admin_pass":"admins", "new_admin_details":"admins",
                "editing_admin_permissions":"admins", "remove_admin":"admins",
                "bonus_user":"users", "admin_search":"users", "broadcast":"broadcast",
                "add_coins":"economy", "remove_coins":"economy",
                "add_pack":"inventory", "add_eq":"inventory", "remove_eq":"inventory",
                "admin_warn":"moderation", "admin_unwarn":"moderation", "ban":"moderation",
                "unban":"moderation", "admin_reset_user":"users",
                "admin_give_country":"countries", "waiting_restore_file":"backup",
                "admin_sanction_wait_target":"sanctions", "admin_sanction_target_uid":"sanctions",
                "admin_sanction_type":"sanctions"
            }
            needed = next((perm for key,perm in state_permissions.items() if pending_state.get(key)),None)
            if needed and not admin_can(admin_id,data,needed):
                user_states[cid]={}
                await bot_instance.send_message(cid,"⛔ دسترسی این عملیات برای حساب شما فعال نیست یا لغو شده است.",chat_keypad=get_main_menu())
                return
        countries, adata = await asyncio.gather(
            asyncio.to_thread(load_countries),
            asyncio.to_thread(load_alliance)
        )
        # Some Rubka releases deliver ChatKeypad taps as ordinary text rather than aux_data.
        # Resolve the visible label back to the same callback ID so existing game logic works.
        if not cb and text:
            cb = _MAIN_BUTTON_TEXT_IDS.get(text)
            if not cb:
                normalized = "".join(text.split())
                for code, info in countries.items():
                    flag = str(info.get("flag", ""))
                    if flag and normalized.startswith("".join(f"{flag} {('🟢' if info.get('owner') else '⚪')}{('🤖' if info.get('owner') == 'BOT_AI' else '')}".split())):
                        cb = f"country_{code}"
                        break
                    # Fallback for keyboards that return only the flag/status glyphs.
                    if flag and normalized.startswith("".join(flag.split())) and len(normalized) <= 8:
                        cb = f"country_{code}"
                        break
        if cb:
            logger.info("Button received: id=%s chat=%s", cb, cid)
        # Daily popularity/inflation sanctions are processed on the first bot activity each day.
        process_daily_sanction_effects(data, countries)
        if uid in data.get("banned_users",[]):
            await msg.reply("🚫 مسدود هستید."); return
        username=guser(msg)
        if uid not in data.get("users",{}):
            data["users"][uid]={"join_date":datetime.now().isoformat(),"coins":1000,"username":username or f"فرمانده{uid[:6]}","has_country":False,"daily_statements":{},"warnings":0,"warning_log":[]}
            save_data(data)
        data["users"][uid].setdefault("warnings",0); data["users"][uid].setdefault("warning_log",[])
        if username and data["users"][uid].get("username")!=username:
            data["users"][uid]["username"]=username; save_data(data)
        # Moderation: each detected insult = 1 warning.
        if text and not is_admin and contains_bad_word(text):
            await issue_warning(bot_instance, data, countries, uid, "توهین/فحاشی")
            return
        # مدیر هوشمند ایتالیا در زمان‌بند مستقل اجرا می‌شود تا کلیک دکمه‌ها منتظر پاسخ API نماند.

        # AI advisor: maximum five successful answers per player per calendar day.
        if cb=="ai_advisor":
            user_states[cid]={"wait_ai_question":True}
            used=data.setdefault("ai_daily_usage",{}).get(uid,{})
            today=date.today().isoformat()
            used_count=int(used.get("count",0)) if used.get("date")==today else 0
            await bot_instance.send_message(
                cid,
                f"🤖 مشاور هوش مصنوعی\n\nسؤالت را درباره اقتصاد، جمعیت، رضایت مردم، مالیات یا مدیریت کشور بفرست.\n📊 سهمیه امروز: {max(0, AI_DAILY_LIMIT-used_count)} از {AI_DAILY_LIMIT} پیام باقی مانده است.",
                chat_keypad=get_cancel()
            )
            return
        if user_states.get(cid,{}).get("wait_ai_question"):
            if text.strip() in {"لغو", "❌ لغو"} or cb=="cancel":
                user_states[cid]={}
                await bot_instance.send_message(cid,"درخواست مشاوره لغو شد.",chat_keypad=get_main_menu())
                return
            if not text.strip():
                await bot_instance.send_message(cid,"❌ لطفاً سؤال خود را به‌صورت متن بفرست.",chat_keypad=get_cancel())
                return
            today=date.today().isoformat()
            usage=data.setdefault("ai_daily_usage",{}).get(uid,{})
            used_count=int(usage.get("count",0)) if usage.get("date")==today else 0
            if used_count>=AI_DAILY_LIMIT:
                user_states[cid]={}
                await bot_instance.send_message(cid,"⏳ سهمیه امروز شما تمام شده است. فردا دوباره ۵ پیام در دسترس دارید.",chat_keypad=get_main_menu())
                return
            await bot_instance.send_message(cid,"🤖 دارم وضعیت کشورت را بررسی می‌کنم...")
            try:
                answer=await ask_gapgpt_advisor(data,countries,uid,text.strip()[:1200])
                data["ai_daily_usage"][uid]={"date":today,"count":used_count+1}
                save_data(data)
                user_states[cid]={}
                await bot_instance.send_message(cid,f"🤖 مشاور هوش مصنوعی\n\n{answer}\n\n📊 پیام مصرف‌شده امروز: {used_count+1}/{AI_DAILY_LIMIT}",chat_keypad=get_main_menu())
            except Exception as exc:
                logger.exception("GapGPT advisor request failed: %s",exc)
                user_states[cid]={}
                await bot_instance.send_message(cid,"❌ ارتباط با هوش مصنوعی برقرار نشد؛ سهمیه‌ات کم نشد. کمی بعد دوباره امتحان کن.\n\nجزئیات خطا در فایل bot_errors.log ثبت شد.",chat_keypad=get_main_menu())
            return

        # Stock exchange: market view, investing, selling, portfolio and AI advisor.
        if cb in {"stock_exchange", "stock_market"}:
            await bot_instance.send_message(cid, stock_market_text(data), chat_keypad=get_stock_menu())
            return
        if cb == "stock_portfolio":
            await bot_instance.send_message(cid, stock_portfolio_text(data, uid), chat_keypad=get_stock_menu())
            return
        if cb in {"stock_buy", "stock_sell"}:
            state_key = "stock_buy" if cb == "stock_buy" else "stock_sell"
            user_states[cid] = {state_key: True}
            if state_key == "stock_buy":
                prompt = ("🟢 سرمایه‌گذاری در بورس\n\n" + stock_market_text(data) +
                          "\n\nفرمت: نام سهم و مبلغ دلار را با فاصله بفرستید.\nمثال: فناوری 5000")
            else:
                prompt = ("🔴 فروش سهم\n\nفرمت: نام سهم و تعداد سهم را با فاصله بفرستید.\nمثال: فناوری همه")
            await bot_instance.send_message(cid, prompt, chat_keypad=get_cancel())
            return
        if user_states.get(cid, {}).get("stock_buy"):
            if text in {"لغو", "❌ لغو"} or cb == "cancel":
                user_states[cid] = {}
                await bot_instance.send_message(cid, "عملیات لغو شد.", chat_keypad=get_stock_menu())
                return
            try:
                name, amount = text.strip().split(maxsplit=1)
                ok, result = stock_buy(data, uid, name, amount)
            except ValueError:
                ok, result = False, "❌ نمونه صحیح: فناوری 5000"
            user_states[cid] = {}
            await bot_instance.send_message(cid, result, chat_keypad=get_stock_menu())
            return
        if user_states.get(cid, {}).get("stock_sell"):
            if text in {"لغو", "❌ لغو"} or cb == "cancel":
                user_states[cid] = {}
                await bot_instance.send_message(cid, "عملیات لغو شد.", chat_keypad=get_stock_menu())
                return
            try:
                name, quantity = text.strip().split(maxsplit=1)
                ok, result = stock_sell(data, uid, name, quantity)
            except ValueError:
                ok, result = False, "❌ نمونه صحیح: فناوری همه"
            user_states[cid] = {}
            await bot_instance.send_message(cid, result, chat_keypad=get_stock_menu())
            return
        if cb == "stock_ai":
            user_states[cid] = {"wait_stock_ai_question": True}
            usage = data.setdefault("stock_ai_daily_usage", {}).get(uid, {})
            today = date.today().isoformat()
            used_count = int(usage.get("count", 0)) if usage.get("date") == today else 0
            await bot_instance.send_message(
                cid,
                f"🤖 مشاور هوشمند بورس\n\nسؤالت را درباره روند سهم‌ها و وضعیت سبدت بفرست.\n📊 سهمیه امروز: {max(0, AI_DAILY_LIMIT-used_count)} از {AI_DAILY_LIMIT} پیام باقی مانده است.\n\n⚠️ قیمت‌ها هر ساعت تصادفی تغییر می‌کنند؛ پیش‌بینی قطعی ممکن نیست.",
                chat_keypad=get_cancel()
            )
            return
        if user_states.get(cid, {}).get("wait_stock_ai_question"):
            if text in {"لغو", "❌ لغو"} or cb == "cancel":
                user_states[cid] = {}
                await bot_instance.send_message(cid, "درخواست مشاوره بورس لغو شد.", chat_keypad=get_stock_menu())
                return
            if not text:
                await bot_instance.send_message(cid, "❌ لطفاً سؤال خود را به‌صورت متن بفرست.", chat_keypad=get_cancel())
                return
            today = date.today().isoformat()
            usage = data.setdefault("stock_ai_daily_usage", {}).get(uid, {})
            used_count = int(usage.get("count", 0)) if usage.get("date") == today else 0
            if used_count >= AI_DAILY_LIMIT:
                user_states[cid] = {}
                await bot_instance.send_message(cid, "⏳ سهمیه مشاور بورس امروز تمام شده است. فردا دوباره ۵ پیام در دسترس دارید.", chat_keypad=get_stock_menu())
                return
            await bot_instance.send_message(cid, "🤖 دارم قیمت‌ها و روند اخیر بورس را بررسی می‌کنم...")
            try:
                answer = await ask_gapgpt_stock_advisor(data, uid, text[:1200])
                data["stock_ai_daily_usage"][uid] = {"date": today, "count": used_count + 1}
                save_data(data)
                user_states[cid] = {}
                await bot_instance.send_message(cid, f"🤖 تحلیل‌گر بورس\n\n{answer}\n\n📊 پیام مصرف‌شده امروز: {used_count+1}/{AI_DAILY_LIMIT}", chat_keypad=get_stock_menu())
            except Exception as exc:
                logger.exception("GapGPT stock advisor request failed: %s", exc)
                user_states[cid] = {}
                await bot_instance.send_message(cid, "❌ ارتباط با هوش مصنوعی برقرار نشد؛ سهمیه‌ات کم نشد. کمی بعد دوباره امتحان کن.", chat_keypad=get_stock_menu())
            return

        # admin states
        if user_states.get(cid,{}).get("wait_change_owner_uid"):
            new_owner_uid=text.strip()
            country_code=user_states[cid]["country_code"]
            await admin_change_owner(bot_instance,cid,data,countries,country_code,new_owner_uid)
            user_states[cid]={}; return
        if user_states.get(cid,{}).get("confirm_reset"):
            if text.strip().lower()=="بله":
                country_code=user_states[cid]["country_code"]
                await admin_reset_country(bot_instance,cid,data,countries,country_code)
            else:
                await bot_instance.send_message(cid,"❌ عملیات لغو شد.")
            user_states[cid]={}; return

        # alliance creation / chat states
        if user_states.get(cid,{}).get("creating_alliance"):
            new_name=text.strip()
            if not new_name: await bot_instance.send_message(cid,"❌ نام نامعتبر!"); user_states[cid]={}; return
            if new_name in adata["alliances"]: await bot_instance.send_message(cid,"❌ این نام قبلاً استفاده شده!"); user_states[cid]={}; return
            success,msg=remc(data,uid,5000)
            if not success: await bot_instance.send_message(cid,f"❌ {msg}"); user_states[cid]={}; return
            adata["alliances"][new_name]={"leader":uid,"members":[uid],"created":datetime.now().isoformat()}
            adata["user_alliance"][uid]=new_name
            save_alliance(adata); save_data(data)
            await bot_instance.send_message(cid,f"✅ اتحاد {new_name} ایجاد شد!",chat_keypad=get_main_menu())
            user_states[cid]={}; return
        if user_states.get(cid,{}).get("alliance_chat"):
            name,_=get_al(adata,uid)
            if not name: await bot_instance.send_message(cid,"❌ خطا!"); user_states[cid]={}; return
            sender=data["users"][uid].get("username",uid[:10])
            msg_text=f"💬 [{name}] {sender}:\n{text}"
            for m in adata["alliances"][name]["members"]:
                try: await bot_instance.send_message(m,msg_text)
                except: pass
            await bot_instance.send_message(cid,"✅ پیام ارسال شد.")
            user_states[cid]={}; return

        # Authorization and active panel are separate: an admin can play as a normal user.
        # Enter the admin-only dispatcher only after explicitly opening the admin panel.
        in_admin = bool(admin_session.get(cid, False))

        if text=="/start":
            user_states[cid]={}
            await bot_instance.send_message(cid,f"{mh('🌍 World War AM')}\n\n🆔 {gid(msg,uid)}\n🔑 شناسه: {st(uid,'m')}\n💵 دلار: {fn(get_coins(data,uid))}",chat_keypad=get_main_menu())
            return
        if text=="/admin":
            user_states[cid]={"wait_pass":True}; await bot_instance.send_message(cid,"🔐 رمز پنل ادمین:"); return
        if user_states.get(cid,{}).get("wait_pass"):
            ok=(admin_id in ADMINS and text==ADMIN_PASSWORD)
            acc=data.get("admin_accounts",{}).get(admin_id)
            if acc and acc.get("permissions"): ok=ok or _verify_admin_password(text,acc.get("password_hash",""))
            if ok:
                admin_session[cid]=True; user_states[cid]={}; await bot_instance.send_message(cid,"✅ ورود موفق به پنل مدیریت",chat_keypad=get_admin_panel(bs,data,admin_id))
            else:user_states[cid]={}; await bot_instance.send_message(cid,"❌ رمز اشتباه!")
            return

        if cb=="back_to_menu":
            user_states[cid]={}
            await bot_instance.send_message(cid,"🏠 منوی اصلی:",chat_keypad=get_main_menu()); return
        if cb=="cancel":
            user_states[cid]={}
            await bot_instance.send_message(cid,"❌ لغو شد.",chat_keypad=get_admin_panel(bs,data,admin_id) if in_admin else get_main_menu()); return

        # Player sanctions: visible to everyone, available only to top 10 on the live ranking.
        if cb == "sanctions":
            rank = sanction_rank(data, countries, uid)
            if rank is None:
                return await bot_instance.send_message(cid, "❌ برای ثبت تحریم باید مالک یک کشور باشید.", chat_keypad=get_main_menu())
            if rank > 10:
                return await bot_instance.send_message(cid, f"🔒 ثبت تحریم فقط برای ۱۰ رتبه اول فعال است.\n🏆 رتبه فعلی شما: {rank}", chat_keypad=get_main_menu())
            description = "\n".join(
                f"{meta['emoji']} {meta['name']}: {meta['description']}"
                for meta in SANCTION_TYPES.values()
            )
            menu_text = (
                f"🚫 مرکز تحریم‌ها\n🏆 رتبه شما: {rank} از ۱۰\n\n"
                f"{format_sanction_active_text(data, uid)}\n\n"
                f"انواع تحریم:\n{description}\n\n"
                "نوع تحریم را انتخاب کنید؛ سپس شناسه بازیکن هدف و مدت را مشخص کنید."
            )
            await bot_instance.send_message(cid, menu_text, chat_keypad=get_sanction_type_keyboard())
            return
        if cb and cb.startswith("san_type_"):
            rank = sanction_rank(data, countries, uid)
            if rank is None or rank > 10:
                user_states[cid] = {}
                return await bot_instance.send_message(cid, "🔒 فقط ۱۰ رتبه اول اجازه ثبت تحریم دارند.", chat_keypad=get_main_menu())
            sanction_type = cb.replace("san_type_", "", 1)
            if sanction_type not in SANCTION_TYPES:
                return await bot_instance.send_message(cid, "❌ نوع تحریم نامعتبر است.", chat_keypad=get_main_menu())
            user_states[cid] = {"sanction_wait_target": True, "sanction_type": sanction_type}
            await bot_instance.send_message(cid, "🆔 شناسه بازیکن هدف را بفرستید.\nمی‌توانید کد کشور را هم وارد کنید.", chat_keypad=get_cancel())
            return
        if user_states.get(cid, {}).get("sanction_wait_target"):
            target_uid, target_code, target_info = find_player_country(countries, text)
            if not target_uid:
                await bot_instance.send_message(cid, "❌ بازیکن یا کشورِ دارای مالک پیدا نشد. شناسه دقیق بازیکن یا کد کشور را بفرستید.", chat_keypad=get_cancel())
                return
            if target_uid == uid:
                user_states[cid] = {}
                return await bot_instance.send_message(cid, "❌ نمی‌توانید کشور خودتان را تحریم کنید.", chat_keypad=get_main_menu())
            sanction_type = user_states[cid].get("sanction_type")
            user_states[cid] = {"sanction_target_uid": target_uid, "sanction_target_code": target_code, "sanction_type": sanction_type}
            meta = SANCTION_TYPES.get(sanction_type, {})
            await bot_instance.send_message(
                cid,
                f"🎯 هدف: {target_info.get('flag','🌍')} {target_info.get('name',target_code)}\n"
                f"{meta.get('emoji','🚫')} {meta.get('name','تحریم')}\n\nمدت تحریم را انتخاب کنید:",
                chat_keypad=get_sanction_duration_keyboard()
            )
            return
        if cb and cb.startswith("san_duration_"):
            state = user_states.get(cid, {})
            target_uid = state.get("sanction_target_uid")
            target_code = state.get("sanction_target_code")
            sanction_type = state.get("sanction_type")
            if not target_uid or not target_code or not sanction_type:
                user_states[cid] = {}
                return await bot_instance.send_message(cid, "⚠️ نشست تحریم منقضی شده است؛ دوباره از منوی تحریم شروع کنید.", chat_keypad=get_main_menu())
            try:
                hours = int(cb.replace("san_duration_", "", 1))
            except (TypeError, ValueError):
                return await bot_instance.send_message(cid, "❌ مدت تحریم نامعتبر است.", chat_keypad=get_main_menu())
            rank = sanction_rank(data, countries, uid)
            if rank is None or rank > 10:
                user_states[cid] = {}
                return await bot_instance.send_message(cid, "🔒 رتبه شما دیگر در ۱۰ رتبه اول نیست؛ تحریم ثبت نشد.", chat_keypad=get_main_menu())
            my_code, _ = country_for_owner(countries, uid)
            ok, result = create_sanction(data, countries, uid, my_code, target_uid, target_code, sanction_type, hours, charge=True)
            user_states[cid] = {}
            if not ok:
                return await bot_instance.send_message(cid, f"❌ تحریم ثبت نشد: {result}", chat_keypad=get_main_menu())
            meta = SANCTION_TYPES[sanction_type]
            end_text = result["until"][:16].replace("T", " ")
            try:
                await bot_instance.send_message(
                    target_uid,
                    f"🚫 کشور شما تحت {meta['name']} قرار گرفت.\n"
                    f"صادرکننده: {countries[my_code]['flag']} {countries[my_code]['name'] if my_code else 'مدیر بازی'}\n"
                    f"مدت: {hours} ساعت\n⏳ پایان: {end_text}"
                )
            except Exception as exc:
                logger.warning("Sanction target notification failed for %s: %s", target_uid, exc)
            await bot_instance.send_message(
                cid,
                f"✅ تحریم ثبت شد!\n🎯 هدف: {countries[target_code]['flag']} {countries[target_code]['name']}\n"
                f"{meta['emoji']} {meta['name']}\n⏳ مدت: {hours} ساعت\n"
                f"💵 هزینه: {fn(result['price'])} دلار\n💰 موجودی باقی‌مانده: {fn(get_coins(data, uid))}",
                chat_keypad=get_main_menu()
            )
            return

        # Keep the admin panel isolated: only admin-panel callbacks are handled
        # here. Main-game buttons (buy_country, attack, profile, etc.) must fall
        # through to the normal player menu even when the sender is an admin.
        if in_admin and (not cb or str(cb).startswith("ad_")):
            if admin_id not in ADMINS and not data.get("admin_accounts",{}).get(admin_id,{}).get("permissions"):
                admin_session[cid]=False; user_states[cid]={}
                await bot_instance.send_message(cid,"⛔ دسترسی مدیریتی این حساب لغو شده است.",chat_keypad=get_main_menu()); return
            if cb and cb.startswith("ad_"):
                required = admin_permission_for_callback(cb)
                if required == "admins" and not is_full_admin(admin_id,data):
                    await bot_instance.send_message(cid,"🛡️ فقط مدیر اصلی به مدیریت مدیران دسترسی دارد.",chat_keypad=get_admin_panel(bs,data,admin_id)); return
                if required and not admin_can(admin_id,data,required):
                    await bot_instance.send_message(cid,"⛔ دسترسی این بخش برای حساب شما فعال نشده است.",chat_keypad=get_admin_panel(bs,data,admin_id)); return
            if cb == "ad_sanctions":
                cleanup_expired_sanctions(data)
                active = active_sanctions(data)
                lines = ["🚫 مدیریت تحریم‌ها", "", f"تحریم‌های فعال: {len(active)}"]
                for record in active[-12:]:
                    code = record.get("target_country", "")
                    meta = SANCTION_TYPES.get(record.get("type"), {"name": "تحریم"})
                    end_text = str(record.get("until", ""))[:16].replace("T", " ")
                    lines.append(f"• {countries.get(code, {}).get('name', code)} | {meta['name']} | پایان: {end_text}")
                await bot_instance.send_message(cid, "\n".join(lines), chat_keypad=get_admin_sanctions_keyboard(data, countries))
                return
            if cb == "ad_san_add":
                user_states[cid] = {"admin_sanction_wait_target": True}
                await bot_instance.send_message(cid, "🆔 شناسه بازیکن هدف یا کد کشور را برای تحریم مدیریتی بفرستید:", chat_keypad=get_admin_back_cancel())
                return
            if user_states.get(cid, {}).get("admin_sanction_wait_target"):
                target_uid, target_code, target_info = find_player_country(countries, text)
                if not target_uid:
                    await bot_instance.send_message(cid, "❌ بازیکن/کشور دارای مالک پیدا نشد. دوباره شناسه یا کد کشور را بفرستید.", chat_keypad=get_admin_back_cancel())
                    return
                user_states[cid] = {"admin_sanction_target_uid": target_uid, "admin_sanction_target_code": target_code}
                await bot_instance.send_message(cid, f"🎯 هدف: {target_info.get('flag','🌍')} {target_info.get('name',target_code)}\nنوع تحریم مدیریتی را انتخاب کنید:", chat_keypad=get_sanction_type_keyboard(prefix="ad_san_type_"))
                return
            if cb and cb.startswith("ad_san_type_"):
                sanction_type = cb.replace("ad_san_type_", "", 1)
                state = user_states.get(cid, {})
                if sanction_type not in SANCTION_TYPES or not state.get("admin_sanction_target_uid"):
                    return await bot_instance.send_message(cid, "❌ ابتدا هدف را مشخص کنید.", chat_keypad=get_admin_back())
                state["admin_sanction_type"] = sanction_type
                user_states[cid] = state
                await bot_instance.send_message(cid, f"{SANCTION_TYPES[sanction_type]['name']}\nمدت تحریم مدیریتی را انتخاب کنید:", chat_keypad=get_sanction_duration_keyboard(prefix="ad_san_duration_", show_price=False))
                return
            if cb and cb.startswith("ad_san_duration_"):
                state = user_states.get(cid, {})
                try:
                    hours = int(cb.replace("ad_san_duration_", "", 1))
                except (TypeError, ValueError):
                    return await bot_instance.send_message(cid, "❌ مدت نامعتبر است.", chat_keypad=get_admin_back())
                target_uid = state.get("admin_sanction_target_uid")
                target_code = state.get("admin_sanction_target_code")
                sanction_type = state.get("admin_sanction_type")
                if not target_uid or not target_code or not sanction_type:
                    user_states[cid] = {}
                    return await bot_instance.send_message(cid, "⚠️ نشست ثبت تحریم منقضی شده است.", chat_keypad=get_admin_back())
                issuer_country, _ = country_for_owner(countries, uid)
                ok, result = create_sanction(data, countries, uid, issuer_country, target_uid, target_code, sanction_type, hours, charge=False)
                user_states[cid] = {}
                if not ok:
                    return await bot_instance.send_message(cid, f"❌ تحریم مدیریتی ثبت نشد: {result}", chat_keypad=get_admin_sanctions_keyboard(data, countries))
                meta = SANCTION_TYPES[sanction_type]
                try:
                    await bot_instance.send_message(target_uid, f"🚫 مدیریت بازی کشور شما را تحت {meta['name']} قرار داد.\n⏳ مدت: {hours} ساعت\nپایان: {result['until'][:16].replace('T', ' ')}")
                except Exception as exc:
                    logger.warning("Admin sanction notification failed for %s: %s", target_uid, exc)
                await bot_instance.send_message(cid, f"✅ تحریم مدیریتی ثبت شد: {meta['name']} | {hours} ساعت", chat_keypad=get_admin_sanctions_keyboard(data, countries))
                return
            if cb and cb.startswith("ad_san_remove_"):
                sanction_id = cb.replace("ad_san_remove_", "", 1)
                record = next((x for x in data.get("sanctions", []) if isinstance(x, dict) and str(x.get("id")) == sanction_id and x.get("status", "active") == "active"), None)
                if not record:
                    return await bot_instance.send_message(cid, "⚠️ تحریم فعال پیدا نشد یا قبلاً برداشته شده است.", chat_keypad=get_admin_sanctions_keyboard(data, countries))
                record["status"] = "cancelled"
                record["cancelled_at"] = datetime.now().isoformat()
                record["cancelled_by"] = uid
                save_data(data)
                try:
                    await bot_instance.send_message(record.get("target_uid"), f"✅ تحریم {SANCTION_TYPES.get(record.get('type'), {}).get('name', 'شما')} توسط مدیریت بازی برداشته شد.")
                except Exception as exc:
                    logger.warning("Sanction removal notification failed: %s", exc)
                await bot_instance.send_message(cid, "✅ تحریم برداشته شد.", chat_keypad=get_admin_sanctions_keyboard(data, countries))
                return

            if cb=="ad_to_main_menu": admin_session[cid]=False; await bot_instance.send_message(cid,"🏠 منوی اصلی:",chat_keypad=get_main_menu()); return
            if cb=="ad_back_to_admin": await bot_instance.send_message(cid,"🔙 پنل مدیریت:",chat_keypad=get_admin_panel(bs,data,admin_id)); return
            if cb=="ad_close": admin_session[cid]=False; await bot_instance.send_message(cid,"🔒 پنل بسته شد.",chat_keypad=get_main_menu()); return
            if cb=="ad_bot_off": bs["online"]=False; save_bot_status(bs); await bot_instance.send_message(cid,"🔴 ربات خاموش شد.",chat_keypad=get_admin_panel(bs,data,admin_id)); return
            if cb=="ad_bot_on": bs["online"]=True; save_bot_status(bs); await bot_instance.send_message(cid,"🟢 ربات روشن شد.",chat_keypad=get_admin_panel(bs,data,admin_id)); return
            if cb=="ad_stats":
                users=len(data["users"]); banned=len(data.get("banned_users",[]))
                total_coins=sum(u.get("coins",0) for u in data["users"].values())
                taken=sum(1 for c in countries.values() if c.get("owner"))
                stats=f"📊 آمار\n👥 کاربران: {users}\n🚫 مسدود: {banned}\n💵 مجموع دلار: {fn(total_coins)}\n🌍 کشورها: {len(countries)} (تصرف‌شده: {taken})"
                await bot_instance.send_message(cid,stats,chat_keypad=get_admin_back()); return
            if cb=="ad_countries":
                await bot_instance.send_message(cid,"🌍 مدیریت کشورها\nیک کشور را انتخاب کنید:",chat_keypad=get_admin_country_kb(countries,"ad_view_c_",0)); return
            if cb and cb.startswith("ad_view_c_page_"):
                page=int(cb.rsplit("_",1)[1]); await bot_instance.send_message(cid,"🌍 مدیریت کشورها:",chat_keypad=get_admin_country_kb(countries,"ad_view_c_",page)); return
            if cb and cb.startswith("ad_view_c_"):
                code=cb.replace("ad_view_c_",""); await bot_instance.send_message(cid,country_details(data,countries,code),chat_keypad=get_admin_country_detail_kb(code)); return
            if cb and cb.startswith("ad_country_reset_"):
                code=cb.replace("ad_country_reset_",""); await admin_reset_country(bot_instance,cid,data,countries,code); return
            if cb and cb.startswith("ad_country_owner_"):
                code=cb.replace("ad_country_owner_",""); user_states[cid]={"wait_change_owner_uid":True,"country_code":code}; await bot_instance.send_message(cid,"🆔 شناسه رئیس جدید:",chat_keypad=get_admin_back_cancel()); return
            if cb=="ad_reset_damage":
                for i in countries.values(): i["damage_taken"]=0
                save_countries(countries); await bot_instance.send_message(cid,"✅ خسارت تمام کشورها ریست شد.",chat_keypad=get_admin_back()); return
            if cb=="ad_transfer_reset":
                user_states[cid]={"reset_transfer":True}; await bot_instance.send_message(cid,"🆔 شناسه کاربر را بفرستید؛ برای همه بنویسید all",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("reset_transfer"):
                target=text.strip(); reset_transfer_limit(data,None if target.lower()=="all" else target); user_states[cid]={}; await bot_instance.send_message(cid,"✅ سقف انتقال ریست شد.",chat_keypad=get_admin_back()); return
            if cb=="ad_reward_code":
                user_states[cid]={"reward_code":True}; await bot_instance.send_message(cid,"🎟️ ساخت کد جایزه\nفرمت: کد دلار تعداداستفاده روز تجهیزات(اختیاری)\nمثال: GNG500 500 10 7 پهپاد:5,تانک:2",chat_keypad=get_admin_back_cancel()); return
            if cb=="ad_reward_list":
                codes=data.get("reward_codes",{}); lines=["🎟️ کدهای جایزه",""]
                for k,v in list(codes.items())[-30:]: lines.append(f"• `{k}` | 💵 {fn(v.get('coins',0))} | {v.get('used',0)}/{v.get('uses',1)}")
                await bot_instance.send_message(cid,"\n".join(lines) if len(lines)>2 else "🎟️ هنوز کدی ساخته نشده.",chat_keypad=get_admin_back()); return
            if cb=="ad_reward_delete":
                user_states[cid]={"delete_reward":True}; await bot_instance.send_message(cid,"🎟️ کد برای حذف:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("delete_reward"):
                code=text.strip().upper()
                if code in data.get("reward_codes",{}): data["reward_codes"].pop(code); data.get("reward_code_claims",{}).pop(code,None); save_data(data); await bot_instance.send_message(cid,"✅ کد حذف شد.")
                else: await bot_instance.send_message(cid,"❌ کد پیدا نشد.")
                user_states[cid]={}; return
            if user_states.get(cid,{}).get("reward_code"):
                try:
                    parts=text.strip().split(maxsplit=4); code=parts[0]; coins=int(parts[1]); uses=int(parts[2]); days=int(parts[3]) if len(parts)>3 else 0
                    reward_eq={}
                    if len(parts)>4 and parts[4]:
                        for chunk in parts[4].split(","):
                            en,ea=chunk.split(":",1); ea=int(ea); 
                            if en in EQUIP and ea>0: reward_eq[en]=ea
                    ok,res=create_reward_code(data,code,coins,reward_eq,uses,days); await bot_instance.send_message(cid,res if not ok else f"✅ کد ساخته شد: `{res}`\n💵 {fn(coins)} | 🔢 {uses} استفاده\n🧰 {', '.join(f'{k}×{v}' for k,v in reward_eq.items()) or 'بدون تجهیزات'}")
                except Exception: await bot_instance.send_message(cid,"❌ فرمت اشتباه است.")
                user_states[cid]={}; return
            if cb=="ad_admins":
                lines=["👑 مدیران بازی","",f"⭐ مدیران اصلی: {len(ADMINS)}"]
                for au,ai in data.get("admin_accounts",{}).items():
                    labels=[ADMIN_PERMISSION_LABELS.get(x,x) for x in ai.get("permissions",[])]
                    lines.append(f"• `{au}` | {ai.get('name','مدیر')}\n  دسترسی: {', '.join(labels) or 'بدون دسترسی'}")
                b=ChatKeypadBuilder(); b.row(b.button(id="ad_admin_create",text="➕ ساخت مدیر جدید"),b.button(id="ad_admin_remove",text="➖ حذف مدیر"))
                b.row(b.button(id="ad_reset_admin_pass",text="🔑 رمز جدید"),b.button(id="ad_back_to_admin",text="👑 ادمین"))
                await bot_instance.send_message(cid,"\n".join(lines),chat_keypad=b.build(resize_keyboard=True,on_time_keyboard=True)); return
            if cb=="ad_admin_create":
                if not is_full_admin(admin_id,data): return await bot_instance.send_message(cid,"⛔ فقط مدیر اصلی.")
                user_states[cid]={"new_admin_details":True}
                await bot_instance.send_message(cid,"➕ ساخت مدیر محدود\nفرمت: شناسه رمز نام مدیر\nمثال: 123456 Pass123 مدیر پشتیبانی",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("new_admin_details"):
                try:
                    target,password,name=text.strip().split(maxsplit=2)
                    if not target or not name or len(password)<6: raise ValueError
                    if target in ADMINS: raise ValueError
                    if target in data["admin_accounts"]: raise ValueError
                    data["admin_accounts"][target]={"name":name[:40],"password_hash":_hash_admin_password(password),"permissions":[],"created_at":datetime.now().isoformat(),"created_by":uid}
                    save_data(data); user_states[cid]={"editing_admin_permissions":target}
                    await bot_instance.send_message(cid,f"✅ حساب مدیر ساخته شد.\n🆔 {target}\nاکنون دسترسی‌های مجاز را انتخاب کنید:",chat_keypad=get_admin_permissions_keyboard(target,[])); return
                except Exception:
                    await bot_instance.send_message(cid,"❌ نمونه صحیح: 123456 Pass123 مدیر پشتیبانی (رمز حداقل ۶ نویسه)",chat_keypad=get_admin_back_cancel()); return
            if cb and cb.startswith("ad_perm_toggle_"):
                if not is_full_admin(admin_id,data): return await bot_instance.send_message(cid,"⛔ فقط مدیر اصلی.")
                target=user_states.get(cid,{}).get("editing_admin_permissions")
                perm=cb.replace("ad_perm_toggle_","")
                if not target or target not in data["admin_accounts"] or perm not in ADMIN_PERMISSION_LABELS:
                    return await bot_instance.send_message(cid,"❌ نشست تنظیم دسترسی معتبر نیست.",chat_keypad=get_admin_back())
                perms=data["admin_accounts"][target].setdefault("permissions",[])
                if perm in perms: perms.remove(perm)
                else: perms.append(perm)
                save_data(data)
                await bot_instance.send_message(cid,"🔐 دسترسی‌ها را انتخاب کنید:",chat_keypad=get_admin_permissions_keyboard(target,perms)); return
            if cb=="ad_perm_done":
                target=user_states.get(cid,{}).get("editing_admin_permissions")
                if not is_full_admin(admin_id,data) or not target or target not in data["admin_accounts"]:
                    return await bot_instance.send_message(cid,"❌ نشست تنظیم دسترسی معتبر نیست.",chat_keypad=get_admin_back())
                if not data["admin_accounts"][target].get("permissions"):
                    return await bot_instance.send_message(cid,"⚠️ حداقل یک دسترسی انتخاب کنید.",chat_keypad=get_admin_permissions_keyboard(target,[]))
                user_states[cid]={}
                await bot_instance.send_message(cid,f"✅ دسترسی‌های مدیر `{target}` ذخیره شد.",chat_keypad=get_admin_panel(bs,data,admin_id)); return
            if cb=="ad_admin_remove":
                if not is_full_admin(admin_id,data): return await bot_instance.send_message(cid,"⛔ فقط مدیر اصلی.")
                user_states[cid]={"remove_admin":True}
                await bot_instance.send_message(cid,"شناسه مدیر برای حذف را بفرستید:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("remove_admin"):
                target=text.strip()
                if target in data.get("admin_accounts",{}):
                    data["admin_accounts"].pop(target,None); admin_session.pop(target,None); save_data(data)
                    await bot_instance.send_message(cid,"✅ دسترسی مدیر حذف شد.",chat_keypad=get_admin_back())
                else: await bot_instance.send_message(cid,"❌ مدیر پیدا نشد.",chat_keypad=get_admin_back())
                user_states[cid]={}; return
            if cb=="ad_reset_admin_pass":
                if not is_full_admin(admin_id,data): return await bot_instance.send_message(cid,"🛡️ فقط مدیر اصلی می‌تواند رمز مدیر را تغییر دهد.")
                user_states[cid]={"reset_admin_pass":True}; await bot_instance.send_message(cid,"🆔 شناسه مدیر:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("reset_admin_pass"):
                target=text.strip()
                if target not in data.get("admin_accounts",{}): await bot_instance.send_message(cid,"❌ مدیر پیدا نشد.")
                else:
                    pwd=new_admin_password(); data["admin_accounts"][target]["password_hash"]=_hash_admin_password(pwd); save_data(data); await bot_instance.send_message(cid,f"✅ رمز جدید ساخته شد.\n🆔 `{target}`\n🔐 `{pwd}`")
                user_states[cid]={}; return
            if cb=="ad_users":
                txt="👥 کاربران:\n"
                for u,info in list(data["users"].items())[:20]:
                    sts="🚫" if u in data.get("banned_users",[]) else "✅"
                    txt+=f"\n{sts} `{u}` | {info.get('username','؟')} | 💵 {fn(get_coins(data,u))}"
                await bot_instance.send_message(cid,txt,chat_keypad=get_admin_back()); return
            if cb=="ad_promo":
                featured=max(PACKS.items(),key=lambda x:x[1][0])[0] if PACKS else ""
                await bot_instance.send_message(cid,f"📦 پیام تبلیغاتی آماده\n\n⭐ پیشنهاد فروشگاه\n🎁 {featured}\n💰 قیمت: {fn(PACKS[featured][0])} تومان\n✨ تجهیزات بیشتر = پیشرفت سریع‌تر در بازی\n📩 خرید: {ADMIN_USERNAME}",chat_keypad=get_admin_back()); return
            if cb=="ad_give_bonus":
                user_states[cid]={"bonus_user":True}; await bot_instance.send_message(cid,"🎁 فرمت: شناسه و مقدار دلار را با فاصله بفرستید.\nمثال: 123456789 500",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("bonus_user"):
                try:
                    target,amt=text.strip().split(maxsplit=1); amt=int(amt.strip())
                    if target not in data["users"] or amt<=0: raise ValueError
                    addc(data,target,amt); await bot_instance.send_message(cid,f"✅ {fn(amt)} دلار به کاربر داده شد.")
                except: await bot_instance.send_message(cid,"❌ فرمت اشتباه است.")
                user_states[cid]={}; return
            if cb=="ad_broadcast":
                user_states[cid]={"broadcast":True}
                await bot_instance.send_message(cid,"📣 پیام همگانی:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("broadcast"):
                if cb == "cancel" or text.strip() in {"لغو", "❌ لغو"}:
                    user_states[cid] = {}
                    await bot_instance.send_message(cid, "❌ ارسال همگانی لغو شد.", chat_keypad=get_admin_panel(bs,data,admin_id))
                    return
                if not text.strip():
                    await bot_instance.send_message(cid, "❌ متن پیام خالی است؛ متن پیام را بفرستید یا لغو کنید.", chat_keypad=get_admin_back_cancel())
                    return
                recipients = list(data.get("users", {}).keys())
                recipients.extend(ADMINS)
                recipients.extend(data.get("admin_accounts", {}).keys())
                payload = f"📣 {mh('پیام فرماندهی')}\n\n{text.strip()}"
                user_states[cid] = {}
                cnt = await send_many(bot_instance, recipients, payload)
                total = len(set(str(x) for x in recipients if x is not None))
                await bot_instance.send_message(cid, f"✅ پیام همگانی برای {cnt} نفر از {total} شناسه ارسال شد.", chat_keypad=get_admin_back())
                return
            if cb=="ad_add_coins":
                user_states[cid]={"add_coins":True}
                await bot_instance.send_message(cid,"💵 شناسه و مقدار:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("add_coins"):
                try:
                    parts=text.split(); target=parts[0]; amt=int(parts[1])
                    if amt<=0: await bot_instance.send_message(cid,"❌ مقدار باید مثبت باشد")
                    elif target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                    else: addc(data,target,amt); await bot_instance.send_message(cid,f"✅ {amt} دلار اضافه شد.")
                except: await bot_instance.send_message(cid,"❌ فرمت اشتباه")
                user_states[cid]={}; return
            if cb=="ad_remove_coins":
                user_states[cid]={"remove_coins":True}
                await bot_instance.send_message(cid,"💵 شناسه و مقدار:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("remove_coins"):
                try:
                    parts=text.split(); target=parts[0]; amt=int(parts[1])
                    ok,msg=remc(data,target,amt)
                    await bot_instance.send_message(cid,f"✅ {amt} دلار کم شد." if ok else f"❌ {msg}")
                except: await bot_instance.send_message(cid,"❌ فرمت اشتباه")
                user_states[cid]={}; return
            if cb=="ad_add_pack":
                user_states[cid]={"add_pack":True}
                await bot_instance.send_message(cid,f"🎁 شناسه و نام پک:\n{', '.join(PACKS.keys())}",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("add_pack"):
                try:
                    parts=text.split(" ",1); target=parts[0]; pack_name=parts[1]
                    if target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                    elif pack_name not in PACKS: await bot_instance.send_message(cid,"❌ پک نامعتبر!")
                    else:
                        if "user_packs" not in data: data["user_packs"]={}
                        if target not in data["user_packs"]: data["user_packs"][target]=[]
                        if pack_name in data["user_packs"][target]: await bot_instance.send_message(cid,"⚠️ کاربر این پک را دارد!")
                        else:
                            data.setdefault("user_packs", {}).setdefault(target, [])
                            data.setdefault("user_eq", {}).setdefault(target, {})
                            data["user_packs"][target].append(pack_name)
                            # Grant every equipment item contained in the pack.
                            pack_items = PACKS[pack_name][3] if len(PACKS[pack_name]) > 3 else {}
                            for eq_name, amount in pack_items.items():
                                if eq_name in EQUIP:
                                    data["user_eq"][target][eq_name] = data["user_eq"][target].get(eq_name, 0) + int(amount)
                            save_data(data)
                            await bot_instance.send_message(cid,f"✅ پک {pack_name} اضافه شد.\n🧰 تجهیزات داخل پک هم به موجودی کاربر اضافه شدند.")
                except: await bot_instance.send_message(cid,"❌ فرمت اشتباه")
                user_states[cid]={}; return
            if cb=="ad_add_eq":
                user_states[cid]={"add_eq":True}
                await bot_instance.send_message(cid,"➕ شناسه، تجهیزات و تعداد:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("add_eq"):
                try:
                    parts=text.split()
                    target=parts[0]
                    count=int(parts[-1])
                    eq_name=" ".join(parts[1:-1]).strip()
                    if count<=0: await bot_instance.send_message(cid,"❌ تعداد باید مثبت باشد")
                    elif target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                    elif eq_name not in EQUIP: await bot_instance.send_message(cid,"❌ تجهیزات نامعتبر! نام تجهیز را دقیق وارد کنید.")
                    else: addeq(data,target,eq_name,count); await bot_instance.send_message(cid,f"✅ {count} {eq_name} اضافه شد.")
                except: await bot_instance.send_message(cid,"❌ فرمت اشتباه؛ نمونه: 123456789 هوش مصنوعی فرماندهی 1")
                user_states[cid]={}; return
            if cb=="ad_remove_eq":
                user_states[cid]={"remove_eq":True}
                await bot_instance.send_message(cid,"➖ شناسه، نام تجهیز و تعداد را با فاصله بفرستید.\nمثال: 12345 هوش مصنوعی فرماندهی 2",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("remove_eq"):
                try:
                    raw=text.strip()
                    parts=raw.split()
                    if len(parts)<3: raise ValueError("format")
                    target,count_raw=parts[0],parts[-1]
                    eq_raw=" ".join(parts[1:-1])
                    eq_name=normalize_equipment_name(eq_raw)
                    count=int(count_raw.replace(",","").replace("٬",""))
                    if not target or target not in data.get("users",{}): raise ValueError("user")
                    if eq_name not in EQUIP: raise ValueError("equipment")
                    ok,msg=remeq(data,target,eq_name,count)
                    await bot_instance.send_message(cid,f"✅ {count} عدد «{eq_name}» از موجودی {target} کم شد." if ok else f"❌ {msg}",chat_keypad=get_admin_back())
                except ValueError:
                    await bot_instance.send_message(cid,"❌ نمونه صحیح: 12345 هوش مصنوعی فرماندهی 2",chat_keypad=get_admin_back_cancel())
                except Exception as exc:
                    logger.exception("admin remove equipment failed: %s",exc)
                    await bot_instance.send_message(cid,"❌ خطا در کم‌کردن تجهیزات؛ گزارش در لاگ ثبت شد.",chat_keypad=get_admin_back())
                user_states[cid]={}; return
            if cb=="ad_warn":
                user_states[cid]={"admin_warn":True}
                await bot_instance.send_message(cid,"⚠️ شناسه و دلیل اختیاری:\nمثال: 12345 اسپم",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("admin_warn"):
                parts=text.split(" ",1); target=parts[0]; reason=parts[1] if len(parts)>1 else "تخلف از قوانین"
                if target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                elif target in ADMINS: await bot_instance.send_message(cid,"🛡️ برای ادمین اخطار ثبت نمی‌شود.")
                else:
                    await issue_warning(bot_instance,data,countries,target,reason)
                    await bot_instance.send_message(cid,f"✅ اخطار ثبت شد: {warning_count(data,target)}/{MAX_WARNINGS}")
                user_states[cid]={}; return
            if cb=="ad_unwarn":
                user_states[cid]={"admin_unwarn":True}
                await bot_instance.send_message(cid,"🧹 شناسه کاربر:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("admin_unwarn"):
                target=text.strip()
                if target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                else:
                    data["users"][target]["warnings"]=max(0,warning_count(data,target)-1)
                    save_data(data)
                    await bot_instance.send_message(cid,f"✅ اخطار حذف شد: {warning_count(data,target)}/{MAX_WARNINGS}")
                user_states[cid]={}; return
            if cb=="ad_reset_user":
                user_states[cid]={"admin_reset_user":True}
                await bot_instance.send_message(cid,"👑 شناسه کاربر برای ریست کامل:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("admin_reset_user"):
                target=text.strip()
                if target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                else:
                    await admin_reset_user(bot_instance,data,countries,target)
                    await bot_instance.send_message(cid,"✅ کاربر ریست شد.")
                user_states[cid]={}; return
            if cb=="ad_give_country":
                await bot_instance.send_message(cid,"🌍 کشور مورد نظر:",chat_keypad=get_admin_country_kb(countries,"ad_give_c_")); return
            if cb and cb.startswith("ad_give_c_"):
                code=cb.replace("ad_give_c_","")
                user_states[cid]={"admin_give_country":True,"country_code":code}
                await bot_instance.send_message(cid,"🆔 شناسه کاربر جدید:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("admin_give_country"):
                target=text.strip(); code=user_states[cid]["country_code"]
                if target not in data["users"]: await bot_instance.send_message(cid,"❌ کاربر یافت نشد!")
                elif any(i.get("owner")==target for i in countries.values()): await bot_instance.send_message(cid,"❌ کاربر قبلاً کشور دارد!")
                else:
                    countries[code]["owner"]=target
                    countries[code].update({"population":1_000_000,"satisfaction":100,"inflation":0,"tax_rate":10,"last_tax_date":None,"last_welfare_date":date.today().isoformat(),"economy_created":datetime.now().isoformat(),"last_economy_update":date.today().isoformat()})
                    data["users"][target]["has_country"]=True
                    save_countries(countries); save_data(data)
                    await bot_instance.send_message(cid,f"✅ {countries[code]['flag']} {countries[code]['name']} به کاربر داده شد.")
                user_states[cid]={}; return
            if cb=="ad_user_search":
                user_states[cid]={"admin_search":True}
                await bot_instance.send_message(cid,"🔎 شناسه یا نام کاربر:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("admin_search"):
                q=text.lower(); found=[]
                for u,info in data["users"].items():
                    if q in str(u).lower() or q in str(info.get("username","")).lower():
                        found.append((u,info))
                if not found: out="❌ نتیجه‌ای پیدا نشد."
                else:
                    out="🔎 نتایج:\n" + "\n".join(
                        f"• {info.get('username','؟')} | `{u}` | 💵 {fn(get_coins(data,u))} | ⚠️ {warning_count(data,u)}"
                        for u,info in found[:15])
                await bot_instance.send_message(cid,out,chat_keypad=get_admin_back())
                user_states[cid]={}; return
            if cb=="ad_economy":
                total=sum(get_coins(data,u) for u in data["users"])
                packs=sum(len(v) for v in data.get("user_packs",{}).values())
                eq=sum(sum(int(x) for x in v.values()) for v in data.get("user_eq",{}).values())
                await bot_instance.send_message(cid,
                    f"💰 اقتصاد سرور\n💵 مجموع دلار: {fn(total)}\n📦 پک‌های کاربران: {fn(packs)}\n🧰 مجموع تجهیزات: {fn(eq)}",
                    chat_keypad=get_admin_back()); return
            if cb=="ad_system":
                await bot_instance.send_message(cid,
                    f"🛡 وضعیت سیستم\n👥 کاربران: {len(data['users'])}\n🌍 کشورها: {len(countries)}\n🚫 مسدودها: {len(data.get('banned_users',[]))}\n⚠️ مجموع اخطار: {sum(warning_count(data,u) for u in data['users'])}\n🤖 AI: {'فعال' if bs.get('online',True) else 'خاموش'}",
                    chat_keypad=get_admin_back()); return
            if cb=="ad_purchases":
                pending=[r for r in data.get("purchase_requests",[]) if r.get("status")=="pending"]
                if not pending:
                    await bot_instance.send_message(cid,"🧾 سفارش در انتظار ندارید.",chat_keypad=get_admin_back()); return
                lines=["🧾 سفارش‌های در انتظار",""]
                for r in pending[-12:]:
                    lines.append(f"• {r.get('id')} | {r.get('type')} | کاربر: {r.get('uid')} | {r.get('item') or r.get('equipment') or r.get('amount','')}")
                await bot_instance.send_message(cid,"\n".join(lines),chat_keypad=get_purchase_requests_keyboard(data)); return
            if cb and (cb.startswith("ad_pr_ok_") or cb.startswith("ad_pr_no_")):
                approve=cb.startswith("ad_pr_ok_")
                rid=cb.replace("ad_pr_ok_","").replace("ad_pr_no_","")
                req=next((r for r in data.get("purchase_requests",[]) if str(r.get("id"))==rid),None)
                if not req or req.get("status")!="pending":
                    await bot_instance.send_message(cid,"⚠️ این سفارش پیدا نشد یا قبلاً بررسی شده.",chat_keypad=get_admin_back()); return
                if approve:
                    ok,result=apply_purchase_request(data,countries,req)
                    if not ok:
                        await bot_instance.send_message(cid,f"❌ سفارش اعمال نشد: {result}",chat_keypad=get_admin_back()); return
                    req["status"]="approved"; req["reviewed_at"]=datetime.now().isoformat(); req["reviewed_by"]=uid
                    save_data(data); save_countries(countries)
                    try: await bot_instance.send_message(req["uid"],f"✅ درخواست خرید شما تأیید شد.\n{result}",chat_keypad=get_main_menu())
                    except Exception: pass
                    await bot_instance.send_message(cid,f"✅ سفارش {rid} تأیید شد.\n{result}",chat_keypad=get_purchase_requests_keyboard(data)); return
                req["status"]="rejected"; req["reviewed_at"]=datetime.now().isoformat(); req["reviewed_by"]=uid
                save_data(data)
                try: await bot_instance.send_message(req["uid"],"❌ درخواست خرید شما توسط ادمین رد شد.")
                except Exception: pass
                await bot_instance.send_message(cid,f"❌ سفارش {rid} رد شد.",chat_keypad=get_purchase_requests_keyboard(data)); return
            if cb=="ad_backup":
                backup_path=create_backup_file()
                delivered=await deliver_backup(bot_instance,cid,backup_path)
                if delivered:
                    await bot_instance.send_message(cid,"✅ فایل بکاپ ارسال شد.",chat_keypad=get_admin_back())
                else:
                    await bot_instance.send_message(cid,f"⚠️ بکاپ ساخته شد اما نسخه نصب‌شده Rubka متد ارسال فایل قابل‌شناسایی ندارد. فایل روی سرور ذخیره شد: {backup_path.name}",chat_keypad=get_admin_back())
                return
            if cb=="ad_restore":
                user_states[cid]={"waiting_restore_file":True}
                await bot_instance.send_message(cid,"♻️ فایل JSON بکاپ را به همین گفتگو ارسال کنید. فقط فایل ساخته‌شده توسط همین سیستم پذیرفته می‌شود.",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("waiting_restore_file"):
                uploaded=await attachment_local_path(msg,bot_instance)
                if not uploaded:
                    await bot_instance.send_message(cid,"❌ فایل پیوست قابل‌دسترسی نیست. نسخه Rubka باید مسیر فایل دریافتی را در پیام ارائه کند.",chat_keypad=get_admin_back_cancel()); return
                try:
                    safety=restore_backup_file(uploaded)
                    user_states[cid]={}
                    await bot_instance.send_message(cid,f"✅ بازیابی انجام شد. بکاپ وضعیت قبلی برای بازگشت اضطراری ساخته شد: {safety.name}\nبرای اعمال کامل داده‌ها، ربات را یک‌بار Restart کنید.",chat_keypad=get_admin_panel(load_bot_status(),data,admin_id))
                except Exception as exc:
                    await bot_instance.send_message(cid,f"❌ بازیابی انجام نشد: {str(exc)[:250]}",chat_keypad=get_admin_back_cancel())
                return

            if cb=="ad_ban":
                user_states[cid]={"ban":True}
                await bot_instance.send_message(cid,"🚫 شناسه:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("ban"):
                target=text.strip()
                if target in data.get("banned_users",[]): await bot_instance.send_message(cid,"⚠️ قبلاً مسدود شده!")
                else: data.setdefault("banned_users",[]).append(target); save_data(data); await bot_instance.send_message(cid,"✅ مسدود شد.")
                user_states[cid]={}; return
            if cb=="ad_unban":
                user_states[cid]={"unban":True}
                await bot_instance.send_message(cid,"✅ شناسه:",chat_keypad=get_admin_back_cancel()); return
            if user_states.get(cid,{}).get("unban"):
                target=text.strip()
                if target in data.get("banned_users",[]): data["banned_users"].remove(target); save_data(data); await bot_instance.send_message(cid,"✅ رفع مسدود شد.")
                else: await bot_instance.send_message(cid,"⚠️ مسدود نیست!")
                user_states[cid]={}; return

            if cb=="ad_change_owner":
                await bot_instance.send_message(cid,"🔄 کشور مورد نظر برای تغییر مالک:",chat_keypad=get_admin_country_kb(countries,"ad_chg_c_"))
                return
            if cb and cb.startswith("ad_chg_c_"):
                code=cb.replace("ad_chg_c_","")
                user_states[cid]={"wait_change_owner_uid":True,"country_code":code}
                await bot_instance.send_message(cid,f"🔑 شناسه کاربر جدید برای مالکیت {countries[code]['flag']} {countries[code]['name']}:",chat_keypad=get_cancel())
                return
            if cb=="ad_reset_country":
                await bot_instance.send_message(cid,"♻️ کشور مورد نظر برای ریست:",chat_keypad=get_admin_country_kb(countries,"ad_rst_c_"))
                return
            if cb and cb.startswith("ad_rst_c_"):
                code=cb.replace("ad_rst_c_","")
                user_states[cid]={"confirm_reset":True,"country_code":code}
                await bot_instance.send_message(cid,f"⚠️ مطمئنی می‌خوای {countries[code]['flag']} {countries[code]['name']} رو کامل ریست کنی؟ (بله / خیر)",chat_keypad=get_cancel())
                return

            return

        # user menu
        if cb=="negotiation_menu":
            ensure_extra_data(data)
            incoming=[r for r in data["negotiations"] if r.get("status")=="pending" and r.get("to")==uid]
            outgoing=[r for r in data["negotiations"] if r.get("status")=="pending" and r.get("from")==uid]
            active=[r for r in data["negotiations"] if r.get("status") in {"active","peace"} and uid in {r.get("from"),r.get("to")}]
            b=ChatKeypadBuilder()
            summary=["🕊️ میز مذاکره","","درخواست‌های دریافتی:"]
            for req in incoming[-8:]:
                summary.append(f"• {req.get('from_country','کشور ناشناس')} درخواست مذاکره دارد.")
                b.row(b.button(id=f"nego_open_{req['id']}",text=f"📩 درخواست {req.get('from_country','کشور')[:18]}"))
            summary.append("")
            summary.append("درخواست‌های ارسالی:")
            for req in outgoing[-8:]:
                summary.append(f"• {req.get('to_country','کشور مقصد')} | در انتظار پاسخ")
                b.row(b.button(id=f"nego_room_{req['id']}",text=f"⏳ {str(req.get('to_country','کشور'))[:22]}"))
            summary.append("")
            summary.append("میزهای فعال و قبلی:")
            for req in active[-8:]:
                other=req.get("to") if req.get("from")==uid else req.get("from")
                other_country=req.get("to_country") if req.get("from")==uid else req.get("from_country")
                summary.append(f"• {other_country} | {req.get('status')}")
                b.row(b.button(id=f"nego_room_{req['id']}",text=f"🕊️ {str(other_country)[:22]}"))
            b.row(b.button(id="nego_new",text="➕ درخواست مذاکره جدید"))
            b.row(b.button(id="back_to_menu",text="🏠 منوی اصلی"))
            await bot_instance.send_message(cid,"\n".join(summary),chat_keypad=b.build(resize_keyboard=True,on_time_keyboard=True)); return

        if cb=="nego_new":
            if not any(c.get("owner")==uid for c in countries.values()):
                return await bot_instance.send_message(cid,"❌ برای مذاکره ابتدا باید کشور داشته باشید.",chat_keypad=get_main_menu())
            await bot_instance.send_message(cid,"🌍 با کدام کشور می‌خواهید مذاکره کنید؟",chat_keypad=get_negotiation_country_kb(countries,uid,0)); return

        if cb and cb.startswith("nego_page_"):
            try: page=max(0,int(cb.rsplit("_",1)[1]))
            except: page=0
            await bot_instance.send_message(cid,"🌍 کشور موردنظر را انتخاب کنید:",chat_keypad=get_negotiation_country_kb(countries,uid,page)); return

        if cb and cb.startswith("nego_target_"):
            code=cb.replace("nego_target_","")
            target_country=countries.get(code)
            if not target_country or not target_country.get("owner") or target_country.get("owner") in {uid,"BOT_AI"}:
                return await bot_instance.send_message(cid,"❌ کشور انتخاب‌شده قابل مذاکره نیست.",chat_keypad=get_negotiation_country_kb(countries,uid,0))
            existing=next((r for r in data.get("negotiations",[]) if r.get("status") in {"pending","active"} and {r.get("from"),r.get("to")}=={uid,str(target_country["owner"])}),None)
            if existing:
                return await bot_instance.send_message(cid,"⚠️ برای این دو کشور از قبل یک میز مذاکره باز وجود دارد.",chat_keypad=negotiation_room_keyboard(existing,uid))
            my_country=next((c for c in countries.values() if c.get("owner")==uid),None)
            req_id=f"NG-{int(time.time())}-{random.randint(100,999)}"
            req={"id":req_id,"from":uid,"to":str(target_country["owner"]),"from_country":my_country.get("name","کشور شما"),"to_country":target_country.get("name","کشور مقصد"),"status":"pending","created":datetime.now().isoformat(),"events":[],"pending_offer":None}
            data.setdefault("negotiations",[]).append(req); save_data(data)
            try:
                await bot_instance.send_message(
                    req["to"],
                    f"📩 درخواست میز مذاکره جدید!\n🌍 کشور درخواست‌دهنده: {req['from_country']}\n🆔 کد درخواست: {req_id}\n\nبرای بررسی، از منوی اصلی وارد «میز مذاکره» شوید.",
                    chat_keypad=get_main_menu()
                )
            except Exception:
                pass
            await bot_instance.send_message(cid,f"✅ درخواست مذاکره برای {req['to_country']} ارسال شد.\n⏳ منتظر پاسخ کشور مقابل بمانید.",chat_keypad=get_main_menu()); return

        if cb and cb.startswith("nego_open_"):
            req_id=cb.replace("nego_open_","")
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or uid not in {req.get("from"),req.get("to")}:
                return await bot_instance.send_message(cid,"❌ درخواست پیدا نشد.")
            if req.get("status")=="pending" and req.get("to")==uid:
                b=ChatKeypadBuilder()
                b.row(b.button(id=f"nego_accept_{req_id}",text="✅ قبول مذاکره"),b.button(id=f"nego_decline_{req_id}",text="❌ رد درخواست"))
                b.row(b.button(id="negotiation_menu",text="🔙 بازگشت"))
                await bot_instance.send_message(cid,f"📩 درخواست مذاکره\n🌍 کشور: {req.get('from_country')}\n🆔 {req_id}\n\nدرخواست را قبول می‌کنید؟",chat_keypad=b.build(resize_keyboard=True,on_time_keyboard=True)); return
            await bot_instance.send_message(cid,negotiation_room_text(req,data,uid),chat_keypad=negotiation_room_keyboard(req,uid)); return

        if cb and cb.startswith("nego_accept_"):
            req_id=cb.replace("nego_accept_","")
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or req.get("to")!=uid or req.get("status")!="pending":
                return await bot_instance.send_message(cid,"❌ این درخواست معتبر یا فعال نیست.")
            req["status"]="active"; req["events"].append({"kind":"label","label":"مذاکره آغاز شد","by_name":data["users"].get(uid,{}).get("username","فرمانده")})
            save_data(data)
            for person in (req["from"],req["to"]):
                try: await bot_instance.send_message(person,negotiation_room_text(req,data,person),chat_keypad=negotiation_room_keyboard(req,person))
                except: pass
            return

        if cb and cb.startswith("nego_decline_"):
            req_id=cb.replace("nego_decline_","")
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or req.get("to")!=uid or req.get("status")!="pending":
                return await bot_instance.send_message(cid,"❌ این درخواست معتبر نیست.")
            req["status"]="declined"; save_data(data)
            try: await bot_instance.send_message(req["from"],f"❌ درخواست مذاکره شما با {req.get('to_country')} رد شد.",chat_keypad=get_main_menu())
            except: pass
            await bot_instance.send_message(cid,"درخواست مذاکره رد شد.",chat_keypad=get_main_menu()); return

        if cb and cb.startswith("nego_room_"):
            req_id=cb.replace("nego_room_","")
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or uid not in {req.get("from"),req.get("to")}:
                return await bot_instance.send_message(cid,"❌ میز مذاکره پیدا نشد.")
            await bot_instance.send_message(cid,negotiation_room_text(req,data,uid),chat_keypad=negotiation_room_keyboard(req,uid)); return

        if cb and (cb.startswith("nego_offer_") or cb.startswith("nego_demand_")):
            kind="offer" if cb.startswith("nego_offer_") else "demand"
            req_id=cb.rsplit("_",1)[1]
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or req.get("status")!="active" or uid not in {req.get("from"),req.get("to")}:
                return await bot_instance.send_message(cid,"❌ میز مذاکره فعال نیست.")
            if req.get("pending_offer"):
                return await bot_instance.send_message(cid,"⏳ ابتدا باید پیشنهاد قبلی تعیین‌تکلیف شود.",chat_keypad=negotiation_room_keyboard(req,uid))
            user_states[cid]={"negotiation_amount":True,"request_id":req_id,"kind":kind}
            prompt="💵 مقدار دلار را فقط با عدد وارد کنید.\n"
            prompt+=("این مبلغ در صورت قبول طرف مقابل از شما کم و به او اضافه می‌شود." if kind=="offer" else "این مبلغ را به‌عنوان غرامتِ عدم حمله درخواست می‌کنید؛ در صورت قبول، از موجودی او کم می‌شود و توافق عدم حمله ۲۴ ساعته ثبت خواهد شد.")
            await bot_instance.send_message(cid,prompt,chat_keypad=get_cancel()); return

        if cb and cb.startswith("nego_peace_"):
            req_id=cb.rsplit("_",1)[1]
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            if not req or req.get("status")!="active" or uid not in {req.get("from"),req.get("to")}:
                return await bot_instance.send_message(cid,"❌ میز مذاکره فعال نیست.")
            if req.get("pending_offer"):
                return await bot_instance.send_message(cid,"⏳ ابتدا پیشنهاد قبلی را تعیین‌تکلیف کنید.")
            other=req["to"] if req["from"]==uid else req["from"]
            req["pending_offer"]={"kind":"peace","from":uid,"to":other,"amount":0}
            save_data(data)
            try:
                await bot_instance.send_message(other,f"🕊️ کشور مقابل پیشنهاد آتش‌بس داده است.\nبرای بررسی وارد میز مذاکره شوید.",chat_keypad=negotiation_decision_keyboard(req_id,peace=True))
            except: pass
            await bot_instance.send_message(cid,"🕊️ پیشنهاد آتش‌بس ارسال شد.",chat_keypad=negotiation_room_keyboard(req,uid)); return

        if user_states.get(cid,{}).get("negotiation_amount"):
            state=user_states[cid]
            raw=text.strip().replace(",","").replace("٬","")
            if not raw.isdecimal() or int(raw)<=0:
                await bot_instance.send_message(cid,"❌ فقط عدد صحیحِ مثبت وارد کنید.",chat_keypad=get_cancel()); return
            amount=int(raw)
            if amount>10**12:
                await bot_instance.send_message(cid,"❌ مقدار بیش از حد مجاز است."); return
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==state.get("request_id")),None)
            if not req or req.get("status")!="active" or req.get("pending_offer"):
                user_states[cid]={}
                return await bot_instance.send_message(cid,"❌ میز مذاکره دیگر آماده دریافت پیشنهاد نیست.",chat_keypad=get_main_menu())
            kind=state["kind"]
            if kind=="offer" and get_coins(data,uid)<amount:
                return await bot_instance.send_message(cid,f"❌ موجودی شما کافی نیست. موجودی: {fn(get_coins(data,uid))} دلار",chat_keypad=get_cancel())
            other=req["to"] if req["from"]==uid else req["from"]
            req["pending_offer"]={"kind":kind,"from":uid,"to":other,"amount":amount}
            req.setdefault("events",[]).append({"kind":kind,"amount":amount,"by_name":data["users"].get(uid,{}).get("username","فرمانده")})
            save_data(data); user_states[cid]={}
            label="پیشنهاد پرداخت" if kind=="offer" else "غرامت برای عدم حمله"
            note=("به شما پیشنهاد شده" if kind=="offer" else "از شما درخواست شده")
            try:
                await bot_instance.send_message(other,f"📨 پیشنهاد جدید در میز مذاکره\n{label}: 💵 {fn(amount)} دلار\n{note}. برای تصمیم‌گیری یکی از گزینه‌ها را بزنید.",chat_keypad=negotiation_decision_keyboard(req["id"]))
            except: pass
            await bot_instance.send_message(cid,f"✅ {label} ارسال شد: 💵 {fn(amount)} دلار",chat_keypad=negotiation_room_keyboard(req,uid)); return

        if cb and (cb.startswith("nego_deal_accept_") or cb.startswith("nego_deal_reject_")):
            accepting=cb.startswith("nego_deal_accept_")
            req_id=cb.rsplit("_",1)[1]
            req=next((r for r in data.get("negotiations",[]) if r.get("id")==req_id),None)
            offer=req.get("pending_offer") if req else None
            if not req or req.get("status")!="active" or not offer or offer.get("to")!=uid:
                return await bot_instance.send_message(cid,"❌ پیشنهاد فعالی برای شما وجود ندارد.")
            if not accepting:
                req.setdefault("events",[]).append({"kind":"rejected","by_name":data["users"].get(uid,{}).get("username","فرمانده")})
                req["pending_offer"]=None; save_data(data)
                sender=offer.get("from")
                try: await bot_instance.send_message(sender,"❌ پیشنهاد شما در میز مذاکره رد شد.",chat_keypad=negotiation_room_keyboard(req,sender))
                except: pass
                await bot_instance.send_message(cid,"پیشنهاد رد شد.",chat_keypad=negotiation_room_keyboard(req,uid)); return
            if offer.get("kind")=="peace":
                req["status"]="peace"
                req.setdefault("events",[]).append({"kind":"label","label":"آتش‌بس پذیرفته شد","by_name":data["users"].get(uid,{}).get("username","فرمانده")})
                req["pending_offer"]=None; save_data(data)
                for person in (req["from"],req["to"]):
                    try: await bot_instance.send_message(person,"🕊️ آتش‌بس پذیرفته شد. میز مذاکره با وضعیت آتش‌بس بسته شد.",chat_keypad=get_main_menu())
                    except: pass
                return
            payer=offer.get("from") if offer.get("kind")=="offer" else offer.get("to")
            receiver=offer.get("to") if offer.get("kind")=="offer" else offer.get("from")
            amount=int(offer.get("amount",0))
            if get_coins(data,payer)<amount:
                req["pending_offer"]=None
                req.setdefault("events",[]).append({"kind":"rejected","by_name":"سیستم (موجودی ناکافی)"})
                save_data(data)
                return await bot_instance.send_message(cid,"❌ موجودی پرداخت‌کننده کافی نیست؛ پیشنهاد لغو شد.",chat_keypad=negotiation_room_keyboard(req,uid))
            data["users"][payer]["coins"]-=amount
            data["users"][receiver]["coins"]=get_coins(data,receiver)+amount
            if offer.get("kind")=="demand":
                until=(datetime.now()+timedelta(hours=24)).isoformat()
                data.setdefault("non_aggression_pacts",[]).append({"a":req["from"],"b":req["to"],"until":until,"source":req["id"]})
            req.setdefault("events",[]).append({"kind":"accepted","amount":amount,"by_name":data["users"].get(uid,{}).get("username","فرمانده")})
            req["pending_offer"]=None; save_data(data)
            for person in (req["from"],req["to"]):
                truce_note="\n🕊️ توافق عدم حمله به مدت ۲۴ ساعت فعال شد." if offer.get("kind")=="demand" else ""
                try: await bot_instance.send_message(person,f"✅ توافق مالی انجام شد.\n💵 {fn(amount)} دلار منتقل شد.{truce_note}\nموجودی شما: 💵 {fn(get_coins(data,person))}",chat_keypad=negotiation_room_keyboard(req,person))
                except: pass
            return

        if cb=="transfer_coins":
            user_states[cid]={"transfer_target":True}; await bot_instance.send_message(cid,"💵 شناسه گیرنده را وارد کنید:",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("transfer_target"):
            target=text.strip()
            if target not in data.get("users",{}): await bot_instance.send_message(cid,"❌ کاربر پیدا نشد.")
            else: user_states[cid]={"transfer_amount":True,"target":target}; await bot_instance.send_message(cid,"💸 مقدار دلار را وارد کنید.\n📌 سقف انتقال روزانه: ۵,۰۰۰")
            return
        if user_states.get(cid,{}).get("transfer_amount"):
            target=user_states[cid]["target"]; ok,res=transfer_coins_safe(data,uid,target,text.strip()); await bot_instance.send_message(cid,(f"✅ انتقال انجام شد.\n🧾 تراکنش: `{res}`\n📊 مصرف امروز: {fn(daily_transfer_used(data,uid))}/۵,۰۰۰" if ok else res),chat_keypad=get_main_menu())
            if ok:
                try: await bot_instance.send_message(target,f"💵 {fn(int(text))} دلار به حساب شما منتقل شد.")
                except: pass
            user_states[cid]={}; return
        if cb=="transfer_status":
            used=daily_transfer_used(data,uid); await bot_instance.send_message(cid,f"📊 سقف انتقال روزانه\n💵 مصرف‌شده: {fn(used)}\n💵 باقی‌مانده: {fn(MAX_DAILY_TRANSFER-used)}",chat_keypad=get_main_menu()); return
        if cb=="redeem_code":
            user_states[cid]={"redeem_code":True}; await bot_instance.send_message(cid,"🎁 کد جایزه را وارد کنید:",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("redeem_code"):
            ok,res=redeem_reward_code(data,uid,text); await bot_instance.send_message(cid,res,chat_keypad=get_main_menu()); user_states[cid]={}; return
        if cb=="trade_menu": await bot_instance.send_message(cid,"📈 مرکز تجارت جهانی",chat_keypad=get_trade_menu()); return
        if cb=="trade_market":
            market_tick(data); lines=["📈 بازار جهانی","","قیمت لحظه‌ای:"]+[f"{m['emoji']} {k}: 💵 {fn(data['market'][k])}" for k,m in MARKET_ITEMS.items()]; await bot_instance.send_message(cid,"\n".join(lines),chat_keypad=get_trade_menu()); return
        if cb=="trade_inventory":
            inv=data["users"][uid].get("trade_inventory",{}); lines=["📦 انبار تجارت",""]+[f"• {MARKET_ITEMS[k]['emoji']} {k}: {fn(v)}" for k,v in inv.items() if k in MARKET_ITEMS and v>0]; await bot_instance.send_message(cid,"\n".join(lines) if len(lines)>2 else "📦 انبار خالی است.",chat_keypad=get_trade_menu()); return
        if cb in ("trade_buy","trade_sell"):
            user_states[cid]={"trade":"buy" if cb=="trade_buy" else "sell"}; await bot_instance.send_message(cid,"فرمت: نام کالا و تعداد را با فاصله بفرستید.\nمثال: طلا 5",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("trade"):
            try:item,qty=text.strip().split(maxsplit=1); ok,res=trade_item(data,uid,item,int(qty),user_states[cid]["trade"]); await bot_instance.send_message(cid,res,chat_keypad=get_trade_menu())
            except: await bot_instance.send_message(cid,"❌ فرمت اشتباه است.")
            user_states[cid]={}; return
        if cb=="rules":
            await bot_instance.send_message(cid,RULES_TEXT,chat_keypad=get_rules_menu()); return
        if cb=="my_warnings":
            logs=data["users"][uid].get("warning_log",[])
            recent="\n".join(f"• {x.get('reason','تخلف')} | {x.get('time','')[:19]}" for x in logs[-5:])
            await bot_instance.send_message(cid,
                f"⚠️ اخطارهای شما: {warning_count(data,uid)}/{MAX_WARNINGS}\n\n"
                f"{recent or '✅ اخطاری ثبت نشده است.'}\n\n"
                "🔴 اخطار سوم = ریست کشور + مسدودی",
                chat_keypad=get_rules_menu()); return
        if cb=="daily_reward": await daily(bot_instance,cid,data,uid); return
        if cb=="people_economy":
            code, nation = country_for_user(countries, uid)
            if not nation: return await bot_instance.send_message(cid,"❌ برای مدیریت مردم ابتدا باید کشور داشته باشید.",chat_keypad=get_main_menu())
            summary = people_summary(nation, data, uid)
            save_countries(countries)
            await bot_instance.send_message(cid,summary,chat_keypad=get_people_menu(nation)); return
        if cb=="people_collect_tax":
            ok, result = daily_tax_claim(data,countries,uid)
            code, nation = country_for_user(countries,uid)
            await bot_instance.send_message(cid,result,chat_keypad=get_people_menu(nation) if nation else get_main_menu()); return
        if cb and cb.startswith("people_tax_"):
            code, nation = country_for_user(countries,uid)
            if not nation: return await bot_instance.send_message(cid,"❌ کشور ندارید.",chat_keypad=get_main_menu())
            try: rate=int(cb.rsplit("_",1)[1])
            except (TypeError,ValueError): rate=0
            if rate not in TAX_RATES: return await bot_instance.send_message(cid,"❌ نرخ مالیات نامعتبر است.",chat_keypad=get_people_menu(nation))
            nation["tax_rate"]=rate; save_countries(countries)
            await bot_instance.send_message(cid,f"✅ نرخ مالیات روی {rate}٪ تنظیم شد.\nدرآمد بیشتر ممکن است رضایت مردم را در روزهای آینده کاهش دهد.",chat_keypad=get_people_menu(nation)); return
        if cb=="people_welfare_250":
            code, nation = country_for_user(countries,uid)
            if not nation: return await bot_instance.send_message(cid,"❌ کشور ندارید.",chat_keypad=get_main_menu())
            if nation.get("last_welfare_date")==date.today().isoformat():
                return await bot_instance.send_message(cid,"⏳ طرح رفاه عمومی امروز اجرا شده است. فردا دوباره می‌توانید اقدام کنید.",chat_keypad=get_people_menu(nation))
            if get_coins(data,uid)<250: return await bot_instance.send_message(cid,"❌ برای این طرح به ۲۵۰ دلار نیاز دارید.",chat_keypad=get_people_menu(nation))
            data["users"][uid]["coins"]-=250; nation["last_welfare_date"]=date.today().isoformat(); change_satisfaction(nation,8)
            save_data(data); save_countries(countries)
            await bot_instance.send_message(cid,f"🏥 طرح رفاه عمومی اجرا شد.\n😊 رضایت مردم: {nation['satisfaction']}٪\n💵 موجودی: {fn(get_coins(data,uid))}",chat_keypad=get_people_menu(nation)); return
        if cb=="leave_country":
            if not user_states.get(cid,{}).get("confirm_leave"):
                user_states[cid]={"confirm_leave":True}
                await bot_instance.send_message(cid,"🚪 هشدار: تمام دارایی‌ها پاک میشود!\nبرای تأیید دوباره بزنید.",chat_keypad=get_main_menu())
            else: user_states[cid]={}; await leave_country(bot_instance,cid,data,countries,uid)
            return
        if cb=="my_info":
            user=data["users"][uid]; user_coins=get_coins(data,uid); pwr=power(data,uid)
            my=next((i for i in countries.values() if i.get("owner")==uid),None)
            aname,_=get_al(adata,uid); al_str=aname if aname else "❌ ندارد"
            txt=f"👤 پروفایل\n🆔 {gid(msg,uid)}\n🔑 شناسه: {st(uid,'m')}\n💵 دلار: {fn(user_coins)}\n⚔️ قدرت: {fn(pwr)}\n⚠️ اخطار: {warning_count(data,uid)}/{MAX_WARNINGS}\n🤝 اتحاد: {al_str}"
            if my:
                ensure_country_economy(my)
                txt+=f"\n🌍 کشور: {my['flag']} {my['name']}\n💥 خسارت: {fn(my.get('damage_taken',0))}/۲۰۰,۰۰۰\n👥 جمعیت: {fn(my['population'])}\n😊 رضایت مردم: {my['satisfaction']}٪\n💸 مالیات: {my['tax_rate']}٪"
            await bot_instance.send_message(cid,txt); return
        if cb=="alliance_menu":
            aname,_=get_al(adata,uid)
            await bot_instance.send_message(
                cid,
                "🤝 مدیریت اتحاد\n\n" + (f"🏰 اتحاد شما: {aname}" if aname else "❌ شما عضو هیچ اتحادی نیستید.\nاز همین‌جا می‌توانید اتحاد بسازید یا به یک اتحاد موجود بپیوندید."),
                chat_keypad=get_alliance_menu(bool(aname), is_leader(adata,uid))
            )
            return
        if cb=="battle_report":
            await send_battle_report(bot_instance,cid,data,countries,uid)
            return
        if cb=="alliance_create":
            if get_al(adata,uid)[0]: return await bot_instance.send_message(cid,"❌ شما قبلاً عضو یک اتحاد هستید!")
            if not any(i.get("owner")==uid for i in countries.values()): return await bot_instance.send_message(cid,"❌ برای ایجاد اتحاد باید کشور داشته باشید!")
            if get_coins(data,uid)<5000: return await bot_instance.send_message(cid,f"❌ هزینه ایجاد اتحاد ۵,۰۰۰ دلار است. موجودی: {fn(get_coins(data,uid))}")
            user_states[cid]={"creating_alliance":True}
            await bot_instance.send_message(cid,"📝 نام اتحاد جدید را وارد کنید:",chat_keypad=get_cancel()); return
        if cb=="alliance_list" or (cb and cb.startswith("alliance_page_")):
            alliances=list(adata.get("alliances",{}).items())
            if not alliances:
                return await bot_instance.send_message(cid,"📋 هیچ اتحادی وجود ندارد.",chat_keypad=get_alliance_menu(False,False))
            page=0
            if cb and cb.startswith("alliance_page_"):
                try: page=max(0,int(cb.rsplit("_",1)[1]))
                except: page=0
            per_page=6
            start=page*per_page
            current=alliances[start:start+per_page]
            txt=f"📋 اتحادهای موجود (صفحه {page+1}/{(len(alliances)+per_page-1)//per_page})\n\n"
            builder=ChatKeypadBuilder()
            my_name,_=get_al(adata,uid)
            for i,(a_name,a_info) in enumerate(current,start+1):
                leader_name=data["users"].get(a_info.get("leader"),{}).get("username","نامشخص")
                safe_name=str(a_name)[:28]
                txt+=f"{i}. 🤝 {safe_name}\n   👑 {str(leader_name)[:25]} | 👥 {len(a_info.get('members',[]))}\n"
                if not my_name:
                    # Keep callback IDs short and independent of the alliance name.
                    builder.row(builder.button(id=f"join_alliance_{start+i-(start+1)}",text=f"🤝 پیوستن به {safe_name}"))
            nav=[]
            if page>0: nav.append(builder.button(id=f"alliance_page_{page-1}",text="◀️ قبل"))
            nav.append(builder.button(id="alliance_menu",text="🔙 بازگشت"))
            if start+per_page<len(alliances): nav.append(builder.button(id=f"alliance_page_{page+1}",text="بعد ▶️"))
            builder.row(*nav)
            # Store the current page mapping so long/special alliance names never enter callback IDs.
            data.setdefault("_alliance_pages",{})[str(uid)]={str(j):a_name for j,(a_name,_) in enumerate(current)}
            save_data(data)
            await bot_instance.send_message(cid,txt[:3500],chat_keypad=builder.build(resize_keyboard=True,on_time_keyboard=True)); return
        if cb and cb.startswith("join_alliance_"):
            idx=cb.replace("join_alliance_","")
            mapping=data.get("_alliance_pages",{}).get(str(uid),{})
            a_name=mapping.get(str(idx))
            if not a_name:
                return await bot_instance.send_message(cid,"❌ این صفحه منقضی شده؛ دوباره لیست اتحادها را باز کنید.",chat_keypad=get_alliance_menu(False,False))
            if a_name not in adata.get("alliances",{}): return await bot_instance.send_message(cid,"❌ اتحاد یافت نشد.")
            if adata["user_alliance"].get(uid): return await bot_instance.send_message(cid,"❌ شما قبلاً عضو یک اتحاد هستید!")
            if adata["traitor_until"].get(uid):
                try:
                    until=datetime.fromisoformat(adata["traitor_until"][uid])
                    if datetime.now()<until: return await bot_instance.send_message(cid,"⛔ به دلیل خیانت نمی‌توانید عضو شوید.")
                    else: del adata["traitor_until"][uid]
                except: pass
            if not any(i.get("owner")==uid for i in countries.values()): return await bot_instance.send_message(cid,"❌ برای پیوستن باید کشور داشته باشید!")
            if uid in adata["alliances"][a_name]["members"]: return await bot_instance.send_message(cid,"⚠️ شما قبلاً عضو این اتحاد هستید!")
            adata["alliances"][a_name]["members"].append(uid)
            adata["user_alliance"][uid]=a_name; save_alliance(adata)
            await bot_instance.send_message(cid,f"✅ شما به اتحاد {a_name[:50]} پیوستید!",chat_keypad=get_main_menu())
            try: await bot_instance.send_message(adata["alliances"][a_name]["leader"],f"👤 {username or uid} به اتحاد شما پیوست!")
            except: pass
            return
        if cb=="alliance_info":
            name,info=get_al(adata,uid)
            if not name: return await bot_instance.send_message(cid,"❌ شما عضو هیچ اتحادی نیستید!")
            leader_name=data["users"].get(info["leader"],{}).get("username","نامشخص")
            member_lines=[]
            for m in info.get("members",[])[:25]:
                member_name=str(data["users"].get(m,{}).get("username",m[:10]))[:22]
                member_lines.append(f"{'👑' if m==info['leader'] else '👤'} {member_name}")
            if len(info.get("members",[]))>25:
                member_lines.append(f"… و {len(info['members'])-25} عضو دیگر")
            members="\n".join(member_lines) or "—"
            out=f"🔍 اتحاد {str(name)[:40]}\n👑 رهبر: {str(leader_name)[:30]}\n👥 اعضا ({len(info.get('members',[]))}):\n{members}"
            await bot_instance.send_message(cid,out[:3500],chat_keypad=get_alliance_menu(True, info.get("leader")==uid)); return
        if cb=="alliance_chat":
            if not get_al(adata,uid)[0]: return await bot_instance.send_message(cid,"❌ عضو اتحاد نیستید!")
            user_states[cid]={"alliance_chat":True}
            await bot_instance.send_message(cid,"💬 پیام خود را برای اتحاد بفرستید:",chat_keypad=get_cancel()); return
        if cb=="alliance_leave":
            name,info=get_al(adata,uid)
            if not name: return await bot_instance.send_message(cid,"❌ عضو اتحاد نیستید!")
            if info["leader"]==uid: return await bot_instance.send_message(cid,"❌ رهبر نمی‌تواند خارج شود.")
            if uid in info["members"]: info["members"].remove(uid)
            if uid in adata["user_alliance"]: del adata["user_alliance"][uid]
            save_alliance(adata)
            await bot_instance.send_message(cid,f"🚪 شما از اتحاد {name} خارج شدید.",chat_keypad=get_main_menu()); return
        if cb=="alliance_betray":
            name,info=get_al(adata,uid)
            if not name: return await bot_instance.send_message(cid,"❌ عضو اتحاد نیستید!")
            if info["leader"]==uid: return await bot_instance.send_message(cid,"❌ رهبر نمی‌تواند خیانت کند!")
            user_coins=get_coins(data,uid); penalty=int(user_coins*0.5)
            remc(data,uid,penalty)
            ueq=totaleq(data,uid); removed=[]
            for _ in range(2):
                if not ueq: break
                eq=random.choice(list(ueq.keys())); amt=min(random.randint(1,3),ueq[eq])
                if amt>0:
                    ok,_=consume(data,uid,eq,amt)
                    if ok: removed.append(f"{eq} x{amt}")
                    ueq=totaleq(data,uid)
            save_data(data)
            if uid in info["members"]: info["members"].remove(uid)
            if uid in adata["user_alliance"]: del adata["user_alliance"][uid]
            adata["traitor_until"][uid]=(datetime.now()+timedelta(hours=24)).isoformat(); save_alliance(adata)
            traitor_name=data["users"][uid].get("username",uid[:10])
            for m in info["members"]:
                try: await bot_instance.send_message(m,f"💀 {traitor_name} به اتحاد خیانت کرد و جریمه شد!")
                except: pass
            await bot_instance.send_message(cid,f"💀 شما به اتحاد {name} خیانت کردید!\n💵 جریمه: {fn(penalty)} دلار\n📦 تجهیزات از دست رفته: {', '.join(removed) if removed else 'هیچ'}\n⛔ تا ۲۴ ساعت نمی‌توانید عضو اتحاد شوید.",chat_keypad=get_main_menu()); return
        if cb=="alliance_manage":
            name,info=get_al(adata,uid)
            if not name or info["leader"]!=uid: return await bot_instance.send_message(cid,"❌ فقط رهبر می‌تواند مدیریت کند!")
            if len(info["members"])<=1: return await bot_instance.send_message(cid,"❌ هیچ عضوی برای مدیریت وجود ندارد.")
            builder=ChatKeypadBuilder()
            for m in info["members"]:
                if m!=uid: builder.row(builder.button(id=f"kick_{m}",text=f"❌ {data['users'].get(m,{}).get('username',m[:10])}"))
            builder.row(builder.button(id="back_to_menu",text="🏠 بازگشت"))
            await bot_instance.send_message(cid,"👥 اعضای اتحاد:",chat_keypad=builder.build(resize_keyboard=True,on_time_keyboard=True)); return
        if cb and cb.startswith("kick_"):
            target=cb.replace("kick_","")
            name,info=get_al(adata,uid)
            if not name or info["leader"]!=uid: return await bot_instance.send_message(cid,"❌ دسترسی غیرمجاز!")
            if target not in info["members"]: return await bot_instance.send_message(cid,"❌ کاربر در اتحاد نیست!")
            info["members"].remove(target)
            if target in adata["user_alliance"]: del adata["user_alliance"][target]
            save_alliance(adata)
            tname=data["users"].get(target,{}).get("username",target[:10])
            await bot_instance.send_message(cid,f"✅ {tname} از اتحاد اخراج شد.")
            try: await bot_instance.send_message(target,f"❌ شما از اتحاد {name} اخراج شدید.")
            except: pass
            return
        if cb=="alliance_disband":
            name,info=get_al(adata,uid)
            if not name or info["leader"]!=uid: return await bot_instance.send_message(cid,"❌ فقط رهبر می‌تواند منحل کند!")
            for m in info["members"]:
                if m in adata["user_alliance"]: del adata["user_alliance"][m]
            if name in adata["alliances"]: del adata["alliances"][name]
            save_alliance(adata)
            await bot_instance.send_message(cid,f"❌ اتحاد {name} منحل شد.",chat_keypad=get_main_menu())
            for m in info["members"]:
                try: await bot_instance.send_message(m,f"❌ اتحاد {name} توسط رهبر منحل شد.")
                except: pass
            return
        if cb=="attack":
            if not any(i.get("owner")==uid for i in countries.values()): return await bot_instance.send_message(cid,"❌ کشور ندارید!",chat_keypad=get_main_menu())
            await bot_instance.send_message(cid,"🎯 هدف:",chat_keypad=get_attack_countries_kb(countries,0)); return
        if cb and cb.startswith("attack_page_"):
            page=int(cb.replace("attack_page_",""))
            await bot_instance.send_message(cid,"🎯 هدف:",chat_keypad=get_attack_countries_kb(countries,page)); return
        if cb and cb.startswith("attack_"):
            target=cb.replace("attack_","")
            eq=data.get("user_eq",{}).get(uid,{}); packs=data.get("user_packs",{}).get(uid,[])
            await bot_instance.send_message(cid,"🔸 تجهیزات:",chat_keypad=get_attack_eq_kb(eq,packs,target)); return
        if cb and cb.startswith("eq_"):
            parts=cb.replace("eq_","").split("_",1)
            if len(parts)<2: return
            target,eq_name=parts[0],parts[1]
            if eq_name not in EQUIP: return await bot_instance.send_message(cid,"❌ تجهیزات نامعتبر!")
            max_cnt=totaleq(data,uid).get(eq_name,0)
            if max_cnt==0: return await bot_instance.send_message(cid,"❌ موجود نیست!")
            await bot_instance.send_message(cid,f"🎯 تعداد {eq_name}: {fn(max_cnt)}",chat_keypad=get_attack_amt_kb(target,eq_name,max_cnt)); return
        if cb and cb.startswith("amt_"):
            parts=cb.replace("amt_","").split("_")
            if len(parts)<3: return
            await do_attack(bot_instance,cid,data,countries,uid,parts[0],parts[1],int(parts[2])); return
        if cb and cb.startswith("custom_"):
            parts=cb.replace("custom_","").split("_",1)
            if len(parts)<2: return
            user_states[cid]={"wait_custom":True,"target":parts[0],"eq":parts[1]}
            await bot_instance.send_message(cid,f"✏️ تعداد {parts[1]}:",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("wait_custom"):
            try:
                amt=int(text)
                if amt<=0: return await bot_instance.send_message(cid,"❌ تعداد باید مثبت باشد.")
                target=user_states[cid]["target"]; eq_name=user_states[cid]["eq"]
                if eq_name not in EQUIP: return await bot_instance.send_message(cid,"❌ تجهیزات نامعتبر!")
                max_cnt=totaleq(data,uid).get(eq_name,0)
                if amt>max_cnt: return await bot_instance.send_message(cid,f"❌ حداکثر: {fn(max_cnt)}")
                await do_attack(bot_instance,cid,data,countries,uid,target,eq_name,amt)
                user_states[cid]={}
            except: await bot_instance.send_message(cid,"❌ عدد معتبر!")
            return
        if cb=="buy_country":
            await bot_instance.send_message(cid,"🌍 انتخاب کشور:",chat_keypad=get_countries_kb(countries,0)); return
        if cb and cb.startswith("countries_page_"):
            page=int(cb.replace("countries_page_",""))
            await bot_instance.send_message(cid,"🌍 انتخاب کشور:",chat_keypad=get_countries_kb(countries,page)); return
        if cb and cb.startswith("country_"):
            code=cb.replace("country_","")
            info=countries.get(code)
            if not info or info.get("owner"): return await bot_instance.send_message(cid,"❌ نامعتبر!")
            if any(i.get("owner")==uid for i in countries.values()): return await bot_instance.send_message(cid,"❌ قبلاً کشور دارید!")
            data["users"][uid]["coins"]=get_coins(data,uid)+1000
            countries[code]["owner"]=uid; data["users"][uid]["has_country"]=True
            countries[code].update({"population":1_000_000,"satisfaction":100,"inflation":0,"tax_rate":10,"last_tax_date":None,"last_welfare_date":date.today().isoformat(),"economy_created":datetime.now().isoformat(),"last_economy_update":date.today().isoformat()})
            save_data(data); save_countries(countries)
            await bot_instance.send_message(cid,f"🎉 کشور {info['flag']} {info['name']} تصرف شد!\n💵 ۱,۰۰۰ دلار",chat_keypad=get_main_menu()); return
        if cb=="buy_single":
            await bot_instance.send_message(cid,"🎯 تجهیزات:\nاقلام دارای علامت ⛔ در حال حاضر تحت تحریم تجهیزات هستند.",chat_keypad=get_single_eq_kb(uid,data,countries)); return
        if cb and cb.startswith("buyeq_"):
            eq_name=cb.replace("buyeq_","")
            if eq_name not in EQUIP: return await bot_instance.send_message(cid,"❌ نامعتبر!")
            if equipment_is_embargoed(data, uid, eq_name):
                active = active_sanctions(data, uid, "equipment")[0]
                expiry = str(active.get("until", ""))[:16].replace("T", " ")
                return await bot_instance.send_message(cid, f"⛔ خرید {eq_name} ممنوع است؛ این تجهیز تحت تحریم قرار دارد.\n⏳ پایان تحریم: {expiry}", chat_keypad=get_single_eq_kb(uid,data,countries))
            price=equipment_purchase_price(data, countries, uid, eq_name)
            user_coins=get_coins(data,uid)
            if user_coins<price:
                return await bot_instance.send_message(cid,f"❌ دلار کافی نیست! ({fn(price)})",chat_keypad=get_single_eq_kb(uid,data,countries))
            data["users"][uid]["coins"]=user_coins-price
            inventory=data.setdefault("user_eq",{}).setdefault(uid,{})
            inventory[eq_name]=int(inventory.get(eq_name,0))+1
            user_states[cid]={}
            save_data(data)
            await bot_instance.send_message(cid,f"✅ {eq_name} خریداری شد!\n💵 هزینه: {fn(price)}\n💰 موجودی: {fn(get_coins(data,uid))}",chat_keypad=get_single_eq_kb(uid,data,countries)); return
        if cb=="equipment_shop":
            await bot_instance.send_message(cid,"🛒 فروشگاه پک‌ها\nبرای خرید دلار، درخواست مقدار دلخواه ثبت کنید.",chat_keypad=get_shop_menu(uid,data)); return
        if cb=="buy_coins_request":
            user_states[cid]={"coin_purchase_amount":True}
            await bot_instance.send_message(cid,"💵 مقدار دلار موردنظر را وارد کنید تا درخواست برای ادمین ارسال شود:",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("coin_purchase_amount"):
            try:
                amount=int(text.strip().replace(",","").replace("٬",""))
                if amount<=0 or amount>100000000: raise ValueError()
                req=create_purchase_request(data,uid,"coins",amount=amount)
                await send_many(bot_instance,ADMINS,f"💵 درخواست خرید دلار\nشناسه سفارش: {req['id']}\nکاربر: {uid}\nمقدار: {fn(amount)} دلار\nبرای هماهنگی پرداخت به کاربر پیام دهید؛ پس از دریافت وجه، از پنل سفارش‌ها تأیید کنید.")
                user_states[cid]={}
                await bot_instance.send_message(cid,f"✅ درخواست خرید {fn(amount)} دلار ثبت شد.\nشناسه: {req['id']}\nبرای هماهنگی پرداخت به {ADMIN_USERNAME} پیام دهید.",chat_keypad=get_main_menu()); return
            except Exception:
                await bot_instance.send_message(cid,"❌ مقدار معتبر نیست؛ فقط عدد مثبت وارد کنید.",chat_keypad=get_cancel()); return

        if cb=="restore_country_request":
            snapshot=data.get("destroyed_country_snapshots",{}).get(uid)
            if not snapshot: return await bot_instance.send_message(cid,"❌ اطلاعات کشور نابودشده‌ای برای بازیابی پیدا نشد.")
            user_states[cid]={"request_restore_country":True}
            await bot_instance.send_message(cid,"♻️ درخواست بازیابی کشور با هزینه اعلام‌شده ۱۰۰ هزار تومان ثبت می‌شود. برای تأیید، عبارت «تأیید درخواست» را بفرستید.",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("request_restore_country") and text.strip()=="تأیید درخواست":
            snapshot=data.get("destroyed_country_snapshots",{}).get(uid)
            if not snapshot: user_states[cid]={}; return await bot_instance.send_message(cid,"❌ snapshot موجود نیست.")
            req=create_purchase_request(data,uid,"country_restore",price_toman=100000)
            await send_many(bot_instance,ADMINS,f"♻️ درخواست بازیابی کشور\nشناسه سفارش: {req['id']}\nکاربر: {uid}\nکشور: {snapshot.get('country',{}).get('name','?')} ({snapshot.get('code')})\nمبلغ: ۱۰۰,۰۰۰ تومان\nبرای تأیید از پنل سفارش‌ها اقدام کنید.")
            user_states[cid]={}; return await bot_instance.send_message(cid,"✅ درخواست برای ادمین ارسال شد. بازیابی فقط پس از تأیید ادمین انجام می‌شود.",chat_keypad=get_main_menu())
        for pn in PACKS:
            if cb==f"shop_{pn}":
                items=PACKS[pn][3] if len(PACKS[pn])>3 else {}
                embargoed_items=sorted(set(items) & SANCTIONED_EQUIPMENT)
                if embargoed_items and active_sanctions(data, uid, "equipment"):
                    return await bot_instance.send_message(cid,
                        "⛔ این پک به‌دلیل تحریم تجهیزات قابل خرید نیست.\n"
                        "اقلام تحریم‌شده داخل پک: " + "، ".join(embargoed_items[:10]) +
                        "\nتا پایان تحریم امکان دریافت این تجهیزات را ندارید.",
                        chat_keypad=get_shop_menu(uid,data))
                preview=" | ".join(f"{k}×{v}" for k,v in list(items.items())[:5])
                await bot_instance.send_message(cid,f"📦 {pn}\n💰 {fn(PACKS[pn][0])} تومان\n✨ تقویت سریع‌تر ارتش و پیشرفت در بازی\n🧰 {preview}\n\nبرای خرید و دریافت راهنمای پرداخت به {ADMIN_USERNAME} پیام دهید."); return
        if cb=="send_message":
            if not any(i.get("owner")==uid for i in countries.values()): return await bot_instance.send_message(cid,"❌ کشور ندارید!")
            user_states[cid]={"wait_msg":True}
            await bot_instance.send_message(cid,"📨 بیانیه:",chat_keypad=get_cancel()); return
        if user_states.get(cid,{}).get("wait_msg"):
            my_country=next((i for i in countries.values() if i.get("owner")==uid),None)
            if my_country:
                today=date.today().isoformat()
                data["users"][uid].setdefault("daily_statements",{})
                cnt=data["users"][uid]["daily_statements"].get(today,0)
                if cnt>=30: return await bot_instance.send_message(cid,"❌ محدودیت ۳۰ بیانیه!")
                data["users"][uid]["daily_statements"][today]=cnt+1
                addc(data,uid,50); save_data(data)
                full_id=gid(msg,uid)
                framed=mf(text,title=f"{my_country['flag']} {my_country['name']}",icon="📨")
                final=f"{framed}\n\n👤 {full_id}\n💵 +۵۰ دلار"
                recipients = [u2 for u2 in data["users"] if u2 != uid]
                count = await send_many(bot_instance, recipients, final)
                await bot_instance.send_message(cid,f"✅ بیانیه به {count} نفر ارسال شد!",chat_keypad=get_main_menu())
            user_states[cid]={}; return
        if cb=="top_owners":
            tops=[]
            for c,i in countries.items():
                if i.get("owner"):
                    own=i["owner"]; pwr=power(data,own)
                    own_name="🤖 ربات" if own=="BOT_AI" else data["users"].get(own,{}).get("username",own[:15])
                    tops.append({"flag":i["flag"],"name":i["name"],"power":pwr,"damage":i.get("damage_taken",0),"owner":own_name,"uid":own,"is_leader":False})
            tops.sort(key=lambda x:x["power"],reverse=True)
            txt="🏆 رتبه‌بندی:\n\n"; medals=["🥇","🥈","🥉","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
            for idx,t in enumerate(tops[:10]):
                dmg=f" | 💥 {fn(t['damage'])}" if t["damage"]>0 else ""
                txt+=f"{medals[idx]} {t['flag']} {t['name']} | 👤 {t['owner']} | 🆔 `{t['uid']}` | ⚔️ {fn(t['power'])}{dmg}\n"
            await bot_instance.send_message(cid,txt); return


    except Exception as e:
        logger.error(f"Unhandled error in handler: {e}\n{traceback.format_exc()}")
        try:
            await bot_instance.send_message(cid, "❌ خطایی رخ داد. لطفاً دوباره تلاش کنید.")
        except:
            pass


@bot.on_callback()
@bot.on_message()
async def handler(bot_instance:Robot,msg:Message):
    # Keep the dispatcher responsive: never serialize every user's full request behind
    # the long-running combat/AI lock. Button routing is normalized inside _handler_body.
    return await _handler_body(bot_instance, msg)


async def bot_ai_scheduler():
    """اجرای مستقل مدیر هوشمند؛ حتی وقتی هیچ بازیکنی پیام نمی‌دهد."""
    while True:
        try:
            # Never hold the gameplay lock during the AI network request:
            # otherwise every button/message waits for the external API timeout.
            current_data, current_countries = await asyncio.gather(
                asyncio.to_thread(load_data),
                asyncio.to_thread(load_countries)
            )
            await bot_ai(bot, current_data, current_countries)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error("خطای زمان‌بند مدیر هوشمند: %s\n%s", exc, traceback.format_exc())
        await asyncio.sleep(60)


async def main():
    while True:
        scheduler_task = asyncio.create_task(bot_ai_scheduler())
        try:
            logger.info("ربات در حال اجرا...")
            await bot.run()
            logger.warning("bot.run returned; restarting after 5 seconds.")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("ربات به صورت دستی متوقف شد.")
            break
        except Exception as e:
            logger.error(f"ربات با خطا متوقف شد: {e}\n{traceback.format_exc()}")
            logger.info("تلاش برای راه‌اندازی مجدد در ۵ ثانیه...")
            await asyncio.sleep(5)
        finally:
            scheduler_task.cancel()
            try:
                await scheduler_task
            except asyncio.CancelledError:
                pass

if __name__=="__main__":
    if not BOT_TOKEN:
        raise RuntimeError("توکن ربات در ابتدای فایل وارد نشده است.")
    if not ADMIN_PASSWORD:
        raise RuntimeError("رمز پنل ادمین در ابتدای فایل وارد نشده است.")
    os_system('cls' if os_name=='nt' else 'clear')
    load_data(); load_countries(); load_un(); load_alliance(); load_bot_status()
    print("🚀 ربات جنگ جهانی با ۱۵۰ کشور در حال اجراست...\n")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 ربات متوقف شد")
