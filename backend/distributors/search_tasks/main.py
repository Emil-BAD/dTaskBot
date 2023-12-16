import sys
import os
import asyncio

os.chdir('..')
os.chdir('..')
sys.path.append(os.getcwd())
print(os.getcwd())
print('bRO WHAT THE FUCK!!!!!')

from distributors.search_tasks.search_tasks_consumer import search_tasks_consumer


if __name__ == '__main__':
    asyncio.run(search_tasks_consumer())
