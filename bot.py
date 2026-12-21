#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نور DZ — بوت قرآن وذكر لخوادم Discord
- آية كل صباح في قناة يختارها مشرف السيرفر (الافتراضي 08:00 بتوقيت الجزائر)
- أذكار الصباح والمساء، مواقيت صلاة ولايات الجزائر، دعاء اليوم، بحث بمرجع الآية
- أي شخص يستطيع إضافة البوت إلى سيرفره؛ الإعداد بأمر /إعداد (للمشرفين)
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
GREEN = 0x059669
GOLD = 0xD97706

# آيات مختارة للورد اليومي (سورة:آية) — تُجلب نصوصها من مصدر قرآني موثوق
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
]
ADHKAR_MASA = [
    "أمسينا وأمسى الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير.",
    "اللهم بك أمسينا وبك أصبحنا وبك نحيا وبك نموت وإليك المصير.",
    "أعوذ بكلمات الله التامات من شر ما خلق. (ثلاث مرات)",
    "رضيت بالله ربًا، وبالإسلام دينًا، وبمحمد ﷺ نبيًا. (ثلاث مرات)",
    "سبحان الله وبحمده. (مائة مرة)",
]
DUAS = [
    "اللهم إني أسألك علمًا نافعًا، ورزقًا طيبًا، وعملًا متقبلًا.",
    "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار.",
    "اللهم أعني على ذكرك وشكرك وحسن عبادتك.",
    "يا مقلب القلوب ثبت قلبي على دينك.",
    "اللهم ارزقني حبك وحب من يحبك وحب عمل يقربني إلى حبك.",
    "رب اشرح لي صدري ويسر لي أمري واحلل عقدة من لساني يفقهوا قولي.",
    "اللهم اغفر لي ولوالدي وللمؤمنين والمؤمنات الأحياء منهم والأموات.",
]
WILAYAS = ["الجزائر", "وهران", "قسنطينة", "سطيف", "عنابة", "البليدة",
           "تلمسان", "ورقلة", "بجاية", "مستغانم", "الأغواط", "غرداية"]
WILAYA_EN = {"الجزائر": "Algiers", "وهران": "Oran", "قسنطينة": "Constantine",
             "سطيف": "Setif", "عنابة": "Annaba", "البليدة": "Blida",
             "تلمسان": "Tlemcen", "ورقلة": "Ouargla", "بجاية": "Bejaia",
             "مستغانم": "Mostaganem", "الأغواط": "Laghouat", "غرداية": "Ghardaia"}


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
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def save_config(cfg: dict) -> None:
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "NoorDZ-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


async def fetch_verse(ref: str) -> dict:
    """يجلب نص الآية وتلاوة السديس وتفسير الميسر لمرجع مثل 13:28"""
    def _get():
        text = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/quran-uthmani")["data"]
        audio = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/ar.abdurrahmaansudais")["data"]
        tafsir = http_json(f"https://api.alquran.cloud/v1/ayah/{ref}/ar.muyassar")["data"]
        return {
            "ref": ref,
            "text": text["text"],
            "surah": text["surah"]["name"],
            "number": text["numberInSurah"],
            "audio": audio.get("audio", ""),
            "tafsir": tafsir["text"],
        }
    return await asyncio.to_thread(_get)


def verse_embed(v: dict, title: str = "🌿 آية اليوم") -> discord.Embed:
    embed = discord.Embed(title=title, description=f"﴿{v['text']}﴾", color=GREEN)
    embed.set_footer(text=f"{v['surah']} · الآية {v['number']} · نور DZ 🕌")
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
        embed = discord.Embed(
            title=f"📖 تفسير {self.verse['surah']} · الآية {self.verse['number']}",
            description=self.verse["tafsir"][:4000], color=GOLD)
        embed.set_footer(text="التفسير الميسر · نور DZ 🕌")
        await interaction.response.send_message(embed=embed, ephemeral=True)


class NoorBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()  # دون صلاحيات حساسة
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.config = load_config()

    async def setup_hook(self):
        await self.tree.sync()
        self.daily_loop.start()
        # خادم صحة صغير لاستضافة Render المجانية حتى لا ينام البوت
        async def health(_request):
            return web.Response(text="نور DZ يعمل 🕌")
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
        # إعداد تلقائي: أي سيرفر فيه قناة آية-اليوم يصله الورد 08:00 دون إعداد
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
        print(f"نور DZ يعمل الآن: {self.user} في {len(self.guilds)} سيرفر")
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.listening, name="آية كل صباح 🌿"))

    async def on_guild_join(self, guild: discord.Guild):
        channel = guild.system_channel or next(
            (c for c in guild.text_channels if c.permissions_for(guild.me).send_messages), None)
        if channel:
            embed = discord.Embed(
                title="🕌 السلام عليكم، أنا نور DZ",
                description=("بوت قرآن وذكر: آية كل صباح مع التفسير وتلاوة السديس، "
                             "أذكار، ومواقيت صلاة الجزائر.\n\n"
                             "ليبدأ الورد الصباحي، يستعمل مشرف السيرفر أمر **/إعداد** "
                             "لاختيار القناة والوقت."),
                color=GREEN)
            embed.set_footer(text="نور DZ · صدقة جارية بإذن الله")
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                pass

    @tasks.loop(minutes=1)
    async def daily_loop(self):
        now = datetime.datetime.now(TZ)
        today = now.date().isoformat()
        changed = False
        for guild_id, cfg in list(self.config.items()):
            if cfg.get("last_sent") == today:
                continue
            if now.strftime("%H:%M") != cfg.get("time", "08:00"):
                continue
            guild = self.get_guild(int(guild_id))
            channel = guild.get_channel(cfg.get("channel_id", 0)) if guild else None
            if not channel:
                continue
            ref = DAILY_VERSES[now.timetuple().tm_yday % len(DAILY_VERSES)]
            try:
                verse = await fetch_verse(ref)
                await channel.send(embed=verse_embed(verse), view=VerseView(verse))
                cfg["last_sent"] = today
                changed = True
            except Exception as exc:  # لا نوقف الحلقة بسبب سيرفر واحد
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
    bot.config[str(interaction.guild_id)] = {
        "channel_id": channel.id, "time": f"{hour:02d}:{minute:02d}", "last_sent": ""}
    save_config(bot.config)
    await interaction.response.send_message(
        f"✅ تم الإعداد: آية كل صباح في {channel.mention} على {hour:02d}:{minute:02d} بتوقيت الجزائر 🌿",
        ephemeral=True)


@setup_cmd.error
async def setup_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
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


@bot.tree.command(name="أذكار", description="أذكار الصباح أو المساء")
@app_commands.describe(when="صباح أو مساء")
@app_commands.choices(when=[app_commands.Choice(name="الصباح", value="sabah"),
                            app_commands.Choice(name="المساء", value="masa")])
async def adhkar_cmd(interaction: discord.Interaction, when: app_commands.Choice[str]):
    items = ADHKAR_SABAH if when.value == "sabah" else ADHKAR_MASA
    title = "🌅 أذكار الصباح" if when.value == "sabah" else "🌙 أذكار المساء"
    embed = discord.Embed(title=title, color=GREEN,
                          description="\n\n".join(f"• {x}" for x in items))
    embed.set_footer(text="نور DZ 🕌 · تقبل الله منا ومنكم")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="صلاة", description="مواقيت الصلاة في ولايتك")
@app_commands.describe(wilaya="الولاية")
@app_commands.choices(wilaya=[app_commands.Choice(name=w, value=w) for w in WILAYAS])
async def prayer_cmd(interaction: discord.Interaction, wilaya: app_commands.Choice[str]):
    await interaction.response.defer()
    city = urllib.parse.quote(WILAYA_EN[wilaya.value])
    try:
        data = await asyncio.to_thread(
            http_json, f"https://api.aladhan.com/v1/timingsByCity?city={city}&country=Algeria&method=3")
        t = data["data"]["timings"]
    except Exception:
        await interaction.followup.send("⚠️ تعذر جلب المواقيت الآن، حاول بعد قليل.")
        return
    embed = discord.Embed(title=f"🕐 مواقيت الصلاة · {wilaya.value}", color=GREEN)
    for ar, key in [("الفجر", "Fajr"), ("الشروق", "Sunrise"), ("الظهر", "Dhuhr"),
                    ("العصر", "Asr"), ("المغرب", "Maghrib"), ("العشاء", "Isha")]:
        embed.add_field(name=ar, value=t[key][:5], inline=True)
    embed.set_footer(text="نور DZ 🕌 · بتوقيت الجزائر")
    await interaction.followup.send(embed=embed)


@bot.tree.command(name="دعاء", description="دعاء اليوم")
async def dua_cmd(interaction: discord.Interaction):
    dua = DUAS[datetime.datetime.now(TZ).timetuple().tm_yday % len(DUAS)]
    embed = discord.Embed(title="🤲 دعاء اليوم", description=dua, color=GOLD)
    embed.set_footer(text="نور DZ 🕌")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="مساعدة", description="أوامر بوت نور DZ")
async def help_cmd(interaction: discord.Interaction):
    embed = discord.Embed(title="🕌 نور DZ · المساعدة", color=GREEN, description=(
        "**/آية** آية اليوم أو بمرجعها\n"
        "**/أذكار** أذكار الصباح والمساء\n"
        "**/صلاة** مواقيت الصلاة في ولايتك\n"
        "**/دعاء** دعاء اليوم\n"
        "**/إعداد** قناة ووقت الورد الصباحي (للمشرفين)"))
    embed.set_footer(text="صدقة جارية بإذن الله")
    await interaction.response.send_message(embed=embed, ephemeral=True)


if __name__ == "__main__":
    token = load_token()
    if not token:
        sys.exit("ضع توكن البوت في ملف .env بجانب bot.py هكذا: DISCORD_TOKEN=... "
                 "(لا ترسله في أي محادثة)")
    bot.run(token)
