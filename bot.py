#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نور ديزاد — بوت قائمة أعضاء فقط لخوادم Discord
- قائمة أعضاء حية: رسالة مثبّتة بأسماء الأعضاء الحقيقيين (دون البوتات)
  قابلة للضغط لفتح البروفيل، مرتبة: المالك ثم الإدارة والمشرفون ثم الأعضاء
- تتحدث القائمة فورًا عند دخول عضو أو خروجه أو تغيّر دوره أو اسمه،
  مع تهدئة 5 ثوانٍ تجمع التغيّرات المتتالية، ودون تنبيه أي عضو
- أوامر المشرفين: /قائمة-الأعضاء، /تحديث-الأعضاء، /إيقاف-قائمة-الأعضاء
  و/مساعدة للجميع
التوكن يُقرأ من متغير البيئة DISCORD_TOKEN أو ملف .env بجانب هذا الملف.
لا تضع التوكن في أي محادثة.
"""
import asyncio
import datetime
import json
import os
import sys
import urllib.request
from pathlib import Path

import discord
from aiohttp import web
from discord import app_commands
from discord.ext import tasks

BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "guilds.json"
EMERALD = 0x047857
FOOTER = "نور ديزاد 👥"


def load_token() -> str:
    token = os.environ.get("DISCORD_TOKEN", "").strip()
    if not token and (BASE / ".env").exists():
        for line in (BASE / ".env").read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("DISCORD_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"').strip("'")
    return token



def load_config() -> dict:
    """إعدادات قائمة الأعضاء لكل سيرفر فقط؛ تُهمل أي إعدادات قديمة أخرى."""
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cfg = {}
        if isinstance(cfg, dict):
            return {gid: {"members_list": c["members_list"]}
                    for gid, c in cfg.items()
                    if gid.isdigit() and isinstance(c, dict)
                    and isinstance(c.get("members_list"), dict)}
    return {}


def save_config(cfg: dict) -> None:
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def make_embed(title: str, description: str = "", color: int = EMERALD) -> discord.Embed:
    """بطاقة موحدة الهوية: لون زمردي، صورة البوت، وتذييل ثابت."""
    embed = discord.Embed(title=title, description=description, color=color)
    user = globals().get("bot") and bot.user
    if user:
        embed.set_thumbnail(url=user.display_avatar.url)
    embed.set_footer(text=FOOTER)
    return embed


# ---------- قائمة الأعضاء الحية ----------
# علامة في تذييل الرسالة تسمح للبوت باسترجاع إعداد القائمة من الرسالة
# المثبّتة نفسها بعد إعادة تشغيل الاستضافة حتى لو ضاع guilds.json.
MEMBERS_MARKER = "قائمة أعضاء حية"
MEMBER_BADGES = {0: "👑 مالك السيرفر", 1: "🛡️ إدارة", 2: "🔨 مشرف", 3: ""}


def member_rank(member, owner_id: int) -> int:
    """0 مالك، 1 إدارة، 2 مشرف، 3 عضو."""
    if member.id == owner_id:
        return 0
    perms = getattr(member, "guild_permissions", None)
    role_names = " ".join(
        str(getattr(r, "name", "")).lower()
        for r in (getattr(member, "roles", None) or []))
    if (perms is not None and getattr(perms, "administrator", False)) \
            or "admin" in role_names or "إدارة" in role_names or "ادارة" in role_names:
        return 1
    if (perms is not None and (getattr(perms, "manage_guild", False)
                               or getattr(perms, "kick_members", False)
                               or getattr(perms, "ban_members", False))) \
            or "mod" in role_names or "مشرف" in role_names:
        return 2
    return 3


def build_member_lines(members, owner_id: int) -> list:
    """أسطر الأعضاء الحقيقيين فقط، بذكور قابلة للضغط، مرتبين بالدور ثم الانضمام."""
    humans = [m for m in members if not getattr(m, "bot", False)]

    def sort_key(m):
        joined = getattr(m, "joined_at", None)
        return (member_rank(m, owner_id),
                joined.timestamp() if joined else float("inf"),
                str(getattr(m, "display_name", "")).lower())

    lines = []
    for i, member in enumerate(sorted(humans, key=sort_key), 1):
        badge = MEMBER_BADGES[member_rank(member, owner_id)]
        lines.append(f"{i}. <@{member.id}>" + (f" · {badge}" if badge else ""))
    return lines


def chunk_lines(lines: list, limit: int = 3500) -> list:
    chunks, current = [], ""
    for line in lines:
        if current and len(current) + len(line) + 1 > limit:
            chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)
    return chunks or ["لا أعضاء حقيقيون بعد."]


def members_list_embeds(guild) -> list:
    lines = build_member_lines(guild.members, guild.owner_id)
    chunks = chunk_lines(lines)
    embeds = []
    for i, chunk in enumerate(chunks):
        if i == 0:
            title = f"👥 أعضاء {guild.name} · {len(lines)}"
            description = ("اضغط أي اسم لفتح بروفيل صاحبه. "
                           "تتحدث القائمة تلقائيًا عند الدخول والخروج.\n\n" + chunk)
        else:
            title = "👥 تابع قائمة الأعضاء"
            description = chunk
        embed = make_embed(title, description)
        embed.set_footer(text=f"{MEMBERS_MARKER} · البوتات غير محسوبة · {FOOTER}")
        embed.timestamp = datetime.datetime.now(datetime.timezone.utc)
        embeds.append(embed)
    return embeds[:10]



class NoorBot(discord.Client):
    def __init__(self, members_intent: bool = True):
        intents = discord.Intents.default()
        # لازم لقائمة الأعضاء الحية (دخول/خروج/تغيّر دور). يحتاج تفعيل
        # Server Members Intent من بوابة المطورين، وإلا يعمل البوت بدونه
        # بفضل الرجوع الآمن في نهاية الملف.
        intents.members = members_intent
        super().__init__(intents=intents)
        self.members_intent = members_intent
        self.tree = app_commands.CommandTree(self)
        self.config = load_config()
        self._members_tasks: dict = {}
        self._members_recovered = False

    async def setup_hook(self):
        await self.tree.sync()
        async def health(_request):
            return web.Response(text="نور ديزاد يعمل 👥")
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
        if not self._members_recovered:
            self._members_recovered = True
            await self.recover_members_lists()
        for guild in self.guilds:
            if self.config.get(str(guild.id), {}).get("members_list"):
                self.schedule_members_update(guild, delay=2)
        print(f"نور ديزاد يعمل الآن: {self.user} في {len(self.guilds)} سيرفر")
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.watching, name="قائمة الأعضاء 👥"))

    async def on_guild_join(self, guild: discord.Guild):
        channel = guild.system_channel or next(
            (c for c in guild.text_channels if c.permissions_for(guild.me).send_messages), None)
        if channel:
            embed = make_embed(
                "👥 أهلًا، أنا نور ديزاد",
                "بوت قائمة أعضاء فقط: رسالة مثبّتة بأسماء الأعضاء الحقيقيين "
                "قابلة للضغط، تتحدث وحدها فور دخول عضو أو خروجه أو تغيّر دوره، "
                "دون تنبيه أي أحد.\n\n"
                "ليفعّلها مشرف السيرفر بأمر **/قائمة-الأعضاء** في القناة المطلوبة، "
                "و**/مساعدة** لعرض الأوامر.")
            try:
                await channel.send(embed=embed)
            except discord.Forbidden:
                pass

    async def recover_members_lists(self):
        """استرجاع إعداد القائمة من الرسالة المثبّتة إن ضاع guilds.json."""
        for guild in self.guilds:
            if self.config.get(str(guild.id), {}).get("members_list"):
                continue
            found = None
            for channel in guild.text_channels:
                perms = channel.permissions_for(guild.me)
                if not (perms.view_channel and perms.read_message_history):
                    continue
                try:
                    pins = await channel.pins()
                except (discord.Forbidden, discord.HTTPException):
                    continue
                for msg in pins:
                    if msg.author.id == self.user.id and any(
                            MEMBERS_MARKER in ((e.footer.text if e.footer else "") or "")
                            for e in msg.embeds):
                        found = (channel.id, msg.id)
                        break
                if found:
                    break
            if found:
                cfg = self.config.setdefault(str(guild.id), {})
                cfg["members_list"] = {"channel_id": found[0], "message_id": found[1]}
                save_config(self.config)

    async def update_members_list(self, guild) -> bool:
        cfg = self.config.get(str(guild.id), {}).get("members_list")
        if not cfg:
            return False
        channel = guild.get_channel(cfg.get("channel_id", 0))
        if not isinstance(channel, discord.TextChannel):
            return False
        embeds = members_list_embeds(guild)
        allowed = discord.AllowedMentions.none()  # ذكور قابلة للضغط دون تنبيه
        message = None
        if cfg.get("message_id"):
            try:
                message = await channel.fetch_message(cfg["message_id"])
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                message = None
        try:
            if message is not None:
                await message.edit(embeds=embeds, allowed_mentions=allowed)
            else:
                message = await channel.send(embeds=embeds, allowed_mentions=allowed)
                try:
                    await message.pin(reason="قائمة أعضاء حية — نور ديزاد")
                except (discord.Forbidden, discord.HTTPException):
                    pass
                cfg["message_id"] = message.id
                save_config(self.config)
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"تعذر تحديث قائمة أعضاء {guild.id}: {exc}", file=sys.stderr)
            return False
        return True

    def schedule_members_update(self, guild, delay: float = 5.0):
        """تحديث فوري مع تهدئة قصيرة تجمع التغيّرات المتتالية في تعديل واحد."""
        if not self.config.get(str(guild.id), {}).get("members_list"):
            return
        pending = self._members_tasks.pop(guild.id, None)
        if pending and not pending.done():
            pending.cancel()

        async def _run():
            try:
                await asyncio.sleep(delay)
                await self.update_members_list(guild)
            except asyncio.CancelledError:
                pass
            finally:
                self._members_tasks.pop(guild.id, None)

        self._members_tasks[guild.id] = asyncio.create_task(_run())

    async def on_member_join(self, member: discord.Member):
        if not member.bot:
            self.schedule_members_update(member.guild)

    async def on_member_remove(self, member: discord.Member):
        if not member.bot:
            self.schedule_members_update(member.guild)

    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if after.bot:
            return
        if (before.roles != after.roles or before.nick != after.nick
                or before.display_name != after.display_name):
            self.schedule_members_update(after.guild)

    async def on_user_update(self, before: discord.User, after: discord.User):
        if before.name == after.name and before.display_name == after.display_name:
            return
        for guild in self.guilds:
            if guild.get_member(after.id) is not None:
                self.schedule_members_update(guild)


bot = NoorBot()


@bot.tree.command(name="قائمة-الأعضاء",
                  description="إنشاء قائمة أعضاء حية تتحدث فورًا (للمشرفين)")
@app_commands.describe(channel="قناة القائمة (الافتراضي: هذه القناة)")
@app_commands.checks.has_permissions(manage_guild=True)
async def members_list_cmd(interaction: discord.Interaction,
                           channel: discord.TextChannel = None):
    channel = channel or interaction.channel
    if not isinstance(channel, discord.TextChannel):
        await interaction.response.send_message(
            "⚠️ اختر قناة نصية لقائمة الأعضاء.", ephemeral=True)
        return
    perms = channel.permissions_for(interaction.guild.me)
    missing = [name for name, ok in [
        ("رؤية القناة", perms.view_channel), ("إرسال الرسائل", perms.send_messages),
        ("تضمين الروابط", perms.embed_links),
        ("قراءة سجل الرسائل", perms.read_message_history),
        ("إدارة الرسائل للتثبيت", perms.manage_messages)] if not ok]
    if missing:
        await interaction.response.send_message(
            "⚠️ تنقص البوت صلاحيات في هذه القناة: " + "، ".join(missing),
            ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    cfg = bot.config.setdefault(str(guild.id), {})
    old = cfg.get("members_list") or {}
    embeds = members_list_embeds(guild)
    allowed = discord.AllowedMentions.none()
    message = None
    if old.get("channel_id") == channel.id and old.get("message_id"):
        try:
            message = await channel.fetch_message(old["message_id"])
            await message.edit(embeds=embeds, allowed_mentions=allowed)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            message = None
    if message is None:
        message = await channel.send(embeds=embeds, allowed_mentions=allowed)
        if old.get("channel_id") and old["channel_id"] != channel.id \
                and old.get("message_id"):
            old_channel = guild.get_channel(old["channel_id"])
            if isinstance(old_channel, discord.TextChannel):
                try:
                    old_msg = await old_channel.fetch_message(old["message_id"])
                    await old_msg.delete()
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass
    try:
        await message.pin(reason="قائمة أعضاء حية — نور ديزاد")
    except (discord.Forbidden, discord.HTTPException):
        pass
    cfg["members_list"] = {"channel_id": channel.id, "message_id": message.id}
    save_config(bot.config)
    count = len(build_member_lines(guild.members, guild.owner_id))
    await interaction.followup.send(
        f"✅ قائمة الأعضاء الحية جاهزة ومثبّتة في {channel.mention} ({count} عضوًا حقيقيًا، "
        "دون البوتات). ستتحدث وحدها فور دخول عضو أو خروجه أو تغيّر دوره، "
        "دون تنبيه أي أحد 👥", ephemeral=True)


@bot.tree.command(name="تحديث-الأعضاء", description="تحديث قائمة الأعضاء الآن (للمشرفين)")
@app_commands.checks.has_permissions(manage_guild=True)
async def members_refresh_cmd(interaction: discord.Interaction):
    if not bot.config.get(str(interaction.guild_id), {}).get("members_list"):
        await interaction.response.send_message(
            "⚠️ لا قائمة أعضاء مفعّلة بعد، أنشئها بأمر /قائمة-الأعضاء", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    ok = await bot.update_members_list(interaction.guild)
    count = len(build_member_lines(interaction.guild.members, interaction.guild.owner_id))
    await interaction.followup.send(
        f"✅ حُدّثت قائمة الأعضاء الآن ({count} عضوًا حقيقيًا)." if ok
        else "⚠️ تعذر التحديث، تأكد من صلاحيات البوت في قناة القائمة.",
        ephemeral=True)


@bot.tree.command(name="إيقاف-قائمة-الأعضاء",
                  description="إيقاف التحديث التلقائي لقائمة الأعضاء (للمشرفين)")
@app_commands.checks.has_permissions(manage_guild=True)
async def members_stop_cmd(interaction: discord.Interaction):
    cfg = bot.config.get(str(interaction.guild_id), {})
    if cfg.pop("members_list", None) is None:
        await interaction.response.send_message(
            "⚠️ لا قائمة أعضاء مفعّلة أصلًا.", ephemeral=True)
        return
    save_config(bot.config)
    await interaction.response.send_message(
        "✅ أُوقف التحديث التلقائي، وبقيت الرسالة المثبّتة كما هي. "
        "لإعادة التفعيل استعمل /قائمة-الأعضاء", ephemeral=True)


@members_list_cmd.error
@members_refresh_cmd.error
@members_stop_cmd.error
async def admin_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    await interaction.response.send_message(
        "⚠️ هذا الأمر لمشرفي السيرفر فقط (صلاحية إدارة السيرفر).", ephemeral=True)


@bot.tree.command(name="مساعدة", description="أوامر بوت نور ديزاد")
async def help_cmd(interaction: discord.Interaction):
    embed = make_embed("👥 نور ديزاد · المساعدة", (
        "بوت قائمة أعضاء فقط: رسالة مثبّتة بأسماء الأعضاء الحقيقيين "
        "(دون البوتات) قابلة للضغط لفتح البروفيل، مرتبة: المالك ثم "
        "الإدارة والمشرفون ثم الأعضاء، وتتحدث وحدها فور دخول عضو "
        "أو خروجه أو تغيّر دوره أو اسمه، دون تنبيه أي أحد.\n\n"
        "**⚙️ أوامر المشرفين**\n"
        "/قائمة-الأعضاء إنشاء القائمة وتثبيتها في قناة\n"
        "/تحديث-الأعضاء تحديث القائمة الآن\n"
        "/إيقاف-قائمة-الأعضاء إيقاف التحديث التلقائي"))
    await interaction.response.send_message(embed=embed, ephemeral=True)


if __name__ == "__main__":
    token = load_token()
    if not token:
        sys.exit("ضع توكن البوت في ملف .env بجانب bot.py هكذا: DISCORD_TOKEN=... "
                 "(لا ترسله في أي محادثة)")
    try:
        bot.run(token)
    except discord.PrivilegedIntentsRequired:
        # Server Members Intent غير مفعّلة بعد في بوابة المطورين:
        # يعمل البوت بأوامره دون تحديث فوري للقائمة بدل أن يتوقف،
        # وتعمل القائمة تلقائيًا بعد تفعيلها وإعادة التشغيل.
        print("تنبيه: فعّل Server Members Intent من بوابة Discord للمطورين "
              "(Bot ← Privileged Gateway Intents) لتفعيل قائمة الأعضاء الحية.",
              file=sys.stderr)
        fallback = NoorBot(members_intent=False)
        fallback.config = bot.config
        for command in list(bot.tree.get_commands()):
            fallback.tree.add_command(command)
        globals()["bot"] = fallback
        fallback.run(token)
