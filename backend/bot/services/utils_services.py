class UtilsServices:
    def time_until(self, time_left):
            days_left = time_left.days
            hours_left, remainder = divmod(time_left.seconds, 3600)
            minutes_left, _ = divmod(remainder, 60)

            # Окончания для дней
            day_endings = ["день", "дня", "дней"]

                # Окончания для часов
            hour_endings = ["час", "часа", "часов"]

                # Окончания для минут
            minute_endings = ["минута", "минуты", "минут"]

                # Логика вывода оставшегося времени
            if days_left >= 1:
                return (f"{days_left} {self._get_ending(days_left, day_endings)} "
                            f"и {hours_left} {self._get_ending(hours_left, hour_endings)}.")
            elif hours_left >= 1:
                return (f"{hours_left} {self._get_ending(hours_left, hour_endings)} "
                            f"и {minutes_left} {self._get_ending(minutes_left, minute_endings)}.")
            else:
                return f"{minutes_left} {self._get_ending(minutes_left, minute_endings)}."

    @staticmethod
    def _get_ending(number, endings):
        if 11 <= number % 100 <= 14:
            return endings[2]
        else:
            i = number % 10
            if i == 1:
                return endings[0]
            elif 2 <= i <= 4:
                return endings[1]
            else:
                return endings[2]