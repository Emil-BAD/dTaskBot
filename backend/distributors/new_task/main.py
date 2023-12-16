import sys
import os
import asyncio

# os.chdir('..')
# os.chdir('..')
sys.path.append(os.getcwd())
print(sys.path)

from distributors.new_task.new_task_consumer import new_task_consumer


if __name__ == '__main__':
    asyncio.run(new_task_consumer())
