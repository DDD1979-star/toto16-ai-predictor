
# =========================================
# TOTO 16 VERSION 3.8
# TEAM STATISTICS VALIDATION
# =========================================

from xg_model import estimate_xg


def validate_team_form(form):

    required = ["played", "scored", "conceded"]

    for key in required:
        if key not in form:
            raise ValueError(
                f"Missing statistic: {key}"
            )

    played = int(form["played"])
    scored = float(form["scored"])
    conceded = float(form["conceded"])

    if played <= 0:
        raise ValueError("Played must be positive")

    if scored < 0 or conceded < 0:
        raise ValueError(
            "Goals cannot be negative"
        )

    if scored > 10 or conceded > 10:
        raise ValueError(
            "Statistic is outside expected limits"
        )

    return {
        "played": played,
        "scored": scored,
        "conceded": conceded
    }


def calculate_fixture_xg(
    home_form,
    away_form,
    league_average=1.35
):

    home = validate_team_form(home_form)
    away = validate_team_form(away_form)

    result = estimate_xg(
        home,
        away,
        league_average=league_average
    )

    return {
        "home_xg": result["home_xg"],
        "away_xg": result["away_xg"],
        "status": "success"
    }


def calculate_coupon_xg(fixtures):

    results = []

    for number, fixture in enumerate(
        fixtures, start=1
    ):

        result = calculate_fixture_xg(
            fixture["home_form"],
            fixture["away_form"]
        )

        results.append({
            "match": number,
            "home": fixture.get(
                "home", "Home"
            ),
            "away": fixture.get(
                "away", "Away"
            ),
            "home_xg": result["home_xg"],
            "away_xg": result["away_xg"],
            "status": result["status"]
        })

    return results
