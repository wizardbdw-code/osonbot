from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from datetime import datetime, timedelta

TOKEN = "8377322963:AAG9lC9wNwizI-DKpIpn4RHOLJbtptQkMkQ"
ADMIN_ID = 7046508393  # sening Telegram ID
bot = Bot(TOKEN)
dp = Dispatcher(bot)

# --- USERS va CONTENT ---
USERS = {}  # {user_id: {"free_until": datetime, "premium": bool}}
ANIME_LIST = {}  # {anime_name: [file_id,...]}
MOVIE_LIST = {}  # {movie_name: [file_id,...]}
CARTOON_LIST = {}  # {cartoon_name: [file_id,...]}

# Global states for admin actions
waiting_for_premium = False
waiting_for_content_name = False
current_category = None
waiting_for_video = False
current_content_name = None
current_category_list = None

# --- START ---
@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    user_id = message.from_user.id
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("Anime", "Kino", "Multfilm", "Obuna bo‘lish")
    if user_id not in USERS:
        USERS[user_id] = {"free_until": datetime.now() + timedelta(days=7), "premium": False}
        await message.reply(
            "Salom! 🎬 OsonBotga xush kelibsiz!\n"
            "Sizga 7 kun bepul kontent ochiq.",
            reply_markup=keyboard
        )
    else:
        free_until = USERS[user_id]["free_until"]
        premium = USERS[user_id]["premium"]
        if premium or datetime.now() < free_until:
            qolgan_kun = (free_until - datetime.now()).days
            await message.reply(f"Sizning bepul muddatingiz tugashiga {qolgan_kun} kun qoldi.", reply_markup=keyboard)
        else:
            await message.reply("Bepul muddatingiz tugadi. Cheksiz kirish uchun premium obuna oling 👇", reply_markup=keyboard)

# --- ADMIN PANEL ---
@dp.message_handler(commands=['admin'])
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.reply("Siz admin emassiz!")
        return
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("Anime qo‘shish", "Kino qo‘shish", "Multfilm qo‘shish", "Premium berish", "Statistika")
    await message.reply("Admin panel:", reply_markup=keyboard)

# --- PREMIUM BERISH ---
@dp.message_handler(lambda message: message.text == "Premium berish")
async def give_premium(message: types.Message):
    global waiting_for_premium
    if message.from_user.id != ADMIN_ID:
        return
    waiting_for_premium = True
    await message.reply("Foydalanuvchi ID kiriting:")

# --- CONTENT ADD HANDLER ---
@dp.message_handler(lambda message: message.text in ["Anime qo‘shish", "Kino qo‘shish", "Multfilm qo‘shish"])
async def add_content_handler(message: types.Message):
    global waiting_for_content_name, current_category
    if message.from_user.id != ADMIN_ID:
        return
    if message.text == "Anime qo‘shish":
        current_category = "anime"
    elif message.text == "Kino qo‘shish":
        current_category = "kino"
    else:
        current_category = "multfilm"
    waiting_for_content_name = True
    await message.reply("Nomini kiriting:")

# --- GENERAL MESSAGE HANDLER FOR ADMIN INPUTS ---
@dp.message_handler(lambda message: message.from_user.id == ADMIN_ID and (waiting_for_premium or waiting_for_content_name))
async def admin_input_handler(message: types.Message):
    global waiting_for_premium, waiting_for_content_name, current_category, waiting_for_video, current_content_name, current_category_list

    if waiting_for_premium:
        try:
            user_id = int(message.text)
            if user_id in USERS:
                USERS[user_id]["premium"] = True
                await message.reply(f"Foydalanuvchi {user_id} ga premium berildi!")
            else:
                await message.reply("Foydalanuvchi topilmadi.")
        except:
            await message.reply("Faqat raqam kiriting.")
        waiting_for_premium = False
        return

    if waiting_for_content_name:
        current_content_name = message.text
        if current_category == "anime":
            current_category_list = ANIME_LIST
        elif current_category == "kino":
            current_category_list = MOVIE_LIST
        else:
            current_category_list = CARTOON_LIST
        current_category_list[current_content_name] = []
        waiting_for_content_name = False
        waiting_for_video = True
        await message.reply(f"{current_content_name} uchun videolarni yuboring (birma-bir). Tugatgandan keyin /done yozing.")
        return

# --- VIDEO HANDLER ---
@dp.message_handler(content_types=types.ContentType.VIDEO)
async def add_video(video_msg: types.Message):
    global waiting_for_video, current_category_list, current_content_name
    if video_msg.from_user.id != ADMIN_ID or not waiting_for_video:
        return
    current_category_list[current_content_name].append(video_msg.video.file_id)
    await video_msg.reply(f"Video qabul qilindi! Jami: {len(current_category_list[current_content_name])} ta")

# --- DONE COMMAND ---
@dp.message_handler(commands=['done'])
async def finish(msg_done: types.Message):
    global waiting_for_video, current_content_name
    if msg_done.from_user.id != ADMIN_ID or not waiting_for_video:
        return
    waiting_for_video = False
    await msg_done.reply(f"{current_content_name} uchun barcha videolar saqlandi ✅")

# --- FOYDALANUVCHI MENYU ---
@dp.message_handler(lambda message: message.text in ["Anime", "Kino", "Multfilm"])
async def show_category(message: types.Message):
    if message.text == "Anime":
        names = ANIME_LIST.keys()
    elif message.text == "Kino":
        names = MOVIE_LIST.keys()
    else:
        names = CARTOON_LIST.keys()
    if names:
        await message.reply("Quyidagi nomlar mavjud:\n" + "\n".join(names))
    else:
        await message.reply("Hozircha hech narsa yo‘q 😅")

# --- FOYDALANUVCHI VIDEO KO‘RISH ---
@dp.message_handler(lambda message: message.text in list(ANIME_LIST.keys()) + list(MOVIE_LIST.keys()) + list(CARTOON_LIST.keys()))
async def show_videos(message: types.Message):
    name = message.text
    if name in ANIME_LIST:
        videos = ANIME_LIST[name]
    elif name in MOVIE_LIST:
        videos = MOVIE_LIST[name]
    else:
        videos = CARTOON_LIST[name]

    user_id = message.from_user.id
    free_until = USERS.get(user_id, {}).get("free_until", datetime.now())
    premium = USERS.get(user_id, {}).get("premium", False)

    # Foydalanuvchi cheksiz ko‘rish yoki 1 hafta bepul
    if premium or datetime.now() < free_until:
        limit = len(videos)
    else:
        limit = min(3, len(videos))
        if len(videos) > 3:
            await message.reply("Bepul muddatingiz tugadi. Cheksiz ko‘rish uchun premium oling 👇")

    for video_id in videos[:limit]:
        await bot.send_video(message.chat.id, video=video_id)

# --- ASOSİY MENYU ---
@dp.message_handler(commands=['menu'])
async def main_menu(message: types.Message):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add("Anime", "Kino", "Multfilm", "Obuna bo‘lish")
    await message.reply("Menyu:", reply_markup=keyboard)

# --- STATISTIKA ---
@dp.message_handler(lambda message: message.text == "Statistika")
async def stats(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    total_users = len(USERS)
    premium_users = sum(1 for u in USERS.values() if u["premium"])
    anime_count = len(ANIME_LIST)
    kino_count = len(MOVIE_LIST)
    multfilm_count = len(CARTOON_LIST)
    await message.reply(f"Statistika:\nFoydalanuvchilar: {total_users}\nPremium: {premium_users}\nAnime: {anime_count}\nKino: {kino_count}\nMultfilm: {multfilm_count}")

# --- START BOT ---
executor.start_polling(dp)