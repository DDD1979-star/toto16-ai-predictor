
# TOTO 16 VERSION 3.9
# AUTOMATIC TEAM FORM LOADER

import requests
import streamlit as st


API_URL = "https://v3.football.api-sports.io"


def load_team_form(team_id):
    import streamlit as st

    api_key = st.secrets.get("API_FOOTBALL_KEY")

    if not api_key:
        raise ValueError("API_FOOTBALL_KEY is missing")

    api_key = st.secrets.get("API_FOOTBALL_KEY")

    if not api_key:
        raise ValueError("API_FOOTBALL_KEY is missing")

    if not str(team_id).isdigit():
        raise ValueError("Invalid team ID")

    response = requests.get(
        f"{API_URL}/fixtures",
        params={
            "team": int(team_id),
            "last": 5,
            "status": "FT-AET-PEN"
        },
        headers={
            "x-apisports-key": api_key
        },
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    if data.get("errors"):
        raise ValueError(str(data["errors"]))

    fixtures = data.get("response", [])

    if not fixtures:
        raise ValueError("No completed matches found")

    scored = 0
    conceded = 0
    count = 0

    for fixture in fixtures:

        goals = fixture.get("goals", {})
        teams = fixture.get("teams", {})

        home_id = teams.get("home", {}).get("id")
        away_id = teams.get("away", {}).get("id")

        home_goals = goals.get("home")
        away_goals = goals.get("away")

        if home_goals is None or away_goals is None:
            continue

        if int(team_id) == home_id:
            scored += home_goals
            conceded += away_goals

        elif int(team_id) == away_id:
            scored += away_goals
            conceded += home_goals

        else:
            continue

        count += 1

    if count == 0:
        raise ValueError("No valid match results")

    return {
        "played": count,
        "scored": round(scored / count, 2),
        "conceded": round(conceded / count, 2)
    }
