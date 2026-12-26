
import math


def poisson_probability(goals, xg):
    return (
        math.exp(-xg)
        * xg ** goals
        / math.factorial(goals)
    )


def predict_match(home_xg, away_xg):

    home = 0.0
    draw = 0.0
    away = 0.0

    for h in range(11):
        for a in range(11):

            probability = (
                poisson_probability(h, home_xg)
                * poisson_probability(a, away_xg)
            )

            if h > a:
                home += probability
            elif h == a:
                draw += probability
            else:
                away += probability

    total = home + draw + away

    return {
        "1": round(home / total * 100, 2),
        "X": round(draw / total * 100, 2),
        "2": round(away / total * 100, 2)
    }


def build_coupon(fixtures):

    results = []

    for number, match in enumerate(fixtures, 1):

        probabilities = predict_match(
            float(match["home_xg"]),
            float(match["away_xg"])
        )

        best = max(
            probabilities,
            key=probabilities.get
        )

        confidence = probabilities[best]

        if confidence >= 60:
            risk = "Низкая неопределённость"
        elif confidence >= 45:
            risk = "Средняя неопределённость"
        else:
            risk = "Высокая неопределённость"

        results.append({
            "№": number,
            "Матч": (
                match["home"] + " — " + match["away"]
            ),
            "1": probabilities["1"],
            "X": probabilities["X"],
            "2": probabilities["2"],
            "Прогноз": best,
            "Уверенность (%)": confidence,
            "Оценка неопределённости": risk
        })

    return results
