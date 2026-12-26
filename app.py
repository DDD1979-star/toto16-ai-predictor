
import streamlit as st
import math
import sqlite3
import json
from datetime import datetime

st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)

DB_NAME = "toto16_history.db"


def poisson(k, xg):
    return math.exp(-xg) * xg**k / math.factorial(k)


def predict_match(home_xg, away_xg):
    home = 0.0
    draw = 0.0
    away = 0.0

def estimate_xg(
    goals_scored,
    goals_conceded,
    opponent_conceded,
    home_advantage=1.10
):
    attack = max(goals_scored, 0.1)
    defense = max(opponent_conceded, 0.1)

    xg = (attack + defense) / 2

    return round(
        min(max(xg * home_advantage, 0.2), 4.0),
        2
    )
    
    for h in range(11):
        for a in range(11):
            p = poisson(h, home_xg) * poisson(a, away_xg)

            if h > a:
                home += p
            elif h == a:
                draw += p
            else:
                away += p

    total = home + draw + away

    return {
        "1": round(home / total * 100, 1),
        "X": round(draw / total * 100, 1),
        "2": round(away / total * 100, 1)
    }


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
        str(row["Прогноз"]) for row in results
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

st.title("⚽ TOTO 16 AI PREDICTOR")
st.caption("Версия 2.5 — математический анализ и история прогнозов")

st.info(
    "Введите ожидаемые голы xG для каждой команды. "
    "Результаты являются вероятностными оценками."
)

with st.form("toto16_form"):

    st.subheader("16 футбольных матчей")

    matches = []

    for i in range(1, 17):

        st.markdown(f"### Матч {i}")

        c1, c2 = st.columns(2)

        with c1:
            home = st.text_input(
                "Хозяева",
                key=f"home_{i}"
            )

            home_xg = st.number_input(
                "xG хозяев",
                min_value=0.1,
                max_value=5.0,
                value=1.3,
                step=0.1,
                key=f"hxg_{i}"
            )

        with c2:
            away = st.text_input(
                "Гости",
                key=f"away_{i}"
            )

            away_xg = st.number_input(
                "xG гостей",
                min_value=0.1,
                max_value=5.0,
                value=1.1,
                step=0.1,
                key=f"axg_{i}"
            )

        matches.append({
            "number": i,
            "home": home,
            "away": away,
            "home_xg": home_xg,
            "away_xg": away_xg
        })

        st.divider()

    submitted = st.form_submit_button(
        "РАССЧИТАТЬ 16 МАТЧЕЙ",
        width="stretch"
    )


if submitted:

    if any(
        not m["home"].strip() or not m["away"].strip()
        for m in matches
    ):
        st.error("Заполните названия всех команд.")

    else:
        results = []

        for m in matches:

            prediction = predict_match(
                m["home_xg"],
                m["away_xg"]
            )

            best = max(
                prediction,
                key=prediction.get
            )

            results.append({
                "№": m["number"],
                "Матч": m["home"] + " — " + m["away"],
                "1 %": prediction["1"],
                "X %": prediction["X"],
                "2 %": prediction["2"],
                "Прогноз": best
            })

        st.success("Расчёт завершён!")

        save_prediction(results)

        st.success("Прогноз сохранён в истории.")

        st.subheader("Результаты анализа")

        st.dataframe(
            results,
            width="stretch",
            hide_index=True
        )

        st.subheader("Итоговый бланк")

        st.code(
            " | ".join(r["Прогноз"] for r in results)
        )


st.divider()

st.header("📚 История прогнозов")

history = load_history()

if history:

    for created_at, coupon, saved_results in history:

        with st.expander("Прогноз от " + created_at):

            st.code(coupon)

            st.dataframe(
                json.loads(saved_results),
                width="stretch",
                hide_index=True
            )

else:
    st.info("История прогнозов пока пуста.")

st.caption(
    "Модель Пуассона не гарантирует исход матчей. "
    "Качество прогноза зависит от точности входных данных."
)
st.divider()

st.header("📊 Анализ формы команд")

st.write(
    "Введите среднее количество забитых и пропущенных "
    "голов за последние 5 матчей."
)

with st.form("team_statistics"):

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Хозяева")

        home_scored = st.number_input(
            "Забито за матч",
            0.0, 10.0, 1.5,
            key="stats_home_scored"
        )

        home_conceded = st.number_input(
            "Пропущено за матч",
            0.0, 10.0, 1.0,
            key="stats_home_conceded"
        )

    with col2:
        st.subheader("Гости")

        away_scored = st.number_input(
            "Забито за матч",
            0.0, 10.0, 1.2,
            key="stats_away_scored"
        )

        away_conceded = st.number_input(
            "Пропущено за матч",
            0.0, 10.0, 1.4,
            key="stats_away_conceded"
        )

    analyze = st.form_submit_button(
        "РАССЧИТАТЬ ФОРМУ",
        width="stretch"
    )

if analyze:

    home_xg = estimate_xg(
        home_scored,
        home_conceded,
        away_conceded,
        1.10
    )

    away_xg = estimate_xg(
        away_scored,
        away_conceded,
        home_conceded,
        1.00
    )

    st.success("Анализ завершён")

    c1, c2 = st.columns(2)

    c1.metric("xG хозяев", home_xg)
    c2.metric("xG гостей", away_xg)

    prediction = predict_match(home_xg, away_xg)

    st.subheader("Вероятности исходов")

    st.dataframe(
        [
            {"Исход": "Победа хозяев", "Вероятность": prediction["1"]},
            {"Исход": "Ничья", "Вероятность": prediction["X"]},
            {"Исход": "Победа гостей", "Вероятность": prediction["2"]}
        ],
        width="stretch",
        hide_index=True
    )
# ==================================
# TOTO 16 — FOOTBALL API TEST
# ==================================

import requests

st.divider()
st.header("🌍 Подключение футбольной статистики")

team_id = st.number_input(
    "ID команды",
    min_value=1,
    value=57,
    step=1,
    key="api_team_id"
)

if st.button("ПРОВЕРИТЬ API"):

    api_key = st.secrets.get(
        "FOOTBALL_API_KEY",
        ""
    )

    if not api_key:
        st.error("API-ключ не найден в Secrets.")

    else:
        try:
            url = (
                "https://api.football-data.org/v4/"
                f"teams/{int(team_id)}/matches"
            )

            response = requests.get(
                url,
                headers={
                    "X-Auth-Token": api_key
                },
                params={
                    "status": "FINISHED",
                    "limit": 5
                },
                timeout=20
            )

            if response.status_code == 200:
                data = response.json()
                matches = data.get("matches", [])

                st.success(
                    f"API работает. Получено матчей: {len(matches)}"
                )

                for match in matches:
                    st.write(
                        match["homeTeam"]["name"],
                        " — ",
                        match["awayTeam"]["name"]
                    )

            elif response.status_code == 401:
                st.error("API-ключ неверный или не принят.")

            elif response.status_code == 403:
                st.error("Доступ запрещён тарифом API.")

            else:
                st.error(
                    f"Ошибка сервера: {response.status_code}"
                )

        except requests.RequestException as error:
            st.error(f"Ошибка соединения: {error}")
