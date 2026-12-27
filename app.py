import streamlit as st
import math
import sqlite3
import json
import time
import requests
import pandas as pd

from datetime import datetime

from coupon import build_coupon
from xg_model import estimate_xg
from loader import load_winner16
from fixtures import parse_fixtures
from history import save_round, get_history


# =====================================
# TOTO 16 VERSION 4.0
# CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)

DB_NAME = "toto16_history.db"

API_URL = "https://api.football-data.org/v4"


# =====================================
# DATABASE
# =====================================

def init_database():

    with sqlite3.connect(DB_NAME) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                coupon TEXT,
                results TEXT
            )
        """)


def save_prediction(results):

    coupon = " | ".join(
        str(row["Прогноз"])
        for row in results
    )

    with sqlite3.connect(DB_NAME) as conn:

        conn.execute(
            """
            INSERT INTO predictions
            (created_at, coupon, results)
            VALUES (?, ?, ?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                coupon,
                json.dumps(results, ensure_ascii=False)
            )
        )


def load_history():

    with sqlite3.connect(DB_NAME) as conn:

        return conn.execute(
            """
            SELECT created_at, coupon, results
            FROM predictions
            ORDER BY id DESC
            LIMIT 30
            """
        ).fetchall()


init_database()


# =====================================
# POISSON MODEL
# =====================================

def poisson(k, xg):

    return (
        math.exp(-xg)
        * xg ** k
        / math.factorial(k)
    )


def predict_match(home_xg, away_xg):

    home = 0.0
    draw = 0.0
    away = 0.0

    for h in range(16):

        for a in range(16):

            probability = (
                poisson(h, home_xg)
                * poisson(a, away_xg)
            )

            if h > a:
                home += probability

            elif h == a:
                draw += probability

            else:
                away += probability

    total = home + draw + away

    if total <= 0:
        raise ValueError("Invalid probability calculation")

    return {
        "1": round(home / total * 100, 2),
        "X": round(draw / total * 100, 2),
        "2": round(away / total * 100, 2)
    }
# =====================================
# FOOTBALL DATA API
# =====================================

@st.cache_data(ttl=21600)
def load_team_form_v2(team_id, api_key):

    if not api_key:
        raise ValueError("API key is missing")

    team_id = int(team_id)

    if team_id <= 0:
        raise ValueError("Invalid team ID")

    response = requests.get(
        f"{API_URL}/teams/{team_id}/matches",
        headers={
            "X-Auth-Token": api_key
        },
        params={
            "status": "FINISHED",
            "limit": 20
        },
        timeout=20
    )

    if response.status_code == 401:
        raise ValueError("Неверный API-ключ")

    if response.status_code == 403:
        raise ValueError("Доступ запрещён тарифом API")

    response.raise_for_status()

    matches = response.json().get("matches", [])

    matches.sort(
        key=lambda match: match.get("utcDate", ""),
        reverse=True
    )

    scored = []
    conceded = []
    recent = []

    for match in matches:

        home_id = match["homeTeam"]["id"]
        away_id = match["awayTeam"]["id"]

        score = match.get("score", {}).get("fullTime", {})

        home_goals = score.get("home")
        away_goals = score.get("away")

        if home_goals is None or away_goals is None:
            continue

        if home_id == team_id:

            scored.append(home_goals)
            conceded.append(away_goals)

        elif away_id == team_id:

            scored.append(away_goals)
            conceded.append(home_goals)

        else:
            continue

        recent.append({
            "date": match.get("utcDate"),
            "home": match["homeTeam"]["name"],
            "away": match["awayTeam"]["name"],
            "score": f"{home_goals}:{away_goals}"
        })

        if len(scored) >= 5:
            break

    if not scored:
        raise ValueError(
            "Нет завершённых матчей этой команды"
        )

    return {
        "played": len(scored),
        "scored": round(sum(scored) / len(scored), 2),
        "conceded": round(sum(conceded) / len(conceded), 2),
        "matches": recent
    }


# =====================================
# APPLICATION HEADER
# =====================================

st.title("⚽ TOTO 16 AI PREDICTOR")

st.caption(
    "VERSION 4.0 | FOOTBALL STATISTICS | AI PREDICTIONS"
)

st.info(
    "Математическая модель футбольных прогнозов. "
    "Все результаты являются вероятностными оценками."
)

# Check Telesport automatically on first page load and every 10 minutes.
# Only replace the form values when a different round is detected, so routine
# refreshes do not overwrite manual edits during the same round.
now_ts = time.time()
last_check = st.session_state.get("winner16_last_check", 0)
if now_ts - last_check >= 600:
    st.session_state["winner16_last_check"] = now_ts
    try:
        latest_coupon = load_winner16()
        st.session_state.pop("winner16_auto_error", None)
        previous_coupon = st.session_state.get("winner16_data", {})
        previous_round = previous_coupon.get("round")
        latest_round = latest_coupon.get("round")

        if not previous_coupon or (
            latest_round and latest_round != previous_round
        ):
            st.session_state["winner16_data"] = latest_coupon
            st.session_state["winner16_fill_pending"] = True
            if previous_round and latest_round != previous_round:
                st.session_state["winner16_round_updated"] = True
    except Exception as auto_error:
        # Keep the last successfully loaded coupon if Telesport is temporarily unavailable.
        st.session_state["winner16_auto_error"] = str(auto_error)

# Apply an imported Winner 16 coupon before the text-input widgets are created.
# Streamlit requires widget state to be set before those widgets are instantiated.
if st.session_state.pop("winner16_fill_pending", False):
    imported_matches = st.session_state.get("winner16_data", {}).get("matches", [])
    for match in imported_matches:
        number = match.get("number")
        if isinstance(number, int) and 1 <= number <= 16:
            st.session_state[f"manual_home_{number}"] = match.get("home", "")
            st.session_state[f"manual_away_{number}"] = match.get("away", "")

# =====================================
# SECTION 1 — MANUAL PREDICTIONS
# =====================================

st.divider()

st.header("1. 🎯 Прогнозирование 16 матчей")

with st.form("manual_predictions"):

    fixtures = []

    for i in range(1, 17):

        st.subheader(f"Матч {i}")

        col1, col2 = st.columns(2)

        with col1:

            home = st.text_input(
                "Хозяева",
                key=f"manual_home_{i}"
            )

            home_xg = st.number_input(
                "xG хозяев",
                0.1, 5.0, 1.3,
                key=f"manual_hxg_{i}"
            )

        with col2:

            away = st.text_input(
                "Гости",
                key=f"manual_away_{i}"
            )

            away_xg = st.number_input(
                "xG гостей",
                0.1, 5.0, 1.1,
                key=f"manual_axg_{i}"
            )

        fixtures.append({
            "home": home,
            "away": away,
            "home_xg": home_xg,
            "away_xg": away_xg
        })

    calculate_manual = st.form_submit_button(
        "РАССЧИТАТЬ 16 МАТЧЕЙ",
        width="stretch"
    )


if calculate_manual:

    if any(
        not match["home"].strip()
        or not match["away"].strip()
        for match in fixtures
    ):

        st.error("Заполните все команды.")

    else:

        try:

            results = build_coupon(fixtures)

            st.success("Прогноз рассчитан!")

            st.dataframe(
                results,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Итоговая комбинация")

            st.code(
                " | ".join(
                    row["Прогноз"]
                    for row in results
                )
            )

            save_prediction(results)

            st.success("Прогноз сохранён.")

        except Exception as error:

            st.error(f"Ошибка расчёта: {error}")


# =====================================
# SECTION 2 — AUTOMATIC TEAM FORM
# =====================================

st.divider()

st.header("2. 🤖 Автоматическая форма команд")

api_key = st.secrets.get(
    "FOOTBALL_API_KEY",
    ""
)

with st.form("automatic_team_analysis"):

    col1, col2 = st.columns(2)

    with col1:

        home_id = st.number_input(
            "ID команды хозяев",
            min_value=1,
            value=57,
            step=1
        )

    with col2:

        away_id = st.number_input(
            "ID команды гостей",
            min_value=1,
            value=61,
            step=1
        )

    run_analysis = st.form_submit_button(
        "ЗАГРУЗИТЬ СТАТИСТИКУ",
        width="stretch"
    )


if run_analysis:

    if not api_key:

        st.error(
            "FOOTBALL_API_KEY отсутствует в Streamlit Secrets."
        )

    elif home_id == away_id:

        st.error("Выберите две разные команды.")

    else:

        try:

            with st.spinner("Загружаем статистику..."):

                home_form = load_team_form_v2(
                    int(home_id),
                    api_key
                )

                away_form = load_team_form_v2(
                    int(away_id),
                    api_key
                )

            st.success("Статистика загружена!")

            col1, col2 = st.columns(2)

            with col1:

                st.subheader("Хозяева")

                st.metric(
                    "Матчей",
                    home_form["played"]
                )

                st.metric(
                    "Забито",
                    home_form["scored"]
                )

                st.metric(
                    "Пропущено",
                    home_form["conceded"]
                )

            with col2:

                st.subheader("Гости")

                st.metric(
                    "Матчей",
                    away_form["played"]
                )

                st.metric(
                    "Забито",
                    away_form["scored"]
                )

                st.metric(
                    "Пропущено",
                    away_form["conceded"]
                )

            xg_result = estimate_xg(
                home_form,
                away_form
            )
            home_xg = xg_result["home_xg"]
            away_xg = xg_result["away_xg"]

            prediction = predict_match(
                home_xg,
                away_xg
            )

            st.subheader("Прогноз матча")

            col1, col2 = st.columns(2)

            col1.metric("xG хозяев", home_xg)
            col2.metric("xG гостей", away_xg)

            st.dataframe(
                [
                    {
                        "Исход": "1",
                        "Вероятность": prediction["1"]
                    },
                    {
                        "Исход": "X",
                        "Вероятность": prediction["X"]
                    },
                    {
                        "Исход": "2",
                        "Вероятность": prediction["2"]
                    }
                ],
                use_container_width=True,
                hide_index=True
            )

            with st.expander("Последние матчи хозяев"):

                st.dataframe(home_form["matches"])

            with st.expander("Последние матчи гостей"):

                st.dataframe(away_form["matches"])

        except requests.RequestException as error:

            st.error(f"Ошибка соединения API: {error}")

        except Exception as error:

            st.error(f"Ошибка анализа: {error}")
# =========================================
# TOTO 16 VERSION 4.1
# WINNER 16 LOADER
# =========================================

st.divider()
st.header("🇮🇱 Автоматическая загрузка Winner 16")

st.caption("Автоматическая проверка нового тура при открытии приложения и затем каждые 10 минут.")
if st.session_state.pop("winner16_round_updated", False):
    st.success("Обнаружен новый тур! Матчи формы автоматически обновлены.")
if st.session_state.get("winner16_auto_error"):
    st.warning("Не удалось автоматически проверить Telesport. Сохраняем последний успешно загруженный купон.")

if st.button(
    "ЗАГРУЗИТЬ ПОСЛЕДНИЙ КУПОН WINNER 16",
    key="load_winner16_v41",
    use_container_width=True
):
    try:
        with st.spinner("Загружаем последний купон..."):

            data = load_winner16()

        matches = data.get("matches", [])

        if len(matches) != 16:
            st.warning(
                f"Найдено матчей: {len(matches)}. "
                "Ожидалось 16."
            )
        else:
            st.success("Все 16 матчей загружены!")

        st.session_state["winner16_data"] = data
        st.session_state["winner16_fill_pending"] = True
        st.rerun()

    except Exception as error:
        st.error(f"Ошибка загрузки Winner 16: {error}")

# Keep the imported coupon visible after st.rerun().
loaded_winner16 = st.session_state.get("winner16_data")
if loaded_winner16:
    st.subheader(
        f"Текущий тур: {loaded_winner16.get('round') or 'номер не определён'}"
    )
    st.caption("Загруженные матчи последнего доступного купона Winner 16")
    loaded_matches = loaded_winner16.get("matches", [])
    if loaded_matches:
        st.dataframe(
            loaded_matches,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.warning("Список матчей пуст.")

st.divider()
st.header("🔧 Диагностика Winner 16")

if st.button("ПРОВЕРИТЬ СТРУКТУРУ САЙТА"):

    try:
        from loader import diagnose_winner16

        with st.spinner("Проверяем источник..."):
            diagnostic = diagnose_winner16()

        st.success("Диагностика завершена")

        st.json({
            "status": diagnostic["status"],
            "url": diagnostic["url"],
            "html_length": diagnostic["html_length"],
            "title": diagnostic["title"],
            "tables": diagnostic["tables"],
            "rows": diagnostic["rows"],
            "scripts": diagnostic["scripts"]
        })

        st.text_area(
            "Текст страницы",
            diagnostic["text_preview"],
            height=300
        )

    except Exception as error:
        st.error(f"Ошибка диагностики: {error}")
