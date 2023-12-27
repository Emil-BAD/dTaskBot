from dotenv import load_dotenv
from json import loads
from os import getenv
from aiogram import Bot, Dispatcher

# Получаем секретные данные с файла .env
load_dotenv()

print(getenv('ADMINS'))
ADMINS = loads(getenv('ADMINS'))

DB_USER = getenv('DB_USER')  # имя пользователя БД
DB_PASSWORD = getenv('DB_PASSWORD')  # пароль пользователя БД
DB_NAME = getenv('DB_NAME')  # название БД
DB_HOST = getenv('DB_HOST')  # хост БД
DB_PORT = getenv('DB_PORT')  # порт БД
TOKEN = getenv('TOKEN')  # токен бота телеграм
URL = getenv('URL')  # ссылка на бэк
RABBIT_HOST = getenv('RABBIT_HOST')  # хост реббитмк

# ссылка для доступа к БД
DATABASE_URL = f'postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

# экземпляры для работы с aiogram: клиент бота и диспетчер
bot = Bot(TOKEN, parse_mode='HTML')
dp = Dispatcher()

FASTAPI_TAGS = [
    {
        'name': 'tasks',
        'description': 'API endpoints for managing tasks'
    },
    {
        'name': 'offers',
        'description': 'API endpoints for managing offers'
    }
]
