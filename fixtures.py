
def parse_fixtures(text):

    fixtures = []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines:

        parts = line.split(";")

        if len(parts) != 2:
            raise ValueError(
                "Используйте формат: Хозяева;Гости"
            )

        home = parts[0].strip()
        away = parts[1].strip()

        if not home or not away:
            raise ValueError(
                "Название команды отсутствует"
            )

        fixtures.append({
            "home": home,
            "away": away
        })

    if len(fixtures) != 16:
        raise ValueError(
            f"Нужно ровно 16 матчей. Получено: {len(fixtures)}"
        )

    return fixtures
