
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

SOURCE_URL = "https://www.telesport.co.il/winner-16"


def load_winner16():
    response = requests.get(
        SOURCE_URL,
        timeout=25,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    text = soup.get_text(" ", strip=True)

    round_match = re.search(
        r"מחזור\s*:\s*(\d+)",
        text
    )

    round_number = (
        round_match.group(1)
        if round_match else None
    )

    pattern = re.compile(
        r"(?<!\d)(\d{1,2})\s+"
        r"(\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2})\s+"
        r"(.+?)\s+\?"
    )

    matches = []

    for item in pattern.finditer(text):
        number = int(item.group(1))
        date_time = item.group(2)
        teams = item.group(3).strip()

        if not 1 <= number <= 16:
            continue

        teams = re.sub(r"\s+", " ", teams)

        if "-" not in teams:
            continue

        parts = re.split(r"\s*-\s*", teams, maxsplit=1)

        if len(parts) != 2:
            continue

        home, away = parts

        matches.append({
            "number": number,
            "date": date_time,
            "home": home.strip(),
            "away": away.strip()
        })

    matches.sort(key=lambda x: x["number"])

    numbers = [m["number"] for m in matches]

    if len(matches) != 16 or numbers != list(range(1, 17)):
        raise ValueError(
            
            f"Ожидалось 16 матчей, найдено {len(matches)}. "
            "Данные не прошли проверку."
        )

    return {
        "round": round_number,
        "matches": matches,
        "count": len(matches),
        "source": SOURCE_URL,
        "loaded_at": datetime.now(
            timezone.utc
        ).isoformat()
    }
def check_all_sources():
    results = []

    for name, url in SOURCES.items():
        results.append(check_source(name, url))

    return results
    
