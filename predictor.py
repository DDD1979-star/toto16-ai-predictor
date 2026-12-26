

import math


def poisson_probability(goals, expected_goals):
    return (
        math.exp(-expected_goals)
        * expected_goals ** goals
        / math.factorial(goals)
    )


def predict_match(home_xg, away_xg):
    home_win = 0
    draw = 0
    away_win = 0

    for home_goals in range(11):
        for away_goals in range(11):

            probability = (
                poisson_probability(
                    home_goals, home_xg
                )
                * poisson_probability(
                    away_goals, away_xg
                )
            )

            if home_goals > away_goals:
                home_win += probability
            elif home_goals == away_goals:
                draw += probability
            else:
                away_win += probability

    total = home_win + draw + away_win

    return {
        "1": round(home_win / total * 100, 2),
        "X": round(draw / total * 100, 2),
        "2": round(away_win / total * 100, 2)
    }

