import streamlit as st
import sqlite3
import json
import time
import requests
import pandas as pd

from datetime import datetime

from coupon import predict_match
from xg_model import estimate_xg
from auto_predict import fetch_team_catalog, resolve_team, fetch_team_form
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


@st.cache_data(ttl=86400, show_spinner=False)
def cached_team_catalog(api_key):
    return fetch_team_catalog(api_key)


@st.cache_data(ttl=21600, show_spinner=False)
def cached_team_form(team_id, api_key, venue):
    return fetch_team_form(team_id, api_key, venue)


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

# ========SECTION 1 — AUTOMATIC FOOTBALL PREDICTIONS
# =====================================

st.divider()
st.header("1. ⚽ Автоматический анализ 16 футбольных матчей")
st.caption(
    "Статистика загружается автоматически. xG и ID команд вручную вводить не нужно."
)

api_key = st.secrets.get("FOOTBALL_API_KEY", "")

if st.button(
    "РАССЧИТАТЬ ПРОГНОЗЫ ДЛЯ 16 МАТЧЕЙ",
    key="automatic_winner16_predictions",
    use_container_width=True
):
    coupon_data = st.session_state.get("winner16_data", {})
    coupon_matches = coupon_data.get("matches", [])

    if not api_key:
        st.error("FOOTBALL_API_KEY отсутствует в Streamlit Secrets.")
    elif len(coupon_matches) != 16:
        st.error(
            "Сначала загрузите полный купон Winner 16: "
            "необходимо ровно 16 матчей."
        )
    else:
        try:
            with st.spinner("Загружаем каталог футбольных команд..."):
                team_catalog = cached_team_catalog(api_key)

            prediction_rows = []
            skipped_rows = []
            completed_rows = []

            progress = st.progress(0)
            status = st.empty()

            for index, match in enumerate(coupon_matches, 1):
                home_name = str(match.get("home", "")).strip()
                away_name = str(match.get("away", "")).strip()
                match_number = match.get("number", index)

                if str(match.get("status", "")).lower() in (
                    "завершён", "завершен", "finished", "completed"
                ):
                    completed_rows.append({
                        "№": match_number,
                        "Матч": f"{home_name} — {away_name}",
                        "Счёт": match.get("score", "—"),
                        "Результат": match.get("result", "—"),
                        "Статус": "Матч завершён — прогноз не рассчитывался"
                    })
                    progress.progress(index / 16)
                    continue

                status.info(f"Анализируем матч {match_number} из 16...")
                try:
                    home_team = resolve_team(home_name, team_catalog)
                    away_team = resolve_team(away_name, team_catalog)

                    if int(home_team["id"]) == int(away_team["id"]):
                        raise ValueError(
                            "Обе команды сопоставились с одной записью API."
                        )

                    home_form = cached_team_form(
                        int(home_team["id"]), api_key, "HOME"
                    )
                    away_form = cached_team_form(
                        int(away_team["id"]), api_key, "AWAY"
                    )

                    xg = estimate_xg(home_form, away_form)
                    probabilities = predict_match(
                        xg["home_xg"], xg["away_xg"]
                    )
                    best = max(probabilities, key=probabilities.get)

                    prediction_rows.append({
                        "№": match_number,
                        "Матч": f"{home_name} — {away_name}",
                        "xG хозяев": xg["home_xg"],
                        "xG гостей": xg["away_xg"],
                        "1 (%)": probabilities["1"],
                        "X (%)": probabilities["X"],
                        "2 (%)": probabilities["2"],
                        "Прогноз": best,
                        "Матчей хозяев дома": home_form["played"],
                        "Матчей гостей в гостях": away_form["played"]
                    })
                except Exception as match_error:
                    skipped_rows.append({
                        "№": match_number,
                        "Матч": f"{home_name} — {away_name}",
                        "Причина": str(match_error)
                    })

                progress.progress(index / 16)

            status.empty()
            progress.empty()

            if prediction_rows:
                st.success(
                    f"Рассчитано прогнозов: {len(prediction_rows)} из 16."
                )
                st.dataframe(
                    prediction_rows,
                    use_container_width=True,
                    hide_index=True
                )
                st.subheader("Итоговая комбинация")
                ordered = sorted(prediction_rows, key=lambda row: int(row["№"]))
                st.code(" | ".join(
                    f'{row["№"]}:{row["Прогноз"]}' for row in ordered
                ))
                save_prediction(prediction_rows)
                st.success("Результаты сохранены в истории.")
            else:
                st.warning(
                    "Не удалось рассчитать ни одного прогноза. "
                    "Проверьте доступность лиг и команд в тарифе API."
                )

            if skipped_rows:
                st.warning(
                    f"Пропущено матчей из-за отсутствия надёжных данных: "
                    f"{len(skipped_rows)}."
                )
                st.dataframe(
                    skipped_rows,
                    use_container_width=True,
                    hide_index=True
                )

            if completed_rows:
                st.info("Уже завершённые матчи купона:")
                st.dataframe(
                    completed_rows,
                    use_container_width=True,
                    hide_index=True
                )

        except Exception as error:
            st.error(f"Не удалось запустить автоматический анализ: {error}")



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
