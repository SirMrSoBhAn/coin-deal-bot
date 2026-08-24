from rubka import Robot, Message
import random
import time
import json
import os

# ==================================================
# SETTINGS
# ==================================================

TOKEN = os.getenv("BOT_TOKEN")
OWNER_SETUP_KEY = os.getenv("OWNER_SETUP_KEY", "12357890")

DATA_FILE = "coin_deal_data.json"

WORK_COOLDOWN = 6 * 60 * 60
MIN_WORK = 10
MAX_WORK = 60

MIN_GUESS = 1
MAX_GUESS = 500

DUEL_EXPIRE = 10 * 60

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is not set!")

bot = Robot(token=TOKEN)

players = {}
owner_id = None
admins = []
banned_users = []
duels = {}


# ==================================================
# DATABASE
# ==================================================

def load_data():
    global players, owner_id, admins, banned_users

    if not os.path.exists(DATA_FILE):
        return

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        players = data.get("players", {})
        owner_id = data.get("owner_id")
        admins = data.get("admins", [])
        banned_users = data.get("banned_users", [])

    except Exception as e:
        print("Database error:", e)


def save_data():
    try:
        data = {
            "players": players,
            "owner_id": owner_id,
            "admins": admins,
            "banned_users": banned_users
        }

        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(
                data,
                f,
                ensure_ascii=False,
                indent=2
            )

    except Exception as e:
        print("Save error:", e)


load_data()


# ==================================================
# USERS / ROLES
# ==================================================

def create_player(user_id):
    user_id = str(user_id)

    if user_id not in players:
        players[user_id] = {
            "coins": 0,
            "last_work": 0,
            "wins": 0,
            "losses": 0,
            "duels": 0,
            "earned": 0
        }

        save_data()


def is_owner(user_id):
    return owner_id is not None and str(user_id) == str(owner_id)


def is_admin(user_id):
    return str(user_id) in admins


def is_manager(user_id):
    return is_owner(user_id) or is_admin(user_id)


def is_banned(user_id):
    return str(user_id) in banned_users


# ==================================================
# DUEL
# ==================================================

def get_active_duel(user_id):
    user_id = str(user_id)

    for code, duel in duels.items():

        if duel["creator"] == user_id:
            return code, duel

        if duel["opponent"] == user_id:
            return code, duel

    return None, None


def clean_old_duels():

    now = time.time()

    expired = []

    for code, duel in duels.items():

        if now - duel["created_at"] > DUEL_EXPIRE:
            expired.append(code)

    for code in expired:
        del duels[code]


# ==================================================
# START
# ==================================================

@bot.on_message(commands=["start"])
async def start(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if is_banned(user_id):
        await message.reply(
            "🚫 شما از استفاده از ربات محروم هستید."
        )
        return

    create_player(user_id)

    await message.reply(
        "━━━━━━━━━━━━━━━━━━━━\n"
        "🪙 COIN DEAL\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "🤖 ربات آماده است!\n\n"
        "📖 آموزش:\n"
        "/help"
    )


# ==================================================
# HELP
# ==================================================

@bot.on_message(commands=["help"])
async def help_command(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    text = (
        "📖 ━━━ COIN DEAL HELP ━━━\n\n"

        "🪙 سیستم Coin\n\n"

        "💼 /work\n"
        "هر ۶ ساعت Coin دریافت کن.\n\n"

        "👤 /profile\n"
        "پروفایل و موجودی.\n\n"

        "🏆 /top\n"
        "برترین بازیکنان.\n\n"

        "⚔️ /duel [تعداد دلخواه]\n"
        "ساخت دوئل با Coin دلخواه.\n\n"

        "🎯 حدس عدد بین ۱ تا ۵۰۰\n"
        "کسی که به عدد مخفی نزدیک‌تر باشد برنده است.\n\n"

        "🤝 مساوی = برگشت شرط."
    )

    if is_manager(user_id):
        text += "\n\n👑 /adminhelp"

    await message.reply(text)


# ==================================================
# ADMIN HELP
# ==================================================

@bot.on_message(commands=["adminhelp"])
async def adminhelp(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        await message.reply(
            "❌ شما دسترسی مدیریتی ندارید."
        )
        return

    text = (
        "👑 ━━━ ADMIN HELP ━━━\n\n"

        "🪙 مدیریت Coin:\n"
        "/addcoin ID مقدار\n"
        "/removecoin ID مقدار\n"
        "/balance ID\n\n"

        "🚫 مدیریت کاربران:\n"
        "/ban ID\n"
        "/unban ID\n\n"

        "📊 آمار:\n"
        "/stats\n"
    )

    if is_owner(user_id):
        text += (
            "\n👑 فقط OWNER:\n"
            "/addadmin ID\n"
            "/deladmin ID\n"
            "/broadcast متن\n"
        )

    await message.reply(text)


# ==================================================
# PROFILE
# ==================================================

@bot.on_message(commands=["profile"])
async def profile(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    create_player(user_id)

    data = players[user_id]

    if is_owner(user_id):
        role = "👑 OWNER"
    elif is_admin(user_id):
        role = "🛡️ ADMIN"
    else:
        role = "👤 PLAYER"

    await message.reply(
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{role}\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🪙 موجودی: {data['coins']} Coin\n"
        f"⚔️ دوئل‌ها: {data['duels']}\n"
        f"🏆 برد: {data['wins']}\n"
        f"💀 باخت: {data['losses']}\n"
        f"💰 Coin برنده‌شده: {data['earned']}"
    )


# ==================================================
# WORK
# ==================================================

@bot.on_message(commands=["work"])
async def work(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    create_player(user_id)

    now = time.time()
    last_work = players[user_id]["last_work"]

    if now - last_work < WORK_COOLDOWN:

        remaining = int(
            WORK_COOLDOWN - (now - last_work)
        )

        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        seconds = remaining % 60

        await message.reply(
            "⏳ هنوز وقت کار بعدی نرسیده!\n\n"
            f"🕐 {hours:02d}:{minutes:02d}:{seconds:02d}"
        )
        return

    reward = random.randint(
        MIN_WORK,
        MAX_WORK
    )

    players[user_id]["coins"] += reward
    players[user_id]["last_work"] = now

    save_data()

    await message.reply(
        "💼 کار انجام شد!\n\n"
        f"🪙 +{reward} Coin\n"
        f"💰 موجودی: {players[user_id]['coins']} Coin\n\n"
        "⏰ کار بعدی ۶ ساعت دیگه."
    )


# ==================================================
# TOP
# ==================================================

@bot.on_message(commands=["top"])
async def top(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    sorted_players = sorted(
        players.items(),
        key=lambda x: x[1].get("coins", 0),
        reverse=True
    )

    if not sorted_players:
        await message.reply(
            "🏆 هنوز بازیکنی وجود ندارد."
        )
        return

    text = "🏆 ━━━ TOP 10 ━━━\n\n"

    for i, (uid, data) in enumerate(
        sorted_players[:10],
        start=1
    ):
        text += (
            f"{i}. 👤 {uid}\n"
            f"   🪙 {data.get('coins', 0)} Coin\n\n"
        )

    await message.reply(text)


# ==================================================
# DUEL CREATE
# ==================================================

@bot.on_message(commands=["duel"])
async def duel(bot: Robot, message: Message):

    clean_old_duels()

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    create_player(user_id)

    parts = message.text.split()

    if len(parts) != 2:

        await message.reply(
            "⚔️ نحوه استفاده:\n\n"
            "/duel [تعداد دلخواه]\n\n"
            "مثال:\n"
            "/duel 15"
        )
        return

    try:
        amount = int(parts[1])
    except:
        await message.reply(
            "❌ مقدار Coin باید عدد باشد."
        )
        return

    if amount <= 0:
        await message.reply(
            "❌ مقدار باید بیشتر از صفر باشد."
        )
        return

    code, active = get_active_duel(user_id)

    if active:
        await message.reply(
            "⚠️ شما یک دوئل فعال دارید."
        )
        return

    if players[user_id]["coins"] < amount:

        await message.reply(
            "⚠️ موجودی کافی نیست!\n\n"
            f"🪙 شرط: {amount} Coin\n"
            f"💰 موجودی: {players[user_id]['coins']} Coin"
        )
        return

    code = str(random.randint(1000, 9999))

    while code in duels:
        code = str(random.randint(1000, 9999))

    duels[code] = {
        "creator": user_id,
        "opponent": None,
        "amount": amount,
        "secret": None,
        "guesses": {},
        "created_at": time.time()
    }

    await message.reply(
        "⚔️🔥 مبارزه جدید!\n\n"
        f"🪙 شرط: {amount} Coin\n\n"
        "🎯 عدد بین ۱ تا ۵۰۰ خواهد بود.\n\n"
        "📋 کد دوئل:\n"
        f"{code}\n\n"
        "⚡ حریف فقط همین کد ۴ رقمی رو بفرسته."
    )


# ==================================================
# OWNER LOGIN
# ==================================================

@bot.on_message(commands=["admin"])
async def admin_command(bot: Robot, message: Message):

    global owner_id

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    if is_manager(user_id):

        await message.reply(
            "👑 دسترسی مدیریتی فعال است.\n\n"
            "📖 /adminhelp"
        )
        return

    parts = message.text.split()

    if owner_id is None:

        if len(parts) != 2:

            await message.reply(
                "🔐 برای ورود Owner:\n\n"
                "/admin رمز"
            )
            return

        if parts[1] != OWNER_SETUP_KEY:

            await message.reply(
                "❌ رمز اشتباه است."
            )
            return

        owner_id = user_id

        save_data()

        await message.reply(
            "👑 تبریک!\n\n"
            "شما با موفقیت به عنوان\n"
            "⭐ OWNER\n"
            "ثبت شدید.\n\n"
            "🔐 دسترسی کامل مدیریتی فعال شد."
        )
        return

    await message.reply(
        "❌ شما دسترسی مدیریتی ندارید."
    )


# ==================================================
# ADD COIN
# ==================================================

@bot.on_message(commands=["addcoin"])
async def addcoin(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    parts = message.text.split()

    if len(parts) != 3:
        await message.reply(
            "/addcoin ID مقدار"
        )
        return

    target = parts[1]

    try:
        amount = int(parts[2])
    except:
        await message.reply(
            "❌ مقدار باید عدد باشد."
        )
        return

    if amount <= 0:
        await message.reply(
            "❌ مقدار نامعتبر است."
        )
        return

    create_player(target)

    players[target]["coins"] += amount

    save_data()

    await message.reply(
        "🪙 Coin اضافه شد!\n\n"
        f"👤 {target}\n"
        f"➕ {amount} Coin\n"
        f"💰 موجودی: {players[target]['coins']} Coin"
    )


# ==================================================
# REMOVE COIN
# ==================================================

@bot.on_message(commands=["removecoin"])
async def removecoin(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    parts = message.text.split()

    if len(parts) != 3:
        await message.reply(
            "/removecoin ID مقدار"
        )
        return

    target = parts[1]

    try:
        amount = int(parts[2])
    except:
        await message.reply(
            "❌ مقدار باید عدد باشد."
        )
        return

    if amount <= 0:
        await message.reply(
            "❌ مقدار نامعتبر است."
        )
        return

    create_player(target)

    players[target]["coins"] = max(
        0,
        players[target]["coins"] - amount
    )

    save_data()

    await message.reply(
        "🪙 Coin کم شد!\n\n"
        f"👤 {target}\n"
        f"➖ {amount} Coin\n"
        f"💰 موجودی: {players[target]['coins']} Coin"
    )


# ==================================================
# BALANCE
# ==================================================

@bot.on_message(commands=["balance"])
async def balance(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    parts = message.text.split()

    if len(parts) != 2:
        await message.reply(
            "/balance ID"
        )
        return

    target = parts[1]

    create_player(target)

    await message.reply(
        f"👤 {target}\n"
        f"🪙 موجودی: {players[target]['coins']} Coin"
    )


# ==================================================
# BAN
# ==================================================

@bot.on_message(commands=["ban"])
async def ban(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    parts = message.text.split()

    if len(parts) != 2:
        await message.reply(
            "/ban ID"
        )
        return

    target = parts[1]

    if is_manager(target):
        await message.reply(
            "❌ نمی‌توانی Owner/Admin را بن کنی."
        )
        return

    if target not in banned_users:
        banned_users.append(target)

    save_data()

    await message.reply(
        f"🚫 کاربر {target} بن شد."
    )


# ==================================================
# UNBAN
# ==================================================

@bot.on_message(commands=["unban"])
async def unban(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    parts = message.text.split()

    if len(parts) != 2:
        await message.reply(
            "/unban ID"
        )
        return

    target = parts[1]

    if target in banned_users:
        banned_users.remove(target)

    save_data()

    await message.reply(
        f"✅ کاربر {target} آن‌بن شد."
    )


# ==================================================
# STATS
# ==================================================

@bot.on_message(commands=["stats"])
async def stats(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_manager(user_id):
        return

    total_coins = sum(
        data.get("coins", 0)
        for data in players.values()
    )

    total_duels = sum(
        data.get("duels", 0)
        for data in players.values()
    )

    await message.reply(
        "📊 ━━━ BOT STATS ━━━\n\n"
        f"👥 کاربران: {len(players)}\n"
        f"🪙 کل Coin: {total_coins}\n"
        f"⚔️ دوئل: {total_duels}\n"
        f"🚫 بن‌شده: {len(banned_users)}\n"
        f"👑 Adminها: {len(admins)}"
    )


# ==================================================
# ADD ADMIN - OWNER ONLY
# ==================================================

@bot.on_message(commands=["addadmin"])
async def addadmin(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_owner(user_id):

        await message.reply(
            "❌ فقط OWNER می‌تواند ادمین اضافه کند."
        )
        return

    parts = message.text.split()

    if len(parts) != 2:

        await message.reply(
            "/addadmin ID"
        )
        return

    target = parts[1]

    if target == owner_id:

        await message.reply(
            "⚠️ این کاربر خود OWNER است."
        )
        return

    if target not in admins:

        admins.append(target)
        save_data()

        await message.reply(
            "🛡️ ADMIN جدید اضافه شد!\n\n"
            f"👤 {target}"
        )

    else:

        await message.reply(
            "⚠️ این کاربر از قبل ADMIN است."
        )


# ==================================================
# DELETE ADMIN - OWNER ONLY
# ==================================================

@bot.on_message(commands=["deladmin"])
async def deladmin(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_owner(user_id):

        await message.reply(
            "❌ فقط OWNER می‌تواند ادمین حذف کند."
        )
        return

    parts = message.text.split()

    if len(parts) != 2:

        await message.reply(
            "/deladmin ID"
        )
        return

    target = parts[1]

    if target in admins:

        admins.remove(target)
        save_data()

        await message.reply(
            f"✅ دسترسی ADMIN کاربر {target} حذف شد."
        )

    else:

        await message.reply(
            "⚠️ این کاربر ADMIN نیست."
        )


# ==================================================
# BROADCAST - OWNER ONLY
# ==================================================

@bot.on_message(commands=["broadcast"])
async def broadcast(bot: Robot, message: Message):

    user_id = str(message.sender_id)

    if not is_owner(user_id):

        await message.reply(
            "❌ فقط OWNER می‌تواند Broadcast بزند."
        )
        return

    parts = message.text.split(" ", 1)

    if len(parts) != 2:

        await message.reply(
            "/broadcast متن پیام"
        )
        return

    text = parts[1]

    sent = 0
    failed = 0

    await message.reply(
        "📢 ارسال پیام شروع شد..."
    )

    for target in list(players.keys()):

        if target in banned_users:
            continue

        try:

            await bot.send_message(
                target,
                "📢 پیام مدیریت\n\n" + text
            )

            sent += 1

        except:

            failed += 1

    await message.reply(
        "📢 Broadcast تمام شد.\n\n"
        f"✅ موفق: {sent}\n"
        f"❌ ناموفق: {failed}"
    )


# ==================================================
# NUMBER / DUEL CODE
# ==================================================

@bot.on_message()
async def number_handler(
    bot: Robot,
    message: Message
):

    clean_old_duels()

    user_id = str(message.sender_id)

    if is_banned(user_id):
        return

    text = message.text.strip()

    if not text.isdigit():
        return

    number = int(text)

    create_player(user_id)

    active_code, active_duel = get_active_duel(user_id)

    # ==================================================
    # ACTIVE DUEL
    # ==================================================

    if active_duel is not None:

        if active_duel["opponent"] is not None:

            if number < MIN_GUESS or number > MAX_GUESS:

                await message.reply(
                    "❌ حدس باید بین ۱ تا ۵۰۰ باشد."
                )
                return

            if user_id in active_duel["guesses"]:

                await message.reply(
                    "⚠️ حدست قبلاً ثبت شده!"
                )
                return

            active_duel["guesses"][user_id] = number

            if len(active_duel["guesses"]) < 2:

                await message.reply(
                    f"🎯 حدس {number} ثبت شد!\n"
                    "⏳ منتظر حریف..."
                )
                return

            creator = active_duel["creator"]
            opponent = active_duel["opponent"]

            secret = active_duel["secret"]

            creator_guess = active_duel["guesses"][creator]
            opponent_guess = active_duel["guesses"][opponent]

            creator_distance = abs(
                secret - creator_guess
            )

            opponent_distance = abs(
                secret - opponent_guess
            )

            amount = active_duel["amount"]
            prize = amount * 2

            # DRAW
            if creator_distance == opponent_distance:

                players[creator]["coins"] += amount
                players[opponent]["coins"] += amount

                players[creator]["duels"] += 1
                players[opponent]["duels"] += 1

                save_data()

                await message.reply(
                    "🤝 ━━━ مساوی! ━━━\n\n"
                    f"🎯 عدد واقعی: {secret}\n\n"
                    f"👤 {creator}: {creator_guess}\n"
                    f"👤 {opponent}: {opponent_guess}\n\n"
                    "🪙 Coin هر دو نفر برگشت داده شد."
                )

                del duels[active_code]
                return

            if creator_distance < opponent_distance:

                winner = creator
                loser = opponent

            else:

                winner = opponent
                loser = creator

            players[winner]["coins"] += prize

            players[winner]["wins"] += 1
            players[loser]["losses"] += 1

            players[winner]["duels"] += 1
            players[loser]["duels"] += 1

            players[winner]["earned"] += prize

            save_data()

            await message.reply(
                "━━━━━━━━━━━━━━━━━━━━\n"
                "🏆 DUEL FINISHED!\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                f"🎯 عدد واقعی: {secret}\n\n"
                f"👤 {creator}: {creator_guess}\n"
                f"📏 فاصله: {creator_distance}\n\n"
                f"👤 {opponent}: {opponent_guess}\n"
                f"📏 فاصله: {opponent_distance}\n\n"
                f"🏆 برنده: {winner}\n"
                f"💰 جایزه: {prize} Coin\n"
                "━━━━━━━━━━━━━━━━━━━━"
            )

            del duels[active_code]
            return

    # ==================================================
    # JOIN DUEL WITH 4 DIGIT CODE
    # ==================================================

    if len(text) != 4:
        return

    code = text

    if code not in duels:
        return

    duel_data = duels[code]

    creator = duel_data["creator"]
    amount = duel_data["amount"]

    if creator == user_id:

        await message.reply(
            "❌ نمی‌توانی وارد دوئل خودت شوی."
        )
        return

    other_code, other_duel = get_active_duel(user_id)

    if other_duel is not None:

        await message.reply(
            "⚠️ شما یک دوئل فعال دارید."
        )
        return

    create_player(creator)

    if players[creator]["coins"] < amount:

        await message.reply(
            "❌ موجودی بازیکن اول کافی نیست.\n"
            "دوئل لغو شد."
        )

        del duels[code]
        return

    if players[user_id]["coins"] < amount:

        await message.reply(
            "⚠️ موجودی شما کافی نیست!\n\n"
            f"🪙 مبلغ لازم: {amount} Coin\n"
            f"💰 موجودی: {players[user_id]['coins']} Coin"
        )
        return

    players[creator]["coins"] -= amount
    players[user_id]["coins"] -= amount

    duel_data["opponent"] = user_id

    duel_data["secret"] = random.randint(
        MIN_GUESS,
        MAX_GUESS
    )

    duel_data["guesses"] = {}

    save_data()

    prize = amount * 2

    await message.reply(
        "⚔️🔥 دوئل شروع شد!\n\n"
        f"👤 {creator} 🆚 {user_id}\n"
        f"🪙 جایزه: {prize} Coin\n\n"
        "🎯 عدد مخفی انتخاب شد.\n"
        "بین ۱ تا ۵۰۰ حدس بزنید.\n\n"
        "📩 هر دو نفر حدس خود را ارسال کنند."
    )


# ==================================================
# RUN
# ==================================================

print("🪙 COIN DEAL")
print("🤖 ربات فعال شد!")

bot.run()
