import asyncio
import logging
import json
from datetime import datetime, timedelta
import aiohttp
from aiogram import Dispatcher, Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import config
from database import get_user, create_user, update_subscription, User, Session
from functions import create_vless_profile, update_client_expiry

logger = logging.getLogger(__name__)
router = Router()

# Твои картинки
WELCOME_PHOTO = "AgACAgIAAxkBAAIDHWrfZHmwJZMXL9ZVqstt3UZa0gsOAAIpHmsbmyAAAUvb9F_ojWvYtAEAAwIAA3kAAz0E" 
SETUP_PHOTO = "AgACAgIAAxkBAAIDH2rfZHmLAuqLX6g9lEvOeQ8OK_fPAAIqHmsbmyAAAUsVerPeVYkvrAEAAwIAA3kAAz0E"       
SUPPORT_PHOTO = "AgACAgIAAxkBAAIDIWrfZHkrOgr0BoHheBiB5lYgHPSrAAIsHmsbmyAAAUuZ2FZftcjqdgEAAwIAA3kAAz0E"     
ACCOUNT_PHOTO = "AgACAgIAAxkBAAIDIWrfZHkrOgr0BoHheBiB5lYgHPSrAAIsHmsbmyAAAUuZ2FZftcjqdgEAAwIAA3kAAz0E" 

def safe_json_loads(data, default=None):
    if not data: return default
    try: return json.loads(data)
    except Exception: return default

async def clean_prev_message(bot: Bot, chat_id: int, message_id: int):
    try: await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except: pass

# 👇 ВСТРОЕННАЯ ФУНКЦИЯ ОПЛАТЫ (ТОЛЬКО TON) 👇
async def create_rub_invoice(user_id: int, price_in_rub: float = 150.0):
    CRYPTOBOT_API_TOKEN = config.CRYPTO_PAY_TOKEN
    HEADERS = {"Crypto-Pay-API-Token": CRYPTOBOT_API_TOKEN}
    BASE_URL = "https://pay.crypt.bot/api"
    
    url = f"{BASE_URL}/createInvoice"
    payload = {
        "currency_type": "fiat",
        "fiat": "RUB",
        "accepted_assets": "TON",  # 👈 ИЗМЕНЕНО НА TON (ОСТАНЕТСЯ ТОЛЬКО ОН)
        "amount": str(price_in_rub),
        "description": "VPN подписка J43",
        "payload": str(user_id),
        "paid_btn_name": "openBot",
        "paid_btn_url": "https://t.me/j43NordicVpn_bot"
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload, headers=HEADERS) as response:
            res_data = await response.json()
            if res_data.get("ok"):
                invoice = res_data["result"]
                return invoice["bot_invoice_url"], invoice["invoice_id"]
            else:
                raise Exception(f"Ошибка: {res_data}")

# --- ЛИЧНЫЙ КАБИНЕТ ---
async def show_menu(bot: Bot, chat_id: int, message_id: int = None):
    user = await get_user(chat_id)
    if not user: return
    
    now = datetime.utcnow()
    if user.subscription_end > now:
        days_left = (user.subscription_end - now).days
        status_text = f"{days_left} дн."
    else:
        status_text = "Истёк"
        
    user_login = f"@{user.username}" if user.username else user.full_name

    text = (
        f"🏠 **Главная** > 👤 **Управление VPN**\n\n"
        f"🔑 **Ваша VPN подписка**\n"
        f"┣ 🆔 ID: `{user.telegram_id}`\n"
        f"┣ 👤 Логин: `{user_login}`\n"
        f"┣ 📦 Подписка: `j43+`\n"
        f"┣ 📱 Устройства: `до 3 устройств`\n"
        f"┗ ⏳ Осталось: `{status_text}`"
    )
    
    builder = InlineKeyboardBuilder()
    if not user.trial_used:
        builder.button(text="🎁 Активировать тест на 5 дней", callback_data="get_trial")
    else:
        if user.subscription_end > now:
            builder.button(text="⚙️ Настроить VPN / Ключ", callback_data="connect")
        builder.button(text="💵 Купить подписку (150 ₽)", callback_data="pay_1")
    
    builder.button(text="❤️ Поддержать проект", callback_data="support")
    builder.adjust(1)
    
    if message_id:
        await clean_prev_message(bot, chat_id, message_id)
    
    try:
        await bot.send_photo(chat_id=chat_id, photo=ACCOUNT_PHOTO, caption=text, reply_markup=builder.as_markup(), parse_mode='Markdown')
    except Exception:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=builder.as_markup(), parse_mode='Markdown')

# --- СТАРТ ---
@router.message(Command("start"))
async def start_cmd(message: Message, bot: Bot):
    user = await get_user(message.from_user.id)
    if not user:
        user = await create_user(
            telegram_id=message.from_user.id, full_name=message.from_user.full_name,
            username=message.from_user.username, is_admin=message.from_user.id in config.ADMINS
        )
    
    if not user.trial_used:
        welcome_text = (
            "👋 Привет! Ты попал в **J43 Nordic VPN**.\n\n"
            "Мы предлагаем услуги быстрого и безопасного интернета. Никаких блокировок, рекламы и просадок скорости — только чистый трафик для твоих задач. 🚀\n\n"
            "🎁 Специально для новых пользователей у нас есть подарок: **5 дней бесплатного доступа!**\n\n"
            "Жми кнопку ниже, чтобы оценить скорость прямо сейчас 👇"
        )
        builder = InlineKeyboardBuilder()
        builder.button(text="🚀 Начать", callback_data="back_to_menu")
        try:
            await message.answer_photo(photo=WELCOME_PHOTO, caption=welcome_text, reply_markup=builder.as_markup(), parse_mode='Markdown')
        except Exception:
            await message.answer(text=welcome_text, reply_markup=builder.as_markup(), parse_mode='Markdown')
    else:
        await show_menu(bot, message.from_user.id)

@router.message(Command("reset"))
async def reset_my_account(message: Message):
    with Session() as session:
        user = session.query(User).filter_by(telegram_id=message.from_user.id).first()
        if user:
            user.trial_used = False
            user.subscription_end = datetime.utcnow()
            user.vless_profile_data = None
            session.commit()
            await message.answer("✅ Аккаунт сброшен! Напиши /start.")
        else:
            await message.answer("Тебя нет в базе.")

@router.callback_query(F.data == "get_trial")
async def get_trial(callback: CallbackQuery, bot: Bot):
    user = await get_user(callback.from_user.id)
    if user.trial_used:
        await callback.answer("❌ Вы уже использовали пробный период!", show_alert=True)
        return
        
    with Session() as session:
        db_user = session.query(User).filter_by(telegram_id=user.telegram_id).first()
        db_user.trial_used = True
        db_user.subscription_end = datetime.utcnow() + timedelta(days=config.TRIAL_DAYS)
        db_user.vless_profile_data = None 
        session.commit()
        
    await callback.answer("✅ Пробный период активирован!")
    await clean_prev_message(bot, callback.message.chat.id, callback.message.message_id)
    
    text = "🎉 **Тест активирован!**\n\nНажмите кнопку ниже, чтобы создать ключ."
    builder = InlineKeyboardBuilder()
    builder.button(text="🔑 Создать ключ", callback_data="connect")
    await bot.send_message(chat_id=callback.message.chat.id, text=text, reply_markup=builder.as_markup(), parse_mode='Markdown')

@router.callback_query(F.data.startswith("pay_"))
async def process_payment(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    months = int(callback.data.split("_")[1])
    final_price = config.calculate_price(months)
    
    try:
        invoice_url, invoice_id = await create_rub_invoice(callback.from_user.id, final_price)
        
        builder = InlineKeyboardBuilder()
        builder.button(text="💳 Перейти к оплате", url=invoice_url)
        builder.button(text="⬅️ Назад", callback_data="back_to_menu")
        builder.adjust(1)
        
        await callback.message.delete()
        await callback.message.answer(
            f"💵 **Счет на оплату {final_price} ₽**\n\n"
            "Нажмите кнопку ниже для перехода к оплате. После оплаты подписка активируется автоматически (в течение минуты).",
            reply_markup=builder.as_markup(),
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Ошибка CryptoBot: {e}")
        await callback.message.answer(f"⚠️ **Ошибка:** `{str(e)}`", parse_mode='Markdown')

@router.callback_query(F.data == "support")
async def support_project(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    await clean_prev_message(bot, callback.message.chat.id, callback.message.message_id)
    text = "💖 **Поддержать проект**\n\nВы можете сделать добровольный донат для развития сервиса. Спасибо! 🙏"
    builder = InlineKeyboardBuilder()
    builder.button(text="💸 Сделать донат", url="https://www.donationalerts.com/r/j43")
    builder.button(text="⬅️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    try:
        await callback.message.answer_photo(photo=SUPPORT_PHOTO, caption=text, reply_markup=builder.as_markup(), parse_mode='Markdown')
    except Exception:
        await callback.message.answer(text=text, reply_markup=builder.as_markup(), parse_mode='Markdown')

@router.callback_query(F.data == "connect")
async def connect_profile(callback: CallbackQuery, bot: Bot):
    user = await get_user(callback.from_user.id)
    if not user or user.subscription_end < datetime.utcnow():
        await callback.answer("⚠️ У вас нет активной подписки!")
        return
    
    await clean_prev_message(bot, callback.message.chat.id, callback.message.message_id)
    msg = await bot.send_message(chat_id=callback.message.chat.id, text="⚙️ Создаем ключ в панели, подождите...")
    
    expire_ms = int(user.subscription_end.timestamp() * 1000)
    profile_data = await create_vless_profile(user.telegram_id, expire_ms)
    
    if profile_data:
        with Session() as session:
            db_user = session.query(User).filter_by(telegram_id=user.telegram_id).first()
            db_user.vless_profile_data = json.dumps(profile_data)
            session.commit()
        
        await msg.delete()
        
        now = datetime.utcnow()
        days_left = (user.subscription_end - now).days if user.subscription_end > now else 0
        user_login = f"@{user.username}" if user.username else user.full_name
        sub_url = f"{config.SUB_BASE_URL}/{profile_data.get('sub_id')}"
        
        text = (
            "🏠 **Главная** > 👤 **Управление VPN** > 🔑 **Подписка**\n\n"
            "🔑 **Ваша VPN подписка**\n"
            f"┣ 🆔 ID: `{user.telegram_id}`\n"
            f"┣ 👤 Логин: `{user_login}`\n"
            f"┣ 📦 Подписка: `j43+`\n"
            f"┣ 📱 Устройства: `до 3 устройств`\n"
            f"┗ ⏳ Осталось: `{days_left} дн.`\n\n"
            f"🔗 `{sub_url}`\n\n"
            "💡 *Эта ссылка на вашу подписку (ключ). Ее нужно добавлять в приложение Happ.*"
        )
        
        builder = InlineKeyboardBuilder()
        builder.button(text='⚙️ Настроить VPN (Happ)', url='https://github.com/Happ-proxy/happ-desktop/releases/latest/download/setup-Happ.x64.exe')
        builder.button(text='🤖 Android (Happ)', url='https://github.com/Happ-proxy/happ-android/releases/latest/download/Happ.apk')
        builder.button(text='🍏 iOS (Happ)', url='https://apps.apple.com/app/happ-proxy-utility/id6506059829')
        builder.button(text='🍎 macOS (Happ)', url='https://github.com/Happ-proxy/happ-desktop/releases/latest/download/Happ.macOS.universal.dmg')
        builder.button(text="⬅️ В главное меню", callback_data="back_to_menu")
        builder.adjust(1, 1, 1, 1, 1)
        
        try:
            await callback.message.answer_photo(photo=SETUP_PHOTO, caption=text, reply_markup=builder.as_markup(), parse_mode='Markdown')
        except Exception:
            await callback.message.answer(text=text, reply_markup=builder.as_markup(), parse_mode='Markdown')
            
    else:
        await msg.edit_text("🛑 **Ошибка панели!** Клиент не создался. Посмотри логи в Streamlit.")

@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, bot: Bot):
    await callback.answer()
    await show_menu(bot, callback.from_user.id, callback.message.message_id)

def setup_handlers(dp: Dispatcher):
    dp.include_router(router)