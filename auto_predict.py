import difflib
import re
import unicodedata
import time

import requests

API_URL = "https://api.football-data.org/v4"
API_REQUEST_INTERVAL = 6.2
_last_api_request = 0.0


def _api_get(url, headers, params):
    global _last_api_request
    elapsed = time.monotonic() - _last_api_request
    if _last_api_request and elapsed < API_REQUEST_INTERVAL:
        time.sleep(API_REQUEST_INTERVAL - elapsed)
    response = requests.get(
        url, headers=headers, params=params, timeout=25
    )
    _last_api_request = time.monotonic()
    return response


def _normalize(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9א-ת]+", " ", value).strip()


_HEBREW = {
    "א": "", "ב": "b", "ג": "g", "ד": "d", "ה": "h",
    "ו": "v", "ז": "z", "ח": "ch", "ט": "t", "י": "y",
    "כ": "k", "ך": "k", "ל": "l", "מ": "m", "ם": "m",
    "נ": "n", "ן": "n", "ס": "s", "ע": "", "פ": "p",
    "ף": "p", "צ": "ts", "ץ": "ts", "ק": "k", "ר": "r",
    "ש": "sh", "ת": "t",
}


def _latinize_hebrew(value):
    return "".join(_HEBREW.get(ch, ch) for ch in _normalize(value))


def _consonants(value):
    value = _normalize(value)
    value = re.sub(r"[aeiou]", "", value)
    return re.sub(r"[^a-z0-9א-ת]", "", value)


def _team_names(team):
    return [
        team.get("name", ""),
        team.get("shortName", ""),
        team.get("tla", ""),
    ]


def fetch_team_catalog(api_key):
    """Fetch the teams visible to the current football-data.org API key."""
    if not api_key:
        raise ValueError("FOOTBALL_API_KEY отсутствует в Streamlit Secrets.")

    headers = {"X-Auth-Token": api_key}
    teams_by_id = {}
    offset = 0
    page_size = 500

    while offset < 2000:
        _response = _api_get(
            f"{API_URL}/teams",
            headers=headers,
            params={"limit": page_size, "offset": offset},
        )
        response = _response
        if response.status_code == 401:
            raise ValueError("Football-data.org отклонил API-ключ (401).")
        if response.status_code == 403:
            raise ValueError(
                "Тариф API не разрешает получать полный каталог команд (403)."
            )
        if response.status_code == 429:
            raise ValueError(
                "Достигнут лимит запросов Football-data.org (429). "
                "Подождите и повторите анализ позже."
            )
        response.raise_for_status()
        payload = response.json()
        page = payload.get("teams", [])
        for team in page:
            if team.get("id") is not None:
                teams_by_id[int(team["id"])] = team

        count = payload.get("count")
        offset += len(page)
        if not page or len(page) < page_size:
            break
        if count is not None and offset >= int(count):
            break

    if not teams_by_id:
        raise ValueError(
            "API не вернул каталог команд. Возможно, доступ ограничен тарифом."
        )
    return list(teams_by_id.values())


def resolve_team(team_name, catalog):
    """Conservative fuzzy matching; rejects weak or ambiguous matches."""
    query = _normalize(team_name)
    if not query:
        raise ValueError("В купоне обнаружено пустое название команды.")

    query_forms = {
        query,
        _normalize(_latinize_hebrew(team_name)),
        _consonants(query),
        _consonants(_latinize_hebrew(team_name)),
    }
    query_forms = {item for item in query_forms if item}

    ranked = []
    for team in catalog:
        candidate_forms = set()
        for name in _team_names(team):
            if name:
                candidate_forms.add(_normalize(name))
                candidate_forms.add(_consonants(name))
        candidate_forms = {item for item in candidate_forms if item}

        score = 0.0
        for left in query_forms:
            for right in candidate_forms:
                score = max(
                    score,
                    difflib.SequenceMatcher(None, left, right).ratio(),
                )
                if left == right:
                    score = 1.0
        ranked.append((score, team))

    ranked.sort(key=lambda item: item[0], reverse=True)
    best_score, best_team = ranked[0]
    second_score = ranked[1][0] if len(ranked) > 1 else 0.0

    if best_score < 0.72 or (best_score - second_score) < 0.06:
        suggestions = [
            f'{item.get("name", "неизвестно")} ({score:.2f})'
            for score, item in ranked[:3]
        ]
        raise ValueError(
            f'Не удалось надёжно сопоставить команду «{team_name}». '
            f'Ближайшие варианты: {", ".join(suggestions)}. '
            "Прогноз для этого матча пропущен."
        )

    return best_team


def fetch_team_form(team_id, api_key, venue):
    """Get the team's latest completed matches at HOME or AWAY venue."""
    if venue not in ("HOME", "AWAY"):
        raise ValueError("Некорректный тип площадки.")

    response = _api_get(
        f"{API_URL}/teams/{int(team_id)}/matches",
        headers={"X-Auth-Token": api_key},
        params={
            "status": "FINISHED",
            "venue": venue,
            "limit": 20,
        },
    )
    if response.status_code == 401:
        raise ValueError("Football-data.org отклонил API-ключ (401).")
    if response.status_code == 403:
        raise ValueError(
            "Тариф API не разрешает статистику этой команды/лиги (403)."
        )
    if response.status_code == 429:
        raise ValueError(
            "Достигнут лимит запросов API (429). Часть анализа остановлена; "
            "повторите позже."
        )
    response.raise_for_status()

    matches = response.json().get("matches", [])
    matches.sort(
        key=lambda match: match.get("utcDate", ""),
        reverse=True,
    )

    scored, conceded, recent = [], [], []
    team_id = int(team_id)

    for match in matches:
        home_id = (match.get("homeTeam") or {}).get("id")
        away_id = (match.get("awayTeam") or {}).get("id")
        score = (match.get("score") or {}).get("fullTime") or {}
        home_goals, away_goals = score.get("home"), score.get("away")

        if home_goals is None or away_goals is None:
            continue

        if venue == "HOME" and home_id == team_id:
            scored.append(home_goals)
            conceded.append(away_goals)
        elif venue == "AWAY" and away_id == team_id:
            scored.append(away_goals)
            conceded.append(home_goals)
        else:
            continue

        recent.append({
            "date": match.get("utcDate"),
            "home": (match.get("homeTeam") or {}).get("name", ""),
            "away": (match.get("awayTeam") or {}).get("name", ""),
            "score": f"{home_goals}:{away_goals}",
        })
        if len(scored) >= 5:
            break

    if len(scored) < 3:
        raise ValueError(
            f"Недостаточно завершённых матчей на площадке {venue}: "
            f"найдено {len(scored)}, требуется минимум 3."
        )

    return {
        "played": len(scored),
        "scored": round(sum(scored) / len(scored), 2),
        "conceded": round(sum(conceded) / len(conceded), 2),
        "matches": recent,
    }
