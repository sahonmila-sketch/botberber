import asyncio
import logging
import time
import os
from typing import Any, Awaitable, Callable, Dict

from aiogram import Bot, Dispatcher, BaseMiddleware, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID", "5711121136") 
WEBSITE_URL = "https://your-website-url.com"

# Memory for support messages
SUPPORT_MESSAGES: list[dict[str, Any]] = []

class SupportStates(StatesGroup):
    waiting_for_message = State()

class AntiSpamMiddleware(BaseMiddleware):
    def __init__(self, limit_seconds: float = 1.0):
        self.limit_seconds = limit_seconds
        self.users: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        current_time = time.time()
        
        last_time = self.users.get(user_id)
        if last_time and current_time - last_time < self.limit_seconds:
            # Silent drop for spam
            return
            
        self.users[user_id] = current_time
        return await handler(event, data)


dp = Dispatcher()
# Register the middleware for all incoming messages
dp.message.middleware(AntiSpamMiddleware(limit_seconds=1.0))

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    welcome_text = (
        "✂️ Assalomu alaykum, Kolya! ✂️\n\n"
        "💈 Barbershopimizga qosh kelibsiz!\n\n"
        "Bizde siz uchun:\n"
        "✅ Professional shash tarez\n"
        "✅ Qolay sumalar\n"
        "✅ Tez ham sipatli xizmetler\n\n"
        "📞 Jaziliw yaki biz benen bag'laniw uchun\n"
        "tomendegi tuymeni basin!\n\n"
        "━━━━━━━━━━━━━━━━\n"
        "🇷🇺 Добро пожаловать в нашу барбершоп!"
    )
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌐 Visit Website", url=WEBSITE_URL)],
            [InlineKeyboardButton(text="👤 Profil", callback_data="show_profile")],
            [InlineKeyboardButton(text="💬 Supportga xabar", callback_data="start_support")],
            [InlineKeyboardButton(text="👤 Admin Bilan Aloqa", url="https://t.me/MrBarslkBr")],
        ]
    )
    
    await message.answer(welcome_text, reply_markup=keyboard)



def get_profile_text(user_id: int, full_name: str, username: str) -> str:
    status = "👤 Foydalanuvchi"
    if str(user_id) == ADMIN_ID:
        status = "⚡️ Admin"
    
    username_text = f"@{username}" if username else "Mavjud emas"
    
    return (
        "👤 **Sizning Profilingiz**\n"
        "━━━━━━━━━━━━━━━\n"
        f"🆔 ID: `{user_id}`\n"
        f"👤 Ism: {full_name}\n"
        f"📧 Username: {username_text}\n"
        f"🛡 Status: {status}\n"
        "━━━━━━━━━━━━━━━"
    )

@dp.callback_query(lambda c: c.data == "show_profile")
async def show_profile_callback(callback: CallbackQuery) -> None:
    text = get_profile_text(
        callback.from_user.id,
        callback.from_user.full_name,
        callback.from_user.username
    )
    await callback.message.answer(text, parse_mode="Markdown")
    await callback.answer()

@dp.callback_query(lambda c: c.data == "start_support")
async def start_support_callback(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer("📝 Iltimos, support uchun xabaringizni yozib qoldiring:")
    await state.set_state(SupportStates.waiting_for_message)
    await callback.answer()

@dp.message(SupportStates.waiting_for_message)
async def process_support_message(message: Message, state: FSMContext, bot: Bot) -> None:
    msg_data = {
        "user_id": message.from_user.id,
        "full_name": message.from_user.full_name,
        "username": message.from_user.username,
        "text": message.text,
        "time": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    SUPPORT_MESSAGES.append(msg_data)
    
    await message.answer("✅ Xabaringiz yuborildi! Tez orada javob beramiz.")
    await state.clear()
    
    # Notify admin
    try:
        await bot.send_message(
            ADMIN_ID, 
            f"📩 Yangi xabar!\n\nKimdan: {message.from_user.full_name}\nID: {message.from_user.id}\n\nXabar: {message.text}"
        )
    except Exception:
        pass

@dp.message(Command("admin"))
async def admin_panel_handler(message: Message) -> None:
    if str(message.from_user.id) != ADMIN_ID:
        return # Faqat admin uchun

    if not SUPPORT_MESSAGES:
        await message.answer("📭 Hozircha xabarlar yo'q.")
        return

    report = "📋 **Userlar so'rovlari:**\n\n"
    for i, m in enumerate(SUPPORT_MESSAGES[-10:], 1): # Oxirgi 10 ta
        report += (
            f"{i}. 👤 {m['full_name']} (@{m['username'] or 'yoq'})\n"
            f"📅 {m['time']}\n"
            f"💬 {m['text']}\n"
            "------------------\n"
        )
    
    await message.answer(report, parse_mode="Markdown")

@dp.message(lambda message: message.text == "/profil")
async def command_profil_handler(message: Message) -> None:
    text = get_profile_text(
        message.from_user.id,
        message.from_user.full_name,
        message.from_user.username
    )
    await message.answer(text, parse_mode="Markdown")


@dp.message()
async def any_other_message_handler(message: Message) -> None:
    await message.answer("Boshlash uchun /start buyrug'ini bosing!")
    if message.text == "👤Admin Bilan Oloqa":
        await message.answer("Admin bilan aloqa uchun:")


async def main() -> None:
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped!")
