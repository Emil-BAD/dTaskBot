from bot.services.user_services import UserServices
from bot.services.deadline_services import DeadlineServices

from bot.services.scheduler.scheduler_services import SchedulerServices

class ServicesManager:
    """Класс для управления зависимостями и взаимодействия между сервисами."""
    def __init__(self):
        # Инициализация всех зависимостей
        self.user_services = UserServices()
        self.scheduler_services = SchedulerServices()
        self.deadline_services = DeadlineServices(
            user_services=self.user_services,
            scheduler_services=self.scheduler_services,
        )

    def get_user_services(self) -> UserServices:
        """Получить экземпляр UserServices."""
        return self.user_services

    def get_scheduler_services(self) -> SchedulerServices:
        """Получить экземпляр SchedulerServices."""
        return self.scheduler_services

    def get_deadline_services(self) -> DeadlineServices:
        """Получить экземпляр DeadlineServices."""
        return self.deadline_services

    def load_scheduler_tasks(self):
        self.scheduler_services.load_tasks_from_db(self.deadline_services)


# Экземпляр менеджера сервисов
service_manager = ServicesManager()
service_manager.load_scheduler_tasks()