from dotenv import load_dotenv
from os import getenv

# Получаем секретные данные с файла .env
load_dotenv()

DB_USER = getenv('DB_USER')  # имя пользователя БД
DB_PASSWORD = getenv('DB_PASSWORD')  # пароль пользователя БД
DB_NAME = getenv('DB_NAME')  # название БД
DB_HOST = getenv('DB_HOST')  # хост БД
DB_PORT = getenv('DB_PORT')  # порт БД

# ссылка для доступа к БД
DATABASE_URL = f'postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'

