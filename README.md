# Telegram Bot для сбора постов с каналов

Этот бот позволяет отслеживать новые посты из различных Telegram каналов и получать уведомления о них.

## Возможности

- Добавление каналов для отслеживания
- Удаление каналов из отслеживания
- Просмотр списка отслеживаемых каналов
- Автоматическая отправка новых постов в указанный чат
- Сохранение постов в базе данных

## Установка и запуск

### 1. Клонирование репозитория
```bash
git clone <repository-url>
cd telegram-channel-bot
```

### 2. Настройка переменных окружения

Создайте файл `.env` в корне проекта:
```env
# Telegram Bot Configuration
BOT_TOKEN=your_bot_token_here

# Telegram API Configuration (получить на https://my.telegram.org)
API_ID=your_api_id_here
API_HASH=your_api_hash_here

# Phone number for user account (для чтения каналов)
PHONE_NUMBER=+1234567890

# Database Configuration
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_DB=botdb
```

### 3. Запуск с Docker

```bash
docker-compose up -d
```

### 4. Запуск локально

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск PostgreSQL (если не используется Docker)
# Настройте DATABASE_URL в .env

# Запуск бота
python src/main.py
```

## Команды бота

- `/start` - Начать работу с ботом
- `/set_admin_chat` - Установить чат для получения постов
- `/add_channel` - Добавить канал для отслеживания
- `/remove_channel` - Удалить канал из отслеживания
- `/list_channels` - Показать список отслеживаемых каналов
- `/help` - Показать справку

## Получение необходимых токенов

### BOT_TOKEN
1. Напишите @BotFather в Telegram
2. Создайте нового бота командой `/newbot`
3. Скопируйте полученный токен

### API_ID и API_HASH
1. Перейдите на https://my.telegram.org
2. Войдите в аккаунт
3. Создайте новое приложение
4. Скопируйте API ID и API Hash

### PHONE_NUMBER
1. Укажите номер телефона в международном формате (например: +1234567890)
2. При первом запуске потребуется ввести код подтверждения из SMS

### Настройка админского чата
1. Запустите бота
2. Используйте команду `/set_admin_chat` в чате, куда хотите получать посты
3. Бот автоматически сохранит ID этого чата

## Структура проекта

```
src/
├── bot/
│   ├── handlers.py      # Обработчики команд
│   └── keyboards.py     # Клавиатуры
├── database/
│   └── models.py        # Модели базы данных
├── services/
│   └── channel_parser.py # Парсер каналов
├── config.py            # Конфигурация
└── main.py             # Точка входа
```

## Технологии

- **aiogram** - Telegram Bot API
- **Telethon** - Telegram Client API
- **SQLAlchemy** - ORM для работы с БД
- **PostgreSQL** - База данных
- **Docker** - Контейнеризация

