from bot.services.rating_services import RatingService

rating_service = RatingService()

rating_weekly_update = {
    "func": rating_service.rating_weekly_update,
    "trigger": "cron",
    "day_of_week": "wed",
    "hour": "21",
    "minute": "10",
    "timezone": "Europe/Moscow",
}
