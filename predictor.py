import math


def poisson_probability(goals, expected_goals):
    return (
        math.exp(-expected_goals)
        * expected_goals ** goals
        / math.factorial(goals)
    )


def predict_match(home_xg, away_xg):

    if home_xg <= 0 or away_xg <= 0:
        raise ValueError("xG должен быть больше нуля")

    home_win = 0.0
    draw = 0.0
    away_win = 0.0

    for h in range(11):
        for a in range(11):

            probability = (
                poisson_probability(h, home_xg)
                * poisson_probability(a, away_xg)
            )

            if h > a:
                home_win += probability

            elif h == a:
                draw += probability

            else:
                away_win += probability

    total = home_win + draw + away_win

    return {
        "1": round(home_win / total * 100, 2),
        "X": round(draw / total * 100, 2),
        "2": round(away_win / total * 100, 2)
    }
