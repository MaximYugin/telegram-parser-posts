from telethon import TelegramClient, errors
from datetime import datetime
import os
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from aiogram import Bot
from database.models import Channel, Post, Settings
import logging
import asyncio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChannelParser:
    def __init__(self, session: AsyncSession, bot: Bot):
        self.api_id = os.getenv('API_ID')
        self.api_hash = os.getenv('API_HASH')
        self.bot_token = os.getenv('BOT_TOKEN')
        self.phone = os.getenv('PHONE_NUMBER')  # Номер телефона для пользовательского аккаунта
        self.admin_chat_id = os.getenv('ADMIN_CHAT_ID')  # Чат куда отправлять посты

        if not all([self.api_id, self.api_hash, self.bot_token]):
            raise ValueError("Не все необходимые переменные окружения установлены")

        # Используем пользовательский аккаунт для чтения каналов
        self.client = TelegramClient('user_session', self.api_id, self.api_hash)
        self.session = session
        self.bot = bot

    async def start(self):
        try:
            if not self.client.is_connected():
                # Запускаем с пользовательским аккаунтом
                await self.client.start(phone=self.phone)
            logger.info("Telethon клиент успешно запущен с пользовательским аккаунтом")
        except Exception as e:
            logger.error(f"Ошибка при запуске Telethon клиента: {e}")
            raise

    async def parse_channel(self, channel_username: str, limit: int = 5):
        if not self.client.is_connected():
            await self.start()

        try:
            channel = await self.client.get_entity(channel_username)
            messages = await self.client.get_messages(channel, limit=limit)

            channel_db = await self.session.execute(
                select(Channel.id).where(Channel.channel_id == channel_username)
            )
            channel_db_id = channel_db.scalar_one_or_none()

            if not channel_db_id:
                logger.warning(f"Канал {channel_username} не найден в БД")
                return

            existing_messages = await self.session.execute(
                select(Post.message_id).where(Post.channel_id == channel_db_id)
            )
            existing_ids = {msg[0] for msg in existing_messages}

            new_posts_count = 0
            for message in messages:
                if message.id not in existing_ids:
                    # Сохраняем пост в БД
                    post = Post(
                        channel_id=channel_db_id,
                        message_id=message.id,
                        content=message.text or "",
                        created_at=message.date
                    )
                    self.session.add(post)
                    
                    # Отправляем пост в админский чат
                    await self.send_post_to_admin(message, channel.title)
                    new_posts_count += 1

            await self.session.commit()
            if new_posts_count > 0:
                logger.info(f"Добавлено {new_posts_count} новых постов из канала {channel.title}")

        except errors.FloodWaitError as e:
            logger.error(f"Превышен лимит запросов к Telegram API: {e}")
            await asyncio.sleep(e.seconds)
        except Exception as e:
            logger.error(f"Ошибка при парсинге канала {channel_username}: {e}")
            await self.session.rollback()

    async def send_post_to_admin(self, message, channel_title):
        """Отправляет пост в админский чат"""
        try:
            # Получаем админский чат из БД
            admin_chat_setting = await self.session.execute(
                select(Settings.value).where(Settings.key == 'admin_chat_id')
            )
            admin_chat_id = admin_chat_setting.scalar_one_or_none()
            
            if not admin_chat_id:
                logger.warning("Админский чат не установлен. Используйте команду /set_admin_chat")
                return

            # Формируем сообщение
            post_text = f"📢 **{channel_title}**\n\n"
            
            if message.text:
                post_text += message.text
            else:
                post_text += "📎 Медиа-сообщение"
            
            # Добавляем время
            post_text += f"\n\n🕐 {message.date.strftime('%d.%m.%Y %H:%M')}"

            # Отправляем через бота
            await self.bot.send_message(
                chat_id=int(admin_chat_id),
                text=post_text,
                parse_mode='Markdown'
            )

            # Если есть медиа, пересылаем его
            if message.media and not message.text:
                try:
                    await self.bot.forward_message(
                        chat_id=int(admin_chat_id),
                        from_chat_id=message.chat_id,
                        message_id=message.id
                    )
                except Exception as e:
                    logger.error(f"Ошибка при пересылке медиа: {e}")

        except Exception as e:
            logger.error(f"Ошибка при отправке поста в админский чат: {e}")
