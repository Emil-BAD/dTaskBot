import asyncio

from bot.services.user_services import UserServices
from bot.services.deadline_services import DeadlineServices

from bot.services.scheduler.scheduler_services import SchedulerServices

from bot.services.utils_services import UtilsServices
from bot.services.rating_services import RatingService


class ServicesManager:
    """Класс для управления зависимостями и взаимодействия между сервисами."""
    def __init__(self):
        # Инициализация всех зависимостей
        self.scheduler_services = SchedulerServices()
        self.utils_services = UtilsServices()
        self.user_services = UserServices(
            utils_services=self.utils_services
        )
        self.deadline_services = DeadlineServices(
            user_services=self.user_services,
            scheduler_services=self.scheduler_services,
            utils_services=self.utils_services

        )
        self.rating_services = RatingService()

    def get_user_services(self) -> UserServices:
        """Получить экземпляр UserServices."""
        return self.user_services

    def get_scheduler_services(self) -> SchedulerServices:
        """Получить экземпляр SchedulerServices."""
        return self.scheduler_services

    def get_deadline_services(self) -> DeadlineServices:
        """Получить экземпляр DeadlineServices."""
        return self.deadline_services

    async def load_scheduler_jobs(self):
        methods_dict = {
            'trigger_deadline_actions': self.deadline_services.trigger_deadline_actions,
            'deadline_notification_message': self.deadline_services.deadline_notification_message,
        }
        await self.scheduler_services.load_jobs_from_db(methods_dict)

    async def load_cron_jobs(self):
        await self.scheduler_services.load_cron_jobs()

    async def start_scheduler(self):
        await self.scheduler_services.start()

service_manager = ServicesManager()