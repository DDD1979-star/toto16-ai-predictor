
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

SOURCES = {
    "Telesport": "https://www.telesport.co.il/",
    "LiveGames": "https://www.livegames.co.il/"
}


def check_source(name, url):
    try:
        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        title = (
            soup.title.get_text(strip=True)
            if soup.title else "Заголовок отсутствует"
        )

        return {
            "source": name,
            "status": "Доступен",
            "title": title,
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except requests.RequestException as error:
        return {
            "source": name,
            "status": "Ошибка",
            "title": str(error),
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat()
        }


def check_all_sources():
    return [
        check_source(name, url)
        for name, url in SOURCES.items()
    ]

