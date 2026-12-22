#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نور ديزاد — بوت قرآن وذكر لخوادم Discord (الإصدار الاحترافي الثاني)
- آية كل صباح (08:00 بتوقيت الجزائر افتراضيًا) مع التفسير وتلاوة السديس
- أذكار تلقائية صباحًا ومساءً، رسالة الجمعة، تنبيه قبل الصلاة
- أوامر: آية، سورة، بحث، حديث، أسماء الله، أذكار، تسبيح، ختمة،
  صلاة، تنبيه الصلاة، تقويم هجري، دعاء، اختبار، صدارة، إعداد، مساعدة
التوكن يُقرأ من متغير البيئة DISCORD_TOKEN أو ملف .env بجانب هذا الملف.
لا تضع التوكن في أي محادثة.
"""
import asyncio
import datetime
import json
import os
import random
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import discord
from aiohttp import web
from discord import app_commands
from discord.ext import tasks

BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "guilds.json"
TZ = ZoneInfo("Africa/Algiers")
EMERALD = 0x047857
GREEN = 0x059669
GOLD = 0xD97706
FOOTER = "نور ديزاد 🕌"
TOTAL_PAGES = 604

DAILY_VERSES = [
    "2:152", "2:153", "2:186", "2:286", "3:139", "3:160", "13:28", "14:7",
    "16:97", "20:114", "29:69", "33:41", "39:53", "40:60", "55:13", "65:3",
    "94:5", "94:6", "112:1", "36:58", "67:1", "18:10", "21:87", "7:156",
    "2:45", "3:200", "8:46", "11:88", "12:87", "25:74", "28:24", "31:17",
    "49:13", "57:4", "64:11", "73:8", "87:14", "93:3", "96:1", "103:2",
]

ADHKAR_SABAH = [
    "أصبحنا وأصبح الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير.",
    "اللهم بك أصبحنا وبك أمسينا وبك نحيا وبك نموت وإليك النشور.",
    "رضيت بالله ربًا، وبالإسلام دينًا، وبمحمد ﷺ نبيًا. (ثلاث مرات)",
    "سبحان الله وبحمده. (مائة مرة)",
    "بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء وهو السميع العليم. (ثلاث مرات)",
    "اللهم إني أصبحت أشهدك وأشهد حملة عرشك وملائكتك وجميع خلقك أنك أنت الله لا إله إلا أنت وحدك لا شريك لك وأن محمدًا عبدك ورسولك. (أربع مرات)",
]
ADHKAR_MASA = [
    "أمسينا وأمسى الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير.",
    "اللهم بك أمسينا وبك أصبحنا وبك نحيا وبك نموت وإليك المصير.",
    "أعوذ بكلمات الله التامات من شر ما خلق. (ثلاث مرات)",
    "رضيت بالله ربًا، وبالإسلام دينًا، وبمحمد ﷺ نبيًا. (ثلاث مرات)",
    "سبحان الله وبحمده. (مائة مرة)",
    "بسم الله الذي لا يضر مع اسمه شيء في الأرض ولا في السماء وهو السميع العليم. (ثلاث مرات)",
]
DUAS = [
    "اللهم إني أسألك علمًا نافعًا، ورزقًا طيبًا، وعملًا متقبلًا.",
    "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار.",
    "اللهم أعني على ذكرك وشكرك وحسن عبادتك.",
    "يا مقلب القلوب ثبت قلبي على دينك.",
    "اللهم ارزقني حبك وحب من يحبك وحب عمل يقربني إلى حبك.",
    "رب اشرح لي صدري ويسر لي أمري واحلل عقدة من لساني يفقهوا قولي.",
    "اللهم اغفر لي ولوالدي وللمؤمنين والمؤمنات الأحياء منهم والأموات.",
    "اللهم آت نفسي تقواها، وزكها أنت خير من زكاها، أنت وليها ومولاها.",
]
HADITHS = [
    ("إنما الأعمال بالنيات، وإنما لكل امرئ ما نوى", "متفق عليه"),
    ("خيركم من تعلم القرآن وعلمه", "رواه البخاري"),
    ("الطهور شطر الإيمان، والحمد لله تملأ الميزان", "رواه مسلم"),
    ("من صلى البردين دخل الجنة", "متفق عليه"),
    ("أحب الأعمال إلى الله أدومها وإن قل", "متفق عليه"),
    ("الدين النصيحة", "رواه مسلم"),
    ("لا يؤمن أحدكم حتى يحب لأخيه ما يحب لنفسه", "متفق عليه"),
    ("الكلمة الطيبة صدقة", "متفق عليه"),
    ("من غدا إلى المسجد أو راح أعد الله له في الجنة نزلًا كلما غدا أو راح", "متفق عليه"),
    ("اقرؤوا القرآن فإنه يأتي يوم القيامة شفيعًا لأصحابه", "رواه مسلم"),
    ("مثل المؤمن الذي يقرأ القرآن كالأترجة طعمها طيب وريحها طيب", "متفق عليه"),
    ("من قرأ حرفًا من كتاب الله فله به حسنة، والحسنة بعشر أمثالها", "رواه الترمذي"),
    ("سبعة يظلهم الله في ظله يوم لا ظل إلا ظله", "متفق عليه"),
    ("المسلم من سلم المسلمون من لسانه ويده", "متفق عليه"),
    ("اتق الله حيثما كنت، وأتبع السيئة الحسنة تمحها، وخالق الناس بخلق حسن", "رواه الترمذي"),
    ("من صام رمضان إيمانًا واحتسابًا غفر له ما تقدم من ذنبه", "متفق عليه"),
]
WILAYAS = ["الجزائر", "وهران", "قسنطينة", "سطيف", "عنابة", "البليدة",
           "تلمسان", "ورقلة", "بجاية", "مستغانم", "الأغواط", "غرداية"]
WILAYA_EN = {"الجزائر": "Algiers", "وهران": "Oran", "قسنطينة": "Constantine",
             "سطيف": "Setif", "عنابة": "Annaba", "البليدة": "Blida",
             "تلمسان": "Tlemcen", "ورقلة": "Ouargla", "بجاية": "Bejaia",
             "مستغانم": "Mostaganem", "الأغواط": "Laghouat", "غرداية": "Ghardaia"}
PRAYERS = [("الفجر", "Fajr"), ("الظهر", "Dhuhr"), ("العصر", "Asr"),
           ("المغرب", "Maghrib"), ("العشاء", "Isha")]

SURAH_NAMES = [
    "الفاتحة", "البقرة", "آل عمران", "النساء", "المائدة", "الأنعام", "الأعراف",
    "الأنفال", "التوبة", "يونس", "هود", "يوسف", "الرعد", "إبراهيم", "الحجر",
    "النحل", "الإسراء", "الكهف", "مريم", "طه", "الأنبياء", "الحج", "المؤمنون",
    "النور", "الفرقان", "الشعراء", "النمل", "القصص", "العنكبوت", "الروم",
    "لقمان", "السجدة", "الأحزاب", "سبأ", "فاطر", "يس", "الصافات", "ص",
    "الزمر", "غافر", "فصلت", "الشورى", "الزخرف", "الدخان", "الجاثية",
    "الأحقاف", "محمد", "الفتح", "الحجرات", "ق", "الذاريات", "الطور", "النجم",
    "القمر", "الرحمن", "الواقعة", "الحديد", "المجادلة", "الحشر", "الممتحنة",
    "الصف", "الجمعة", "المنافقون", "التغابن", "الطلاق", "التحريم", "الملك",
    "القلم", "الحاقة", "المعارج", "نوح", "الجن", "المزمل", "المدثر",
    "القيامة", "الإنسان", "المرسلات", "النبأ", "النازعات", "عبس", "التكوير",
    "الانفطار", "المطففين", "الانشقاق", "البروج", "الطارق", "الأعلى",
    "الغاشية", "الفجر", "البلد", "الشمس", "الليل", "الضحى", "الشرح",
    "التين", "العلق", "القدر", "البينة", "الزلزلة", "العاديات", "القارعة",
    "التكاثر", "العصر", "الهمزة", "الفيل", "قريش", "الماعون", "الكوثر",
    "الكافرون", "النصر", "المسد", "الإخلاص", "الفلق", "الناس",
]

# أسماء الله الحسنى التسعة والتسعون مع معانٍ مختصرة
NAMES_99 = [
    ("الرحمن", "واسع الرحمة بكل خلقه"), ("الرحيم", "المنعم على عباده المؤمنين"),
    ("الملك", "المتصرف في ملكه كيف يشاء"), ("القدوس", "المنزه عن كل نقص"),
    ("السلام", "السالم من كل عيب، ومسلّم عباده"), ("المؤمن", "المصدّق وعده، ومؤمّن خلقه"),
    ("المهيمن", "الرقيب الحافظ على كل شيء"), ("العزيز", "الغالب الذي لا يُقهر"),
    ("الجبار", "العالي القاهر، وجابر الكسير"), ("المتكبر", "المتعالي عن صفات الخلق"),
    ("الخالق", "المبدع للخلق من العدم"), ("البارئ", "المنشئ للخلق بلا مثال"),
    ("المصور", "المصوّر خلقه كيف يشاء"), ("الغفار", "كثير المغفرة لعباده"),
    ("القهار", "الغالب لكل شيء"), ("الوهاب", "كثير العطاء بلا عوض"),
    ("الرزاق", "المتكفل بأرزاق العباد"), ("الفتاح", "الحاكم بين عباده، وفاتح أبواب الرحمة"),
    ("العليم", "المحيط علمه بكل شيء"), ("القابض", "يقبض الرزق بحكمته"),
    ("الباسط", "يبسط الرزق لمن يشاء"), ("الخافض", "يخفض الجبارين"),
    ("الرافع", "يرفع المؤمنين بالطاعات"), ("المعز", "يهب العزة لمن يشاء"),
    ("المذل", "يذل من يشاء بعدله"), ("السميع", "الذي يسمع كل شيء"),
    ("البصير", "الذي يرى كل شيء"), ("الحكم", "العدل في قضائه"),
    ("العدل", "المنزه عن الظلم"), ("اللطيف", "الرفيق بعباده، الخبير بدقائق الأمور"),
    ("الخبير", "العالم ببواطن الأمور"), ("الحليم", "لا يعجل بالعقوبة"),
    ("العظيم", "ذو العظمة والجلال"), ("الغفور", "الساتر لذنوب عباده المتجاوز عنها"),
    ("الشكور", "يجازي على العمل القليل بالكثير"), ("العلي", "المتعالي فوق خلقه"),
    ("الكبير", "الأكبر من كل شيء"), ("الحفيظ", "الحافظ لكل شيء"),
    ("المقيت", "الموصل لكل مخلوق رزقه"), ("الحسيب", "الكافي عباده، والمحاسب لهم"),
    ("الجليل", "ذو الجلال والعظمة"), ("الكريم", "كثير الخير والعطاء"),
    ("الرقيب", "المطلع على كل شيء"), ("المجيب", "الذي يجيب دعاء من دعاه"),
    ("الواسع", "واسع العلم والرحمة والرزق"), ("الحكيم", "المحكم لخلقه وأمره"),
    ("الودود", "المحب لعباده الصالحين"), ("المجيد", "واسع الكرم والشرف"),
    ("الباعث", "باعث الرسل، وباعث الخلق يوم القيامة"), ("الشهيد", "الحاضر الذي لا يغيب عنه شيء"),
    ("الحق", "الثابت الذي لا يزول"), ("الوكيل", "المتكفل بأمور عباده"),
    ("القوي", "كامل القدرة"), ("المتين", "شديد القوة الذي لا ينقطع"),
    ("الولي", "الناصر المتولي أمور عباده"), ("الحميد", "المستحق للحمد والثناء"),
    ("المحصي", "الذي أحصى كل شيء عددًا"), ("المبدئ", "الذي بدأ الخلق"),
    ("المعيد", "الذي يعيد الخلق بعد الموت"), ("المحيي", "واهب الحياة"),
    ("المميت", "المقدر الموت على خلقه"), ("الحي", "كامل الحياة الذي لا يموت"),
    ("القيوم", "القائم بنفسه المقيم لغيره"), ("الواجد", "الغني الذي لا يفتقر"),
    ("الماجد", "واسع الكرم والشرف"), ("الواحد", "المتفرد بالألوهية"),
    ("الأحد", "المتفرد بكل كمال، لا شريك له"),
    ("الصمد", "السيد الذي يُقصد في الحوائج"), ("القادر", "كامل القدرة على كل شيء"),
    ("المقتدر", "التام القدرة الذي لا يمتنع عليه شيء"), ("المقدم", "يقدم من يشاء بفضله"),
    ("المؤخر", "يؤخر من يشاء بعدله"), ("الأول", "الذي ليس قبله شيء"),
    ("الآخر", "الذي ليس بعده شيء"), ("الظاهر", "الذي ليس فوقه شيء"),
    ("الباطن", "الذي ليس دونه شيء، العالم بالخفايا"), ("الوالي", "المالك للأشياء المتصرف فيها"),
    ("المتعالي", "المنزه عن صفات المخلوقين"), ("البر", "كثير الإحسان واللطف بعباده"),
    ("التواب", "الذي يقبل توبة عباده"), ("المنتقم", "الذي ينتقم ممن عصاه بعدله"),
    ("العفو", "الذي يمحو السيئات ويتجاوز عنها"), ("الرؤوف", "شديد الرحمة بعباده"),
    ("مالك الملك", "المتصرف في ملكه كيف يشاء"), ("ذو الجلال والإكرام", "المستحق للإجلال والإكرام"),
    ("المقسط", "العدل في حكمه"), ("الجامع", "الذي يجمع الخلق ليوم الحساب"),
    ("الغني", "المستغني عن كل شيء"), ("المغني", "الذي يغني من يشاء من عباده"),
    ("المانع", "الذي يمنع العطاء عمن يشاء بحكمته"), ("الضار", "المقدر للضر بحكمته"),
    ("النافع", "المقدر للنفع لمن يشاء"), ("النور", "نور السماوات والأرض وهادي أهلهما"),
    ("الهادي", "الذي يهدي من يشاء إلى الحق"), ("البديع", "المبدع للخلق على غير مثال"),
    ("الباقي", "الدائم الذي لا يفنى"), ("الوارث", "الباقي بعد فناء خلقه"),
    ("الرشيد", "المرشد خلقه إلى مصالحهم"), ("الصبور", "الذي لا يعجل بالعقوبة على العصاة"),
]

# أسئلة الاختبار: (السؤال، الخيارات، رقم الإجابة الصحيحة)
QUIZ = [
    ("ما أطول سورة في القرآن؟", ["آل عمران", "البقرة", "النساء", "المائدة"], 1),
    ("كم عدد سور القرآن الكريم؟", ["110", "114", "120", "99"], 1),
    ("ما أول سورة نزلت؟", ["الفاتحة", "المدثر", "العلق", "القلم"], 2),
    ("في أي شهر نزل القرآن؟", ["شعبان", "رمضان", "محرم", "ذو الحجة"], 1),
    ("ما السورة التي تسمى قلب القرآن؟", ["الكهف", "يس", "الملك", "الرحمن"], 1),
    ("كم عدد أجزاء القرآن؟", ["20", "25", "30", "40"], 2),
    ("ما السورة التي لا تبدأ بالبسملة؟", ["الأنفال", "التوبة", "يونس", "هود"], 1),
    ("من النبي الملقب بكليم الله؟", ["إبراهيم", "موسى", "عيسى", "نوح"], 1),
    ("ما أعظم آية في القرآن؟", ["آية الكرسي", "خواتيم البقرة", "أول الكهف", "أول يس"], 0),
    ("كم لبث أهل الكهف نائمين؟", ["100 سنة", "200 سنة", "309 سنين", "40 سنة"], 2),
    ("ما السورة التي ذكرت فيها البسملة مرتين؟", ["النمل", "القصص", "العنكبوت", "الروم"], 0),
    ("من أول من أسلم من الرجال؟", ["عمر بن الخطاب", "أبو بكر الصديق", "علي بن أبي طالب", "عثمان بن عفان"], 1),
    ("ما اسم أم النبي إسماعيل عليه السلام؟", ["سارة", "هاجر", "آسية", "مريم"], 1),
    ("في أي سورة وردت قصة أصحاب الفيل؟", ["قريش", "الفيل", "الهمزة", "العصر"], 1),
    ("كم عدد أبواب الجنة؟", ["7", "8", "9", "10"], 1),
    ("ما السورة التي تعدل ثلث القرآن؟", ["الفلق", "الناس", "الإخلاص", "الكوثر"], 2),
    ("من النبي الذي ابتلعه الحوت؟", ["يونس", "أيوب", "يعقوب", "يوسف"], 0),
    ("ما أول مسجد أسس على التقوى؟", ["المسجد الحرام", "مسجد قباء", "المسجد الأقصى", "المسجد النبوي"], 1),
    ("كم مرة ذكر اسم محمد ﷺ في القرآن؟", ["4 مرات", "10 مرات", "25 مرة", "مرة واحدة"], 0),
    ("ما السورة الملقبة بعروس القرآن؟", ["الواقعة", "الرحمن", "الحديد", "الحشر"], 1),
    ("من الصحابي الملقب بسيف الله المسلول؟", ["حمزة بن عبد المطلب", "خالد بن الوليد", "سعد بن أبي وقاص", "الزبير بن العوام"], 1),
    ("في أي عام كانت الهجرة النبوية؟", ["1 هـ", "2 هـ", "5 هـ", "10 هـ"], 0),
    ("ما اسم ملك الموت؟", ["جبريل", "ميكائيل", "إسرافيل", "ملك الموت"], 3),
    ("كم عدد كلمات أول ما نزل من القرآن؟", ["5 كلمات", "10 كلمات", "3 كلمات", "7 كلمات"], 0),
]

TASBIH = ["سبحان الله", "الحمد لله", "الله أكبر"]


def load_token() -> str:
    token = os.environ.get("DISCORD_TOKEN", "").strip()
    if not token and (BASE / ".env").exists():
        for line in (BASE / ".env").read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DISCORD_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
    return token


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(cfg, dict):
                cfg.setdefault("users", {})
                return cfg
        except json.JSONDecodeError:
            pass
    return {"users": {}}


def save_config(cfg: dict) -> None:
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "NoorDZ-Bot/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


async def fetch_json(url: str) -> dict:
    return await asyncio.to_thread(http_json, url)


def make_embed(title: str, description: str = "", color: int = EMERALD) -> discord.Embed:
    """بطاقة موحدة الهوية: زمردي/ذهبي، صورة البوت، وتذييل ثابت."""
    embed = discord.Embed(title=title, description=description, color=color)
    user = globals().get("bot") and bot.user
    if user:
        embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=FOOTER)
    return embed


def progress_bar(done: int, total: int, width: int = 20) -> str:
    done = max(0, min(done, total))
    filled = round(width * done / total) if total else 0
    return "█" * filled + "░" * (width - filled)


def days_until_ramadan(hijri_month: int, hijri_day: int) -> int:
    """تقدير الأيام المتبقية لرمضان من التاريخ الهجري (شهر رمضان = 9)."""
    if hijri_month == 9:
        return 0
    months_left = (9 - hijri_month) % 12
    return max(0, round(months_left * 29.53) - hijri_day)


def normalize_ar(text: str) -> str:
    text = text.strip().replace("سورة", "").strip()
    for a, b in [("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")]:
        text = text.replace(a, b)
    return text.removeprefix("ال")


def find_surah(query: str) -> int | None:
    q = query.strip()
    if q.isdigit() and 1 <= int(q) <= 114:
        return int(q)
    nq = normalize_ar(q)
    for i, name in enumerate(SURAH_NAMES, 1):
        if normalize_ar(name) == nq:
            return i
    return None


async def fetch_verse(ref: str) -> dict:
    def _get():
        text = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/quran-uthmani")["data"]
        audio = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/ar.abdurrahmaansudais")["data"]
        tafsir = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/ar.muyassar")["data"]
        return {"ref": ref, "text": text["text"], "surah": text["surah"]["name"],
                "number": text["numberInSurah"], "audio": audio.get("audio", ""),
                "tafsir": tafsir["text"]}
    return await asyncio.to_thread(_get)


def verse_embed(v: dict, title: str = "🌿 آية اليوم") -> discord.Embed:
    embed = make_embed(title, f"﴿{v['text']}﴾")
    embed.set_footer(text=f"{v['surah']} · الآية {v['number']} · {FOOTER}")
    return embed


def adhkar_embed(morning: bool) -> discord.Embed:
    items = ADHKAR_SABAH if morning else ADHKAR_MASA
    title = "🌅 أذكار الصباح" if morning else "🌙 أذكار المساء"
    embed = make_embed(title, "\n\n".join(f"• {x}" for x in items))
    embed.set_footer(text=f"{FOOTER} · تقبل الله منا ومنكم")
    return embed


class VerseView(discord.ui.View):
    def __init__(self, verse: dict):
        super().__init__(timeout=None)
        self.verse = verse
        if verse.get("audio"):
            self.add_item(discord.ui.Button(
                label="🔊 تلاوة السديس", style=discord.ButtonStyle.link, url=verse["audio"]))

    @discord.ui.button(label="📖 التفسير", style=discord.ButtonStyle.success)
    async def tafsir(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = make_embed(
            f"📖 تفسير {self.verse['surah']} · الآية {self.verse['number']}",
            self.verse["tafsir"][:4000], GOLD)
        embed.set_footer(text=f"التفسير الميسر · {FOOTER}")
        await interaction.response.send_message(embed=embed, ephemeral=True)


class NamesView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=300)
        self.user_id = user_id

    @discord.ui.button(label="🔄 اسم آخر", style=discord.ButtonStyle.success)
    async def another(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=name_embed(), view=self)


def name_embed() -> discord.Embed:
    name, meaning = random.choice(NAMES_99)
    return make_embed(f"✨ {name}", f"**{name}**: {meaning}\n\n"
                      "قال تعالى: ﴿وَلِلَّهِ الْأَسْمَاءُ الْحُسْنَىٰ فَادْعُوهُ بِهَا﴾", GOLD)


class TasbihView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=600)
        self.user_id = user_id
        self.index = 0
        self.count = 0
        self.total = 0

    def embed(self) -> discord.Embed:
        return make_embed("📿 المسبحة", f"## {TASBIH[self.index]}\n"
                          f"العدد: **{self.count}** / 33 · المجموع: **{self.total}**", GOLD)

    async def _guard(self, interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "📿 هذه مسبحة صاحبها، افتح مسبحتك بأمر /تسبيح", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="📿 سبّح", style=discord.ButtonStyle.success)
    async def count_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._guard(interaction):
            return
        self.count += 1
        self.total += 1
        if self.count >= 33:
            self.count = 0
            self.index = (self.index + 1) % len(TASBIH)
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="↺ تصفير", style=discord.ButtonStyle.secondary)
    async def reset_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._guard(interaction):
            return
        self.index = self.count = self.total = 0
        await interaction.response.edit_message(embed=self.embed(), view=self)


class KhatmaView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=600)
        self.user_id = user_id

    def page(self) -> int:
        return bot.config["users"].get(str(self.user_id), {}).get("khatma_page", 1)

    def embed(self) -> discord.Embed:
        page = self.page()
        juz = min(30, (page - 1) // 20 + 1)
        pct = round(page / TOTAL_PAGES * 100)
        return make_embed("📖 ختمتي", f"الصفحة **{page}** من {TOTAL_PAGES} · الجزء **{juz}**\n"
                          f"`{progress_bar(page, TOTAL_PAGES)}` {pct}%\n"
                          "واصل يا بطل، صفحة بعد صفحة تختم بإذن الله 🌿")

    async def _move(self, interaction, delta: int):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "📖 هذه ختمة صاحبها، افتح ختمتك بأمر /ختمة", ephemeral=True)
            return
        user = bot.config["users"].setdefault(str(self.user_id), {})
        user["khatma_page"] = max(1, min(TOTAL_PAGES, self.page() + delta))
        save_config(bot.config)
        await interaction.response.edit_message(embed=self.embed(), view=self)

    @discord.ui.button(label="➕ صفحة", style=discord.ButtonStyle.success)
    async def plus(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._move(interaction, 1)

    @discord.ui.button(label="➕ 5 صفحات", style=discord.ButtonStyle.primary)
    async def plus5(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._move(interaction, 5)

    @discord.ui.button(label="↺ ختمة جديدة", style=discord.ButtonStyle.secondary)
    async def reset(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "📖 هذه ختمة صاحبها، افتح ختمتك بأمر /ختمة", ephemeral=True)
            return
        bot.config["users"].setdefault(str(self.user_id), {})["khatma_page"] = 1
        save_config(bot.config)
        await interaction.response.edit_message(embed=self.embed(), view=self)


class QuizView(discord.ui.View):
    def __init__(self, user_id: int, guild_id: int):
        super().__init__(timeout=120)
        self.user_id = user_id
        self.guild_id = guild_id
        self.question, self.options, self.answer = random.choice(QUIZ)
        for i, opt in enumerate(self.options):
            btn = discord.ui.Button(label=opt, style=discord.ButtonStyle.secondary)
            btn.callback = self._make_callback(i)
            self.add_item(btn)

    def embed(self) -> discord.Embed:
        return make_embed("🧠 اختبار قرآني", f"**{self.question}**\n\nاختر الإجابة الصحيحة 👇", GOLD)

    def _make_callback(self, index: int):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.user_id:
                await interaction.response.send_message(
                    "🧠 هذا سؤال صاحب الاختبار، ابدأ اختبارك بأمر /اختبار", ephemeral=True)
                return
            for item in self.children:
                item.disabled = True
                if self.options.index(item.label) == self.answer:
                    item.style = discord.ButtonStyle.success
            user = bot.config["users"].setdefault(str(self.user_id), {})
            points = user.setdefault("quiz_points", {})
            if index == self.answer:
                points[str(self.guild_id)] = points.get(str(self.guild_id), 0) + 10
                save_config(bot.config)
                text = f"✅ أحسنت! الإجابة صحيحة، +10 نقاط (مجموعك: {points[str(self.guild_id)]})"
            else:
                text = f"❌ ليست الإجابة، الصحيحة: **{self.options[self.answer]}**"
            embed = make_embed("🧠 اختبار قرآني", f"**{self.question}**\n\n{text}", GOLD)
            await interaction.response.edit_message(embed=embed, view=self)
            self.stop()
        return callback


class NoorBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.config = load_config()
        self._prayer_cache: dict = {}

    async def setup_hook(self):
        await self.tree.sync()
        self.daily_loop.start()
        async def health(_request):
            return web.Response(text="نور ديزاد يعمل 🕌")
        app = web.Application()
        app.router.add_get("/", health)
        app.router.add_get("/health", health)
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", "10000"))).start()
        self.keepalive.start()

    @tasks.loop(minutes=10)
    async def keepalive(self):
        url = os.environ.get("RENDER_EXTERNAL_URL", "").strip()
        if url:
            try:
                await asyncio.to_thread(urllib.request.urlopen, url + "/health", timeout=15)
            except Exception:
                pass

    async def on_ready(self):
        changed = False
        for guild in self.guilds:
            if str(guild.id) in self.config:
                continue
            channel = next((c for c in guild.text_channels if "آية-اليوم" in c.name), None)
            if channel:
                self.config[str(guild.id)] = {
                    "channel_id": channel.id, "time": "08:00", "last_sent": ""}
                changed = True
        if changed:
            save_config(self.config)
        print(f"نور ديزاد يعمل الآن: {self.user} في {len(self.guilds)} سيرفر")
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.listening, name="آية كل صباح 🌿"))

    async def on_guild_join(self, guild: discord.Guild):
        channel = guild.system_channel or next(
            (c for c in guild.text_channels if c.permissions_for(guild.me).send_messages), None)
        if channel:
            embed = make_embed(
                "🕌 السلام عليكم، أنا نور ديزاد",
                "بوت قرآن وذكر: آية كل صباح مع التفسير وتلاوة السديس، أذكار، "
                "مواقيت صلاة الجزائر، اختبارات وصدارة.\n\n"
                "ليبدأ الورد الصباحي، يستعمل مشرف السيرفر أمر **/إعداد** "
                "لاختيار القناة والوقت، و**/مساعدة** لعرض كل الأوامر.")
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                pass

    async def prayer_timings(self, wilaya: str, today: str) -> dict:
        key = (today, wilaya)
        if key not in self._prayer_cache:
            city = urllib.parse.quote(WILAYA_EN[wilaya])
            data = await fetch_json(
                f"https://api.aladhan.com/v1/timingsByCity?city={city}&country=Algeria&method=3")
            self._prayer_cache = {key: data["data"]["timings"]}
        return self._prayer_cache[key]

    @tasks.loop(minutes=1)
    async def daily_loop(self):
        now = datetime.datetime.now(TZ)
        today = now.date().isoformat()
        hhmm = now.strftime("%H:%M")
        changed = False
        for guild_id, cfg in list(self.config.items()):
            if not guild_id.isdigit() or not isinstance(cfg, dict):
                continue
            guild = self.get_guild(int(guild_id))
            channel = guild.get_channel(cfg.get("channel_id", 0)) if guild else None
            if not channel:
                continue
            try:
                # آية الصباح
                if cfg.get("last_sent") != today and hhmm == cfg.get("time", "08:00"):
                    ref = DAILY_VERSES[now.timetuple().tm_yday % len(DAILY_VERSES)]
                    verse = await fetch_verse(ref)
                    await channel.send(embed=verse_embed(verse), view=VerseView(verse))
                    cfg["last_sent"] = today
                    changed = True
                # أذكار تلقائية (مفعلة افتراضيًا للسيرفرات المهيأة)
                if cfg.get("adhkar", True):
                    if hhmm == "07:00" and cfg.get("last_adhkar_sabah") != today:
                        await channel.send(embed=adhkar_embed(True))
                        cfg["last_adhkar_sabah"] = today
                        changed = True
                    if hhmm == "17:30" and cfg.get("last_adhkar_masa") != today:
                        await channel.send(embed=adhkar_embed(False))
                        cfg["last_adhkar_masa"] = today
                        changed = True
                # رسالة الجمعة 09:00
                if (now.weekday() == 4 and hhmm == "09:00"
                        and cfg.get("last_friday") != today):
                    await channel.send(embed=make_embed(
                        "🕌 جمعة مباركة",
                        "قال ﷺ: «من قرأ سورة الكهف في يوم الجمعة أضاء له من النور "
                        "ما بين الجمعتين».\n\nلا تنسوا سورة الكهف والصلاة على النبي ﷺ 🌿",
                        GOLD))
                    cfg["last_friday"] = today
                    changed = True
                # تنبيه قبل الصلاة
                reminder = cfg.get("prayer_reminder")
                if reminder:
                    timings = await self.prayer_timings(reminder["wilaya"], today)
                    sent = cfg.setdefault("prayer_sent", {})
                    for ar, key in PRAYERS:
                        hh, mm = (int(x) for x in timings[key][:5].split(":"))
                        at = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
                        alert = at - datetime.timedelta(minutes=int(reminder["minutes"]))
                        mark = f"{today}:{key}"
                        if hhmm == alert.strftime("%H:%M") and mark not in sent:
                            await channel.send(embed=make_embed(
                                f"🕐 اقتربت صلاة {ar}",
                                f"صلاة **{ar}** بعد {reminder['minutes']} دقيقة "
                                f"({timings[key][:5]}) بتوقيت {reminder['wilaya']} 🕌", GOLD))
                            sent[mark] = True
                            cfg["prayer_sent"] = {k: v for k, v in sent.items()
                                                  if k.startswith(today)}
                            changed = True
            except Exception as exc:
                print(f"تعذر الإرسال إلى {guild_id}: {exc}", file=sys.stderr)
        if changed:
            save_config(self.config)

    @daily_loop.before_loop
    async def before_daily(self):
        await self.wait_until_ready()


bot = NoorBot()


@bot.tree.command(name="إعداد", description="اختر قناة ووقت آية الصباح (للمشرفين)")
@app_commands.describe(channel="قناة الورد الصباحي", time="الوقت بتوقيت الجزائر مثل 08:00")
@app_commands.checks.has_permissions(manage_guild=True)
async def setup_cmd(interaction: discord.Interaction, channel: discord.TextChannel, time: str = "08:00"):
    try:
        hour, minute = (int(x) for x in time.split(":"))
        assert 0 <= hour <= 23 and 0 <= minute <= 59
    except (ValueError, AssertionError):
        await interaction.response.send_message("⚠️ اكتب الوقت هكذا: 08:00", ephemeral=True)
        return
    cfg = bot.config.setdefault(str(interaction.guild_id), {})
    cfg.update({"channel_id": channel.id, "time": f"{hour:02d}:{minute:02d}"})
    cfg.setdefault("last_sent", "")
    save_config(bot.config)
    await interaction.response.send_message(
        f"✅ تم الإعداد: آية كل صباح في {channel.mention} على {hour:02d}:{minute:02d} "
        "بتوقيت الجزائر، مع أذكار 07:00 و17:30 ورسالة الجمعة 🌿", ephemeral=True)


@bot.tree.command(name="تنبيه-الصلاة", description="تنبيه قبل الصلاة في قناة الورد (للمشرفين)")
@app_commands.describe(wilaya="الولاية", minutes="قبل الصلاة بكام دقيقة (0 للإيقاف)")
@app_commands.choices(wilaya=[app_commands.Choice(name=w, value=w) for w in WILAYAS])
@app_commands.checks.has_permissions(manage_guild=True)
async def prayer_alert_cmd(interaction: discord.Interaction,
                           wilaya: app_commands.Choice[str], minutes: int = 10):
    cfg = bot.config.get(str(interaction.guild_id))
    if not cfg or not cfg.get("channel_id"):
        await interaction.response.send_message(
            "⚠️ هيّئ قناة الورد أولًا بأمر /إعداد", ephemeral=True)
        return
    if minutes <= 0:
        cfg.pop("prayer_reminder", None)
        save_config(bot.config)
        await interaction.response.send_message("✅ أُوقف تنبيه الصلاة.", ephemeral=True)
        return
    minutes = min(minutes, 60)
    cfg["prayer_reminder"] = {"wilaya": wilaya.value, "minutes": minutes}
    save_config(bot.config)
    await interaction.response.send_message(
        f"✅ سيصلكم تنبيه قبل كل صلاة بـ{minutes} دقيقة بتوقيت {wilaya.value} 🕌",
        ephemeral=True)


@setup_cmd.error
@prayer_alert_cmd.error
async def admin_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    await interaction.response.send_message(
        "⚠️ هذا الأمر لمشرفي السيرفر فقط (صلاحية إدارة السيرفر).", ephemeral=True)


@bot.tree.command(name="آية", description="آية اليوم أو آية بمرجعها مثل 13:28")
@app_commands.describe(ref="مرجع الآية (اختياري) مثل 2:152")
async def ayah_cmd(interaction: discord.Interaction, ref: str = ""):
    await interaction.response.defer()
    if not ref:
        ref = DAILY_VERSES[datetime.datetime.now(TZ).timetuple().tm_yday % len(DAILY_VERSES)]
    try:
        verse = await fetch_verse(ref.strip())
    except Exception:
        await interaction.followup.send("⚠️ لم أجد هذه الآية، جرّب مرجعًا مثل 13:28")
        return
    await interaction.followup.send(embed=verse_embed(verse), view=VerseView(verse))


@bot.tree.command(name="سورة", description="معلومات سورة برقمها أو اسمها")
@app_commands.describe(query="رقم السورة أو اسمها مثل الكهف أو 18")
async def surah_cmd(interaction: discord.Interaction, query: str):
    await interaction.response.defer()
    number = find_surah(query)
    if not number:
        await interaction.followup.send("⚠️ لم أجد هذه السورة، جرّب اسمًا مثل الكهف أو رقمًا مثل 18")
        return
    try:
        data = (await fetch_json(
            f"https://api.alquran.cloud/v1/surah/{number}/quran-uthmani"))["data"]
    except Exception:
        await interaction.followup.send("⚠️ تعذر جلب معلومات السورة الآن، حاول بعد قليل.")
        return
    revelation = "مكية" if data.get("revelationType") == "Meccan" else "مدنية"
    first = "\n".join(f"﴿{a['text']}﴾" for a in data["ayahs"][:3])
    embed = make_embed(f"📖 سورة {SURAH_NAMES[number - 1]}",
                       f"السورة رقم **{number}** · {revelation} · آياتها **{data['numberOfAyahs']}**\n\n{first[:1500]}")
    view = discord.ui.View(timeout=None)
    view.add_item(discord.ui.Button(
        label="🔗 اقرأها كاملة", style=discord.ButtonStyle.link,
        url=f"https://quran.com/{number}"))
    await interaction.followup.send(embed=embed, view=view)


@bot.tree.command(name="بحث", description="ابحث عن كلمة في القرآن الكريم")
@app_commands.describe(keyword="الكلمة أو العبارة")
async def search_cmd(interaction: discord.Interaction, keyword: str):
    await interaction.response.defer()
    try:
        q = urllib.parse.quote(keyword.strip())
        data = (await fetch_json(
            f"https://api.alquran.cloud/v1/search/{q}/all/quran-uthmani"))["data"]
        matches = data.get("matches", [])
    except Exception:
        matches = []
    if not matches:
        await interaction.followup.send(f"⚠️ لم أجد نتائج عن «{keyword}»، جرّب كلمة أخرى.")
        return
    lines = []
    for m in matches[:5]:
        lines.append(f"**{m['surah']['name']} · {m['numberInSurah']}**\n﴿{m['text'][:220]}﴾")
    embed = make_embed(f"🔎 نتائج البحث عن «{keyword}»",
                       f"وُجدت في {data.get('count', len(matches))} موضعًا، منها:\n\n"
                       + "\n\n".join(lines))
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="حديث", description="حديث نبوي شريف")
async def hadith_cmd(interaction: discord.Interaction):
    text, source = random.choice(HADITHS)
    embed = make_embed("🌙 حديث شريف", f"قال رسول الله ﷺ:\n«{text}»", GOLD)
    embed.set_footer(text=f"{source} · {FOOTER}")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="أسماء-الله", description="اسم من أسماء الله الحسنى ومعناه")
async def names_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(
        embed=name_embed(), view=NamesView(interaction.user.id))


@bot.tree.command(name="أذكار", description="أذكار الصباح أو المساء")
@app_commands.describe(when="صباح أو مساء")
@app_commands.choices(when=[app_commands.Choice(name="الصباح", value="sabah"),
                            app_commands.Choice(name="المساء", value="masa")])
async def adhkar_cmd(interaction: discord.Interaction, when: app_commands.Choice[str]):
    await interaction.response.send_message(embed=adhkar_embed(when.value == "sabah"))


@bot.tree.command(name="تسبيح", description="مسبحة تفاعلية بعدّاد")
async def tasbih_cmd(interaction: discord.Interaction):
    view = TasbihView(interaction.user.id)
    await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)


@bot.tree.command(name="ختمة", description="تابع تقدمك في ختم القرآن")
async def khatma_cmd(interaction: discord.Interaction):
    view = KhatmaView(interaction.user.id)
    await interaction.response.send_message(embed=view.embed(), view=view, ephemeral=True)


@bot.tree.command(name="صلاة", description="مواقيت الصلاة في ولايتك")
@app_commands.describe(wilaya="الولاية")
@app_commands.choices(wilaya=[app_commands.Choice(name=w, value=w) for w in WILAYAS])
async def prayer_cmd(interaction: discord.Interaction, wilaya: app_commands.Choice[str]):
    await interaction.response.defer()
    try:
        t = await bot.prayer_timings(wilaya.value, datetime.datetime.now(TZ).date().isoformat())
    except Exception:
        await interaction.followup.send("⚠️ تعذر جلب المواقيت الآن، حاول بعد قليل.")
        return
    embed = make_embed(f"🕐 مواقيت الصلاة · {wilaya.value}")
    for ar, key in [("الفجر", "Fajr"), ("الشروق", "Sunrise")] + PRAYERS[1:]:
        embed.add_field(name=ar, value=t[key][:5], inline=True)
    embed.set_footer(text=f"{FOOTER} · بتوقيت الجزائر")
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="تقويم", description="التاريخ الهجري اليوم وكم بقي لرمضان")
async def calendar_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    today = datetime.datetime.now(TZ).date()
    try:
        data = (await fetch_json(
            f"https://api.aladhan.com/v1/gToH?date={today.strftime('%d-%m-%Y')}"))["data"]["hijri"]
        day, month = int(data["day"]), int(data["month"]["number"])
        hijri = f"{day} {data['month']['ar']} {data['year']} هـ"
    except Exception:
        await interaction.followup.send("⚠️ تعذر جلب التاريخ الهجري الآن، حاول بعد قليل.")
        return
    left = days_until_ramadan(month, day)
    ramadan = ("🌙 نحن في رمضان، تقبل الله صيامكم!" if left == 0
               else f"🌙 بقي لرمضان نحو **{left}** يومًا، اللهم بلغنا رمضان.")
    await interaction.followup.send(embed=make_embed(
        "🗓️ التقويم الهجري", f"اليوم: **{hijri}**\n{ramadan}", GOLD))


@bot.tree.command(name="دعاء", description="دعاء اليوم")
async def dua_cmd(interaction: discord.Interaction):
    dua = DUAS[datetime.datetime.now(TZ).timetuple().tm_yday % len(DUAS)]
    await interaction.response.send_message(
        embed=make_embed("🤲 دعاء اليوم", dua, GOLD))


@bot.tree.command(name="اختبار", description="سؤال قرآني باختيارات ونقاط")
async def quiz_cmd(interaction: discord.Interaction):
    view = QuizView(interaction.user.id, interaction.guild_id or 0)
    await interaction.response.send_message(embed=view.embed(), view=view)


@bot.tree.command(name="صدارة", description="أوائل الاختبار القرآني في هذا السيرفر")
async def leaderboard_cmd(interaction: discord.Interaction):
    gid = str(interaction.guild_id or 0)
    rows = []
    for uid, user in bot.config.get("users", {}).items():
        pts = user.get("quiz_points", {}).get(gid, 0)
        if pts:
            rows.append((pts, uid))
    rows.sort(reverse=True)
    if not rows:
        await interaction.response.send_message(
            "🏆 لا نقاط بعد في هذا السيرفر، ابدأ بأمر /اختبار", ephemeral=True)
        return
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"{medals[i] if i < 3 else f'{i + 1}.'} <@{uid}> — **{pts}** نقطة"
             for i, (pts, uid) in enumerate(rows[:10])]
    await interaction.response.send_message(
        embed=make_embed("🏆 صدارة الاختبار القرآني", "\n".join(lines), GOLD))


@bot.tree.command(name="مساعدة", description="أوامر بوت نور ديزاد")
async def help_cmd(interaction: discord.Interaction):
    embed = make_embed("🕌 نور ديزاد · المساعدة", (
        "**📖 القرآن**\n"
        "/آية · /سورة · /بحث · /ختمة\n\n"
        "**🌿 الذكر**\n"
        "/أذكار · /تسبيح · /دعاء · /حديث · /أسماء-الله\n\n"
        "**🕐 الصلاة والتقويم**\n"
        "/صلاة · /تقويم · /تنبيه-الصلاة (للمشرفين)\n\n"
        "**🧠 التفاعل**\n"
        "/اختبار · /صدارة\n\n"
        "**⚙️ الإعداد**\n"
        "/إعداد قناة ووقت الورد الصباحي (للمشرفين)\n"
        "أذكار تلقائية 07:00 و17:30 ورسالة جمعة 09:00"))
    embed.set_footer(text=f"{FOOTER} · صدقة جارية بإذن الله")
    await interaction.response.send_message(embed=embed, ephemeral=True)


if __name__ == "__main__":
    token = load_token()
    if not token:
        sys.exit("ضع توكن البوت في ملف .env بجانب bot.py هكذا: DISCORD_TOKEN=... "
                 "(لا ترسله في أي محادثة)")
    bot.run(token)
