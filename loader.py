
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

    # Telesport uses different text layouts for upcoming and
    # completed fixtures. Upcoming games end with "?", while
    # completed games include the score and a 1/X/2 result marker.
    upcoming_pattern = re.compile(
        r"(?<!\d)(1[0-6]|[1-9])\s+"
        r"(\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2})\s*"
        r"(.+?)-(.+?)\?"
    )
    completed_pattern = re.compile(
        r"(?<!\d)(1[0-6]|[1-9])\s*הסתיים\s*"
        r"(.+?)\s+\d+\s*-\s*\d+\s*(.+?)\s*[1-2X]"
    )

    found = {}

    for item in upcoming_pattern.finditer(text):
        number = int(item.group(1))
        date_time = item.group(2)
        home = item.group(3).strip()
        away = item.group(4).strip()
        found.setdefault(number, {
            "number": number,
            "date": date_time,
            "home": re.sub(r"\s+", " ", home),
            "away": re.sub(r"\s+", " ", away)
        })

    for item in completed_pattern.finditer(text):
        number = int(item.group(1))
        home = item.group(2).strip()
        away = item.group(3).strip()
        found.setdefault(number, {
            "number": number,
            "date": "הסתיים",
            "home": re.sub(r"\s+", " ", home),
            "away": re.sub(r"\s+", " ", away)
        })

    matches = [
        found[number]
        for number in sorted(found)
    ]

    missing = [
        number
        for number in range(1, 17)
        if number not in found
    ]

    if missing:
        raise ValueError(
            f"Найдено матчей: {len(matches)} из 16. "
            f"Отсутствуют номера: {missing}"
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
    
def diagnose_winner16():

    response = requests.get(
        SOURCE_URL,
        timeout=25,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    return {
        "status": response.status_code,
        "url": response.url,
        "html_length": len(response.text),
        "title": (
            soup.title.get_text(strip=True)
            if soup.title else "Нет заголовка"
        ),
        "tables": len(soup.find_all("table")),
        "rows": len(soup.find_all("tr")),
        "scripts": len(soup.find_all("script")),
        "text_preview": soup.get_text(
            " ",
            strip=True
        )[:5000]
    }

