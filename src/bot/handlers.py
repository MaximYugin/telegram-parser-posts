# bot/handlers.py
from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from aiogram.filters import Command
from database.models import Channel, Settings
from sqlalchemy import select, delete
import logging

logger = logging.getLogger(__name__)

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer("Привет! Я бот для сбора постов с каналов.\n\n"
                       "Доступные команды:\n"
                       "/add_channel - добавить канал\n"
                       "/remove_channel - удалить канал\n"
                       "/list_channels - показать список каналов\n"
                       "/set_admin_chat - установить чат для постов\n"
                       "/help - показать справку")


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer("📋 Справка по командам:\n\n"
                       "🔹 /start - начать работу с ботом\n"
                       "🔹 /add_channel - добавить канал для отслеживания\n"
                       "🔹 /remove_channel - удалить канал из отслеживания\n"
                       "🔹 /list_channels - показать список отслеживаемых каналов\n"
                       "🔹 /set_admin_chat - установить чат для получения постов\n"
                       "🔹 /help - показать эту справку\n\n"
                       "💡 Для добавления канала просто отправьте @username канала\n"
                       "💡 Сначала установите админский чат командой /set_admin_chat")


@router.message(Command("list_channels"))
async def cmd_list_channels(message: Message, session):
    try:
        # Получаем список каналов из БД
        channels = await session.execute(
            select(Channel.title, Channel.channel_id)
        )
        channels = channels.fetchall()

        if not channels:
            await message.answer("Нет отслеживаемых каналов")
            return

        channel_list = "\n".join([f"• {channel.title}" for channel in channels])
        await message.answer(f"Отслеживаемые каналы:\n\n{channel_list}")
    except Exception as e:
        logger.error(f"Ошибка при получении списка каналов: {e}")
        await message.answer("Произошла ошибка при получении списка каналов")


@router.message(Command("remove_channel"))
async def cmd_remove_channel(message: Message, session):
    try:
        # Получаем список каналов из БД
        channels = await session.execute(
            select(Channel.title, Channel.channel_id)
        )
        channels = channels.fetchall()

        if not channels:
            await message.answer("Нет отслеживаемых каналов")
            return

        # Создаем клавиатуру с списком каналов
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text=channel.title,
                callback_data=f"remove_{channel.channel_id}"
            )] for channel in channels
        ])

        await message.answer("Выберите канал для удаления:", reply_markup=keyboard)
    except Exception as e:
        logger.error(f"Ошибка при получении списка каналов для удаления: {e}")
        await message.answer("Произошла ошибка при получении списка каналов")


@router.callback_query(lambda c: c.data.startswith('remove_'))
async def process_remove_channel(callback_query: CallbackQuery, session):
    try:
        channel_id = callback_query.data.replace('remove_', '')

        # Удаляем канал из БД
        await session.execute(
            delete(Channel).where(Channel.channel_id == channel_id)
        )
        await session.commit()

        await callback_query.message.edit_text(f"Канал удален из отслеживания")
        await callback_query.answer("Канал успешно удален")
    except Exception as e:
        logger.error(f"Ошибка при удалении канала: {e}")
        await session.rollback()
        await callback_query.message.edit_text("Произошла ошибка при удалении канала")
        await callback_query.answer("Ошибка при удалении канала")

@router.message(Command("set_admin_chat"))
async def cmd_set_admin_chat(message: Message, session):
    try:
        chat_id = message.chat.id
        chat_title = message.chat.title or message.chat.first_name or "Личные сообщения"
        
        # Сохраняем настройку в БД
        existing_setting = await session.execute(
            select(Settings).where(Settings.key == 'admin_chat_id')
        )
        setting = existing_setting.scalar_one_or_none()
        
        if setting:
            setting.value = str(chat_id)
        else:
            setting = Settings(key='admin_chat_id', value=str(chat_id))
            session.add(setting)
        
        await session.commit()
        
        await message.answer(f"✅ Админский чат установлен!\n\n"
                           f"📋 Чат: {chat_title}\n"
                           f"🆔 ID: {chat_id}\n\n"
                           f"Теперь все новые посты будут отправляться сюда.\n"
                           f"Добавьте каналы командой /add_channel")
    except Exception as e:
        logger.error(f"Ошибка при установке админского чата: {e}")
        await message.answer("Произошла ошибка при установке админского чата")

@router.message(Command("add_channel"))
async def cmd_add_channel(message: Message):
    await message.answer("Отправьте username канала (например: @channel)")


@router.message(F.text.startswith('@'))
async def process_channel(message: Message, session):
    try:
        channel_username = message.text

        existing_channel = await session.execute(
            select(Channel).where(Channel.channel_id == channel_username)
        )
        if existing_channel.scalar_one_or_none():
            await message.answer("Этот канал уже добавлен")
            return

        channel = Channel(
            channel_id=channel_username,
            title=channel_username
        )
        session.add(channel)
        await session.commit()
        await message.answer(f"Канал {channel_username} добавлен для парсинга")
    except Exception as e:
        logger.error(f"Ошибка при добавлении канала: {e}")
        await session.rollback()
        await message.answer("Произошла ошибка при добавлении канала")


@router.message()
async def handle_unknown_message(message: Message):
    """Обработчик для неизвестных сообщений"""
    await message.answer("Не понимаю эту команду. Используйте /help для получения справки.")


def register_handlers(dp):
    dp.include_router(router)
