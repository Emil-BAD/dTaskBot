import asyncio
import uuid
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

    async def add_task(self, object_id: int, task_name: str, run_date, method):

        def async_wrapper():
            asyncio.run(method(object_id))

        random_id = uuid.uuid4().hex
        job_id = f"{object_id}_{task_name}_{random_id}"
        self.scheduler.add_job(
            async_wrapper,
            'date',
            run_date=run_date,
            id=job_id,
        )

        with SessionLocal() as session:
            task = SchedulerTask(
                object_id=object_id,
                task_name=task_name,
                job_id=job_id,
                deadline_date=run_date
            )
            session.add(task)
            session.commit()

    def remove_task(self, object_id: int, task_name: str):
        job_id = f"{object_id}_{task_name}"
        try:
            self.scheduler.remove_job(job_id)
        except Exception as e:
            print(f"Ошибка при удалении задачи: {e}")



    def stop(self):
        self.scheduler.shutdown()

    def load_tasks_from_db(self, _method):
        """
        Загружает задачи из базы данных и добавляет их в шедулер.
        """
        with SessionLocal() as session:
            scheduler_tasks = session.query(SchedulerTask).filter_by(is_completed=False).all()
            for scheduler_task in scheduler_tasks:

                def async_wrapper():
                    asyncio.run(_method(scheduler_task.object_id))

                if not self.scheduler.get_job(scheduler_task.job_id):
                    self.scheduler.add_job(
                        async_wrapper,
                        'date',
                        run_date=scheduler_task.deadline_date,
                        id=scheduler_task.job_id,
                    )

    @staticmethod
    def remove_complete_tasks():
        with SessionLocal() as session:
            session.query(SchedulerTask).filter_by(is_completed=True).delete()
            session.commit()