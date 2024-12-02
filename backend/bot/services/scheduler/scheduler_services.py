import asyncio
from functools import partial

from apscheduler.schedulers.background import BackgroundScheduler
from db.database import SessionLocal
from db.models import SchedulerTask


class SchedulerServices:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SchedulerServices, cls).__new__(cls, *args, **kwargs)
            cls._instance.scheduler = BackgroundScheduler()
            cls._instance.scheduler.start()
        return cls._instance

    async def add_task(self, contract_id: int, task_name: str, deadline_date, method):

        job_id = f"{contract_id}_{task_name}"
        self.scheduler.add_job(
            method,
            'date',
            run_date=deadline_date,
            id=job_id,
        )

        with SessionLocal() as session:
            task = SchedulerTask(
                contract_id=contract_id,
                task_name=task_name,
                deadline_date=deadline_date
            )
            session.add(task)
            session.commit()

    def load_tasks_from_db(self, deadline_service):
        """
        Загружает задачи из базы данных и добавляет их в шедулер.
        """
        with SessionLocal() as session:
            tasks = session.query(SchedulerTask).filter_by(is_completed=False).all()

            def async_wrapper(coro):
                """
                Обёртка для вызова асинхронных методов внутри APScheduler.
                """
                asyncio.run(coro)

            for task in tasks:
                job_id = f"{task.contract_id}_{task.task_name}"
                if not self.scheduler.get_job(job_id):
                    method = partial(async_wrapper, deadline_service.check_deadline(task.contract_id))
                    self.scheduler.add_job(
                        method,
                        'date',
                        run_date=task.deadline_date,
                        id=job_id,
                    )

    def remove_task(self, contract_id: int, task_name: str):
        job_id = f"{contract_id}_{task_name}"
        try:
            self.scheduler.remove_job(job_id)
            print(f"Задача '{job_id}' для пользователя {job_id} удалена.")
        except Exception as e:
            print(f"Ошибка при удалении задачи: {e}")

    def list_tasks(self):
        jobs = self.scheduler.get_jobs()
        for job in jobs:
            print(f"ID задачи: {job.id}, Время выполнения: {job.next_run_time}")

    def stop(self):
        self.scheduler.shutdown()
        print("Планировщик остановлен.")
