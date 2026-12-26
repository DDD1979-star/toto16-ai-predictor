
# =========================================
# TOTO 16 VERSION 3.5
# AUTOMATIC EXPECTED GOALS MODEL
# =========================================

def estimate_xg(
    home_form,
    away_form,
    league_average=1.35,
    home_advantage=1.08
):
    """
    Estimate expected goals using recent team form.

    Each form must contain:
    scored, conceded, played.
    """

    for name, form in [
        ("home_form", home_form),
        ("away_form", away_form)
    ]:
        for key in ("scored", "conceded", "played"):
            if key not in form:
                raise ValueError(
                    f"{name}: missing {key}"
                )

        if form["played"] <= 0:
            raise ValueError(
                f"{name}: no matches available"
            )

    home_attack = (
        float(home_form["scored"]) / league_average
    )

    away_defence = (
        float(away_form["conceded"]) / league_average
    )

    away_attack = (
        float(away_form["scored"]) / league_average
    )

    home_defence = (
        float(home_form["conceded"]) / league_average
    )

    home_xg = (
        league_average
        * home_attack
        * away_defence
        * home_advantage
    )

    away_xg = (
        league_average
        * away_attack
        * home_defence
    )

    home_xg = max(0.15, min(4.5, home_xg))
    away_xg = max(0.15, min(4.5, away_xg))

    return {
        "home_xg": round(home_xg, 2),
        "away_xg": round(away_xg, 2)
    }
