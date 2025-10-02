import discord
from discord.ext import commands
import json
import os

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

DATA_FILE = "levels.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

data = load_data()
invites_cache = {}

@bot.event
async def on_ready():
    print(f"✅ Бот {bot.user} запущен!")
    # сохраняем состояние инвайтов при запуске
    for guild in bot.guilds:
        invites_cache[guild.id] = await guild.invites()

def add_xp(user_id, amount):
    user_id = str(user_id)
    if user_id not in data:
        data[user_id] = {"xp": 0, "level": 1, "invites": 0}
    data[user_id]["xp"] += amount
    save_data(data)

def check_level_up(user_id):
    user_id = str(user_id)
    xp = data[user_id]["xp"]
    level = data[user_id]["level"]
    if xp >= level * 50:  # условие: 50 XP * уровень
        data[user_id]["level"] += 1
        save_data(data)
        return True
    return False

@bot.event
async def on_member_join(member):
    guild = member.guild
    new_invites = await guild.invites()
    inviter = None

    # сравнение старых и новых инвайтов
    for old, new in zip(invites_cache[guild.id], new_invites):
        if old.uses < new.uses:
            inviter = new.inviter
            break

    invites_cache[guild.id] = new_invites

    if inviter:
        add_xp(inviter.id, 10)
        data[str(inviter.id)]["invites"] += 1
        save_data(data)

        channel = guild.system_channel
        if channel:
            await channel.send(f"🎉 {inviter.mention} пригласил {member.mention} и получил **10 XP**!")

        if check_level_up(inviter.id):
            new_level = data[str(inviter.id)]["level"]
            await channel.send(f"🔥 {inviter.mention} поднял уровень до **{new_level}**!")

            # выдача роли (пример: уровень 5 = роль "Pro")
            if new_level == 5:
                role = discord.utils.get(guild.roles, name="Pro")
                if role:
                    await inviter.add_roles(role)
                    await channel.send(f"🏆 {inviter.mention} получил роль **{role.name}**!")

# ===== Команды =====

@bot.command()
async def profile(ctx, member: discord.Member = None):
    """Показать свой уровень"""
    member = member or ctx.author
    user_id = str(member.id)
    if user_id not in data:
        await ctx.send(f"{member.mention} ещё не имеет XP.")
        return
    xp = data[user_id]["xp"]
    level = data[user_id]["level"]
    invites = data[user_id]["invites"]
    await ctx.send(f"📊 {member.mention} | Уровень: **{level}**, XP: **{xp}**, Приглашено: **{invites}**")

@bot.command()
async def top(ctx):
    """Топ-5 по XP"""
    if not data:
        await ctx.send("Пока пусто 😢")
        return
    sorted_users = sorted(data.items(), key=lambda x: x[1]["xp"], reverse=True)[:5]
    msg = "🏆 Топ-5 игроков:\n"
    for i, (user_id, stats) in enumerate(sorted_users, 1):
        user = await bot.fetch_user(int(user_id))
        msg += f"{i}. {user.name} — {stats['xp']} XP (Lvl {stats['level']})\n"
    await ctx.send(msg)

@bot.command()
async def invites(ctx, member: discord.Member = None):
    """Показать количество приглашённых"""
    member = member or ctx.author
    user_id = str(member.id)
    if user_id not in data:
        await ctx.send(f"{member.mention} ещё никого не пригласил.")
        return
    await ctx.send(f"🔗 {member.mention} пригласил **{data[user_id]['invites']}** человек(а).")

# ==================

bot.run(os.environ["DISCORD_TOKEN"])
