rating_weekly_update = {
    "func": "rating_weekly_update",
    "trigger": "cron",
    "day_of_week": "mon",
    "hour": "01",
    "minute": "00",
    "timezone": "Europe/Moscow",
}

monthly_rating_bonus = {
    "func": "monthly_rating_bonus",
    "trigger": "cron",
    "day": "1",
    "hour": "01",
    "minute": "10",
    "timezone": "Europe/Moscow",
}

segment_update = {
    "func": "parse_segments",
    "trigger": "interval",
    "minutes": 120,
    "timezone": "Europe/Moscow",
}

hourly_not_registered_users = {
    'func': "hourly_not_registered_users",
    'trigger': 'interval',
    'minutes': 1,
}