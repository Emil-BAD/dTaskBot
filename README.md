# DTaskBot - Платформа для фриланса в Telegram

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-green.svg)](https://fastapi.tiangolo.com/)
[![Aiogram](https://img.shields.io/badge/Aiogram-3.2.0-blue.svg)](https://docs.aiogram.dev/)
[![React](https://img.shields.io/badge/React-18.2.0-blue.svg)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16.4-blue.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue.svg)](https://www.docker.com/)

**DTaskBot** — это полнофункциональная платформа для фриланса, реализованная в виде Telegram-бота. Система позволяет клиентам создавать задачи, а фрилансерам — находить подходящие проекты и откликаться на них. Платформа включает в себя систему рейтингов, контракты, сегментацию пользователей, систему лояльности и многое другое.

## 🚀 Основные возможности

### Для клиентов
- ✅ Создание задач (обычных и сложных)
- ✅ Просмотр и управление откликами от фрилансеров
- ✅ Заключение контрактов с фрилансерами
- ✅ Система рейтингов и отзывов
- ✅ Управление профилем и настройками уведомлений
- ✅ Система лояльности

### Для фрилансеров
- ✅ Просмотр доступных задач с фильтрацией
- ✅ Отклики на задачи
- ✅ Создание и управление резюме
- ✅ Подписки на уведомления о новых задачах
- ✅ Система рейтингов и портфолио
- ✅ Управление контрактами

### Административные функции
- 🔧 Админ-панель для управления пользователями и задачами
- 🔧 Массовая рассылка сообщений
- 🔧 Управление сегментами пользователей
- 🔧 Автоматическая архивация задач
- 🔧 Мониторинг и аналитика

### Технические особенности
- 📱 Telegram Web App для удобного веб-интерфейса
- 🌐 RESTful API на FastAPI с документацией Swagger
- 🔄 Асинхронная обработка через RabbitMQ
- 📦 Хранение файлов в S3-совместимом хранилище
- ⏰ Планировщик задач (APScheduler)
- 🔐 Система аутентификации и авторизации

## 🏗️ Архитектура проекта

Проект состоит из нескольких основных компонентов:

```
dtaskbot/
├── backend/              # Backend на Python
│   ├── api/             # FastAPI роутеры и валидация
│   ├── bot/             # Telegram бот (Aiogram)
│   ├── db/              # Модели БД и CRUD операции
│   ├── distributors/    # RabbitMQ consumers для фоновых задач
│   ├── migrations/      # Alembic миграции БД
│   └── services/        # Бизнес-логика и сервисы
├── frontend/            # React веб-интерфейс (Redux)
├── WebApp/              # Telegram Web App (React + TypeScript)
├── nginx/               # Конфигурация Nginx
├── backup/              # Скрипты резервного копирования
└── docker-compose.yml   # Docker Compose конфигурация
```

## 🛠️ Технологический стек

### Backend
- **Python 3.11** — основной язык программирования
- **FastAPI** — веб-фреймворк для REST API
- **Aiogram 3.2.0** — асинхронный фреймворк для Telegram Bot API
- **SQLAlchemy 2.0** — ORM для работы с БД
- **Alembic** — миграции базы данных
- **PostgreSQL 16.4** — основная база данных
- **RabbitMQ** — брокер сообщений для асинхронных задач
- **APScheduler** — планировщик задач
- **aioboto3** — асинхронный клиент для S3
- **aio-pika** — асинхронный клиент для RabbitMQ

### Frontend
- **React 18.2.0** — UI библиотека
- **Redux Toolkit** — управление состоянием
- **React Router** — маршрутизация
- **Ant Design** — UI компоненты
- **Tailwind CSS** — стилизация
- **Axios** — HTTP клиент

### WebApp
- **React 19.0** — UI библиотека
- **TypeScript** — типизация
- **Vite** — сборщик
- **@twa-dev/sdk** — интеграция с Telegram Web App
- **Tailwind CSS** — стилизация

### Инфраструктура
- **Docker & Docker Compose** — контейнеризация
- **Nginx** — веб-сервер и reverse proxy
- **Adminer** — веб-интерфейс для БД

## 📋 Требования

Для запуска проекта необходимо установить:

- **Docker** (версия 20.10+)
- **Docker Compose** (версия 2.0+)
- **Node.js** (версия 18+) — для разработки frontend
- **Yarn** — менеджер пакетов
- **Nginx** — для production окружения

## 🚀 Быстрый старт

### 1. Клонирование репозитория

```bash
git clone https://github.com/yourusername/dtaskbot.git
cd dtaskbot
```

### 2. Настройка окружения

Создайте файл `.env` в корне проекта:

```env
# Telegram Bot
TOKEN=your_telegram_bot_token
BOT_ADDRESS=https://t.me/your_bot
ADMINS='[123456789, 987654321]'  # ID администраторов
SUPPORT=support@example.com

# Database
DB_HOST=db
DB_NAME=bot
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_PORT=5432

# Application
URL=localhost
RABBIT_HOST=rabbitmq

# S3 Storage (опционально)
S3_ENDPOINT_URL=https://storage.example.com
S3_KEY_ID=your_s3_key_id
S3_SECRET_KEY=your_s3_secret_key
S3_BUCKET_NAME=user-files

# Telegram Channel (опционально)
REQUIRED_CHANNEL_ID=-1001234567890
REQUIRED_CHANNEL_USERNAME=@your_channel

# WebApp
VITE_API_BASE_URL=http://localhost/api/v1
VITE_BOT_USERNAME=@your_bot

# Backups (опционально)
S3_BACKUPS_ACCESSKEY=your_backup_key
S3_BACKUPS_SECRETKEY=your_backup_secret
BACKUP_ALERT_BOT_TOKEN=your_alert_bot_token
BACKUP_ALERT_CHAT_ID=123456789
```

### 3. Запуск через Docker Compose

```bash
# Сборка и запуск всех сервисов
docker compose build
docker compose up -d

# Просмотр логов
docker compose logs -f

# Остановка сервисов
docker compose down
```

### 4. Применение миграций БД

Миграции применяются автоматически при запуске `tg_bot` сервиса. Если нужно применить вручную:

```bash
docker compose exec backend alembic upgrade head
```

### 5. Доступ к сервисам

После запуска сервисы будут доступны по следующим адресам:

- **Frontend**: http://localhost
- **API**: http://localhost/api/v1
- **API Docs (Swagger)**: http://localhost/api/v1/docs
- **Adminer (БД)**: http://localhost/adminer
- **WebApp**: http://localhost/webapp
- **RabbitMQ Management**: http://localhost:15672 (guest/guest)

## 🔧 Разработка

### Backend разработка

```bash
# Переход в директорию backend
cd backend

# Установка зависимостей (если запускаете локально)
pip install -r requirements.txt

# Запуск бота локально
python bot.py

# Запуск FastAPI сервера
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Создание новой миграции
alembic revision --autogenerate -m "description"

# Применение миграций
alembic upgrade head
```

### Frontend разработка

```bash
# Переход в директорию frontend
cd frontend

# Установка зависимостей
yarn install

# Запуск dev сервера
REACT_APP_DTASKBOT_API_URL=/api/v1 yarn start

# Сборка для production
REACT_APP_DTASKBOT_API_URL=/api/v1 yarn build
```

### WebApp разработка

```bash
# Переход в директорию WebApp
cd WebApp

# Установка зависимостей
yarn install

# Запуск dev сервера
yarn dev

# Сборка для production
yarn build
```

## 📁 Структура проекта

### Backend структура

```
backend/
├── api/                    # FastAPI роутеры
│   ├── routers/           # API endpoints
│   │   ├── tasks/        # Управление задачами
│   │   ├── offers/       # Управление откликами
│   │   ├── users/        # Управление пользователями
│   │   ├── messages/     # Управление сообщениями
│   │   └── segments/     # Управление сегментами
│   ├── middlewares.py    # FastAPI middleware
│   └── validation/       # Pydantic модели валидации
├── bot/                   # Telegram бот
│   ├── routers/          # Обработчики команд и callback'ов
│   ├── keyboards/        # Inline клавиатуры
│   ├── states/           # FSM состояния
│   ├── middlewares/      # Aiogram middleware
│   ├── services/         # Бизнес-логика
│   └── utils/            # Утилиты
├── db/                    # Работа с БД
│   ├── models.py         # SQLAlchemy модели
│   ├── crud.py           # CRUD операции
│   └── database.py       # Настройка подключения
├── distributors/          # RabbitMQ consumers
│   ├── new_task/         # Рассылка новых задач
│   ├── massive_messaging/# Массовая рассылка
│   ├── freelancer_massages/ # Уведомления фрилансерам
│   └── search_tasks/     # Поиск задач
└── migrations/            # Alembic миграции
```

### Основные модели БД

- **User** — пользователи (клиенты и фрилансеры)
- **Task** — задачи
- **Offer** — отклики на задачи
- **Contract** — контракты между клиентом и фрилансером
- **Rating** — рейтинги и отзывы
- **Segment** — сегменты пользователей
- **Subscription** — подписки на уведомления
- **Resume** — резюме фрилансеров
- **LoyaltyPoints** — баллы лояльности
- **SchedulerTask** — запланированные задачи

## 🔐 Безопасность

- Все секретные данные хранятся в переменных окружения
- Используется middleware для проверки прав доступа
- Валидация всех входящих данных через Pydantic
- Безопасная отправка сообщений с обработкой ошибок
- Резервное копирование БД в S3

## 📊 API Документация

После запуска проекта API документация доступна по адресу:

- **Swagger UI**: http://localhost/api/v1/docs
- **ReDoc**: http://localhost/api/v1/redoc
- **OpenAPI Schema**: http://localhost/api/v1/openapi.json

## 🧪 Тестирование

```bash
# Запуск тестов backend (если есть)
cd backend
pytest

# Запуск тестов frontend
cd frontend
yarn test
```

## 📦 Деплой

### Production окружение

1. Настройте GitLab Runner (если используется CI/CD)
2. Настройте Nginx с SSL сертификатами (Certbot)
3. Настройте переменные окружения для production
4. Запустите через Docker Compose

### Резервное копирование

Резервное копирование БД настроено автоматически через Docker контейнер `backup`. Бэкапы сохраняются в S3 и хранятся 14 дней по умолчанию.

## 🤝 Вклад в проект

Мы приветствуем вклад в развитие проекта! Пожалуйста:

1. Сделайте Fork проекта
2. Создайте feature branch (`git checkout -b feature/AmazingFeature`)
3. Закоммитьте изменения (`git commit -m 'Add some AmazingFeature'`)
4. Запушьте в branch (`git push origin feature/AmazingFeature`)
5. Откройте Pull Request

## 📝 Лицензия

Этот проект является проприетарным. Все права защищены.

## 👥 Авторы

Разработано командой DTaskBot

## 📞 Поддержка

Если у вас возникли вопросы или проблемы:

- Создайте Issue в репозитории
- Напишите на support@example.com
- Обратитесь к администраторам бота в Telegram

## 🔄 Changelog

### Версия 1.0.0
- Первый стабильный релиз
- Базовая функциональность для клиентов и фрилансеров
- Система рейтингов
- Telegram Web App
- REST API

---

**Примечание**: Этот проект находится в активной разработке. Некоторые функции могут изменяться.
