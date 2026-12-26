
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

    # Убираем лишние пробелы
    text = re.sub(r"\s+", " ", text)

    # Ищем строки вида:
    # 1 27/12 20:00 HOME - AWAY ?
    # 3 14' Fulham 1 - 0 Brighton X
    # 2 הסתיים HOME 1 - 2 AWAY 1

    marker = re.compile(
        r"(?<!\d)(1[0-6]|[1-9])\s+"
        r"("
        r"\d{1,2}/\d{1,2}\s+\d{1,2}:\d{2}"
        r"|\d{1,2}'"
        r"|הסתיים"
        r")\s+"
    )

    found = list(marker.finditer(text))

    matches_by_number = {}

    for index, item in enumerate(found):

        number = int(item.group(1))

        start = item.end()

        end = (
            found[index + 1].start()
            if index + 1 < len(found)
            else len(text)
        )

        segment = text[start:end].strip()

        # Удаляем обозначение исхода в конце
        segment = re.sub(
            r"\s+[1X2?]\s*$",
            "",
            segment
        )

        # Ищем разделитель между командами
        parts = re.split(
            r"\s+-\s+",
            segment,
            maxsplit=1
        )

        if len(parts) != 2:
            continue

        home = parts[0].strip()
        away = parts[1].strip()

        # Убираем счёт из начала или конца названий
        home = re.sub(
            r"\s+\d+\s*$",
            "",
            home
        )

        away = re.sub(
            r"\s+\d+\s*$",
            "",
            away
        )

        if not home or not away:
            continue

        matches_by_number[number] = {
            "number": number,
            "date": item.group(2),
            "home": home,
            "away": away
        }

    matches = [
        matches_by_number[i]
        for i in range(1, 17)
        if i in matches_by_number
    ]

    missing = [
        i for i in range(1, 17)
        if i not in matches_by_number
    ]

    if len(matches) != 16:
        raise ValueError(
            f"Найдено {len(matches)} из 16. "
            f"Отсутствуют: {missing}"
        )

    return {
        "round": round_number,
        "matches": matches,
        "count": 16,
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

