# main.py
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from bot.handlers import register_handlers
from config import BOT_TOKEN, DB_URL
from database.models import Base
from services.channel_parser import ChannelParser
from sqlalchemy import select
from database.models import Channel
from middleware import DatabaseMiddleware


async def parse_channels(session: AsyncSession, parser: ChannelParser):
    while True:
        try:
            channels = await session.execute(select(Channel.channel_id))
            for channel in channels.scalars():
                await parser.parse_channel(channel)
            await asyncio.sleep(300)
        except Exception as e:
            print(f"Ошибка парсинга: {e}")


async def main():
    if not BOT_TOKEN:
        print("Ошибка: BOT_TOKEN не установлен")
        return

    storage = MemoryStorage()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=storage)

    try:
        engine = create_async_engine(DB_URL)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        session = async_session()

        # Добавляем middleware для передачи сессии
        dp.message.middleware(DatabaseMiddleware(session))
        dp.callback_query.middleware(DatabaseMiddleware(session))
        
        parser = ChannelParser(session, bot)
        await parser.start()

        parsing_task = asyncio.create_task(parse_channels(session, parser))
        register_handlers(dp)

        try:
            await dp.start_polling(bot)
        finally:
            parsing_task.cancel()
            await parser.client.disconnect()
            await session.close()
    except Exception as e:
        print(f"Ошибка при запуске бота: {e}")


if __name__ == "__main__":
    asyncio.run(main())
