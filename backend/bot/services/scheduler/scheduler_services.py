from apscheduler.schedulers.background import BackgroundScheduler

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