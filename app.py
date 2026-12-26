from loader_stats import load_team_form_v2


from coupon import build_coupon
from xg_model import estimate_xg
from loader import load_winner16, check_all_sources

import streamlit as st
import math
import sqlite3
import json
import requests
from datetime import datetime
from fixtures import parse_fixtures

st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)
from history import init_history_db, save_round, get_history
DB_NAME = "toto16_history.db"



def poisson(k, xg):
    return math.exp(-xg) * xg**k / math.factorial(k)


def predict_match(home_xg, away_xg):
    home = 0.0
    draw = 0.0
    away = 0.0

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

    if total == 0:
        raise ValueError("Ошибка расчёта вероятностей")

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
            with st.spinner("Загружаем последние матчи..."):
                home_form = load_team_form_v2(
                    int(home_id), api_key
                )

                away_form = load_team_form_v2(
                    int(away_id), api_key
                )

            st.success("Статистика успешно загружена!")

            c1, c2 = st.columns(2)

            with c1:
                st.subheader("Хозяева")
                st.metric("Матчей", home_form["played"])
                st.metric("Забито за матч", home_form["scored"])
                st.metric("Пропущено за матч", home_form["conceded"])

            with c2:
                st.subheader("Гости")
                st.metric("Матчей", away_form["played"])
                st.metric("Забито за матч", away_form["scored"])
                st.metric("Пропущено за матч", away_form["conceded"])

            home_xg = estimate_xg(
                home_form["scored"],
                home_form["conceded"],
                away_form["conceded"],
                1.10
            )

            away_xg = estimate_xg(
                away_form["scored"],
                away_form["conceded"],
                home_form["conceded"],
                1.00
            )

            prediction = predict_match(home_xg, away_xg)

            st.subheader("Прогноз на основе статистики")
            st.write(f"xG хозяев: {home_xg}")
            st.write(f"xG гостей: {away_xg}")

            st.dataframe(
                [
                    {"Исход": "1", "Вероятность": prediction["1"]},
                    {"Исход": "X", "Вероятность": prediction["X"]},
                    {"Исход": "2", "Вероятность": prediction["2"]}
                ],
                width="stretch",
                hide_index=True
            )

        except Exception as error:
            st.error(f"Ошибка анализа: {error}")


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
# ==========================================
# TOTO 16 VERSION 2.8
# AUTOMATIC TEAM FORM ANALYSIS
# ==========================================
@st.cache_data(ttl=21600)
def load_team_form_v2(team_id, api_key):

    url = (
        "https://api.football-data.org/v4/"
        f"teams/{team_id}/matches"
    )

    response = requests.get(
        url,
        headers={"X-Auth-Token": api_key},
        params={
            "status": "FINISHED",
            "limit": 20
        },
        timeout=20
    )

    response.raise_for_status()

    matches = response.json().get("matches", [])

    matches.sort(
        key=lambda m: m.get("utcDate", ""),
        reverse=True
    )

    scored = []
    conceded = []
    recent = []

    for match in matches:

        home_id = match["homeTeam"]["id"]
        away_id = match["awayTeam"]["id"]

        score = match.get("score", {}).get("fullTime", {})

        hg = score.get("home")
        ag = score.get("away")

        if hg is None or ag is None:
            continue

        if home_id == team_id:
            scored.append(hg)
            conceded.append(ag)

        elif away_id == team_id:
            scored.append(ag)
            conceded.append(hg)

        else:
            continue

        recent.append(match)

        if len(scored) == 5:
            break

    if not scored:
        raise ValueError(
            "Нет доступных завершённых матчей команды"
        )

    return {
        "played": len(scored),
        "scored": round(sum(scored) / len(scored), 2),
        "conceded": round(sum(conceded) / len(conceded), 2),
        "matches": recent
    }


st.divider()
st.header("⚽ Toto 16 — автоматическая форма команд")

api_key = st.secrets.get("FOOTBALL_API_KEY", "")

with st.form("automatic_team_analysis"):

    col1, col2 = st.columns(2)

    with col1:
        home_id = st.number_input(
            "ID команды хозяев",
            min_value=1,
            value=57,
            key="auto_home_id"
        )

    with col2:
        away_id = st.number_input(
            "ID команды гостей",
            min_value=1,
            value=61,
            key="auto_away_id"
        )

    run_analysis = st.form_submit_button(
        "ЗАГРУЗИТЬ ФОРМУ КОМАНД",
        width="stretch"
    )

if run_analysis:

    if not api_key:
        st.error("API-ключ отсутствует в Secrets.")

    elif home_id == away_id:
        st.error("Выберите две разные команды.")

    else:
        try:
            with st.spinner("Загружаем последние матчи..."):

                home_form = load_team_form_v2(
    int(home_id), api_key
)

away_form = load_team_form_v2(
    int(away_id), api_key
)

            st.success("Статистика успешно загружена!")

            c1, c2 = st.columns(2)

            with c1:
                st.subheader("Хозяева")
                st.metric(
                    "Матчей",
                    home_form["played"]
                )
                st.metric(
                    "Забито за матч",
                    home_form["scored"]
                )
                st.metric(
                    "Пропущено за матч",
                    home_form["conceded"]
                )

            with c2:
                st.subheader("Гости")
                st.metric(
                    "Матчей",
                    away_form["played"]
                )
                st.metric(
                    "Забито за матч",
                    away_form["scored"]
                )
                st.metric(
                    "Пропущено за матч",
                    away_form["conceded"]
                )

            home_xg = estimate_xg(
                home_form["scored"],
                home_form["conceded"],
                away_form["conceded"],
                1.10
            )

            away_xg = estimate_xg(
                away_form["scored"],
                away_form["conceded"],
                home_form["conceded"],
                1.00
            )

            prediction = predict_match(
                home_xg,
                away_xg
            )

            st.subheader("Прогноз на основе статистики")

            st.write(f"xG хозяев: {home_xg}")
            st.write(f"xG гостей: {away_xg}")

            st.dataframe(
                [
                    {"Исход": "1", "Вероятность": prediction["1"]},
                    {"Исход": "X", "Вероятность": prediction["X"]},
                    {"Исход": "2", "Вероятность": prediction["2"]}
                ],
                width="stretch",
                hide_index=True
            )

            st.caption(
                "Расчёт по последним доступным матчам. "
                "Это экспериментальная модель, не гарантия результата."
            )

        except Exception as error:
            st.error(f"Ошибка анализа: {error}")
# =================================
# TOTO 16 VERSION 2.9
# DATA CONTROL
# =================================

st.divider()
st.header("🔄 Управление футбольными данными")

st.write(
    "Данные последних матчей сохраняются "
    "в кэше на 6 часов."
)

if st.button("ОБНОВИТЬ ФУТБОЛЬНУЮ СТАТИСТИКУ"):

    st.cache_data.clear()

    st.success(
        "Кэш очищен. При следующем запросе "
        "статистика будет загружена заново."
    )

st.caption(
    "Автоматическое обновление происходит "
    "при следующем обращении к данным."
)
# =========================================
# TOTO 16 VERSION 3.1
# FULL COUPON GENERATOR
# =========================================

st.divider()

st.header("🏆 TOTO 16 — генератор полного купона")

st.write(
    "Введите данные 16 матчей и получите "
    "общую таблицу вероятностей."
)

with st.form("coupon_generator"):

    fixtures = []

    for i in range(1, 17):

        st.markdown(f"### Матч {i}")

        col1, col2 = st.columns(2)

        with col1:

            home = st.text_input(
                "Хозяева",
                key=f"coupon_home_{i}"
            )

            home_xg = st.number_input(
                "xG хозяев",
                min_value=0.1,
                max_value=5.0,
                value=1.3,
                step=0.1,
                key=f"coupon_hxg_{i}"
            )

        with col2:

            away = st.text_input(
                "Гости",
                key=f"coupon_away_{i}"
            )

            away_xg = st.number_input(
                "xG гостей",
                min_value=0.1,
                max_value=5.0,
                value=1.1,
                step=0.1,
                key=f"coupon_axg_{i}"
            )

        fixtures.append({
            "home": home,
            "away": away,
            "home_xg": home_xg,
            "away_xg": away_xg
        })

        st.divider()

    generate_coupon = st.form_submit_button(
        "СФОРМИРОВАТЬ КУПОН TOTO 16",
        width="stretch"
    )


if generate_coupon:

    incomplete = any(
        not match["home"].strip()
        or not match["away"].strip()
        for match in fixtures
    )

    if incomplete:

        st.error("Заполните названия всех команд.")

    else:

        coupon_results = build_coupon(fixtures)

        st.success("Купон из 16 матчей рассчитан!")

        st.subheader("📊 Итоговая таблица")

        st.dataframe(
            coupon_results,
            width="stretch",
            hide_index=True
        )

        predictions = [
            row["Прогноз"]
            for row in coupon_results
        ]

        st.subheader("🎯 Итоговая комбинация")

        st.code(
            " | ".join(predictions)
        )

        st.caption(
            "Прогнозы основаны на введённых xG. "
            "Они не являются гарантией результата."
        )
# =========================================
# TOTO 16 VERSION 3.3
# FIXTURE IMPORT
# =========================================

st.divider()

st.header("📥 Импорт расписания Toto 16")

st.write(
    "Вставьте список из 16 матчей. "
    "Каждая строка должна содержать хозяев и гостей."
)

fixture_text = st.text_area(
    "Расписание матчей",
    placeholder=(
        "Maccabi Haifa;Hapoel Tel Aviv\n"
        "Beitar Jerusalem;Maccabi Tel Aviv"
    ),
    height=300,
    key="fixture_import_text"
)

if st.button("ПРОВЕРИТЬ ИМПОРТ 16 МАТЧЕЙ"):

    try:

        imported_fixtures = parse_fixtures(
            fixture_text
        )

        st.session_state["imported_fixtures"] = (
            imported_fixtures
        )

        st.success(
            f"Успешно импортировано: "
            f"{len(imported_fixtures)} матчей"
        )

        st.dataframe(
            [
                {
                    "№": i,
                    "Хозяева": match["home"],
                    "Гости": match["away"]
                }
                for i, match in enumerate(
                    imported_fixtures, 1
                )
            ],
            width="stretch",
            hide_index=True
        )

    except ValueError as error:

        st.error(str(error))


if "imported_fixtures" in st.session_state:

    st.info(
        "Расписание сохранено в текущей сессии приложения."
    )
# =========================================
# TOTO 16 VERSION 3.4
# IMPORTED FIXTURES + AI PREDICTION
# =========================================

st.divider()
st.header("🏆 TOTO 16 — прогноз импортированного тура")

if "imported_fixtures" not in st.session_state:

    st.warning(
        "Сначала импортируйте 16 матчей в разделе расписания."
    )

else:

    imported = st.session_state["imported_fixtures"]

    st.success(
        f"Загружено матчей: {len(imported)}"
    )

    st.write(
        "Введите ожидаемые голы (xG) для каждой команды."
    )

    with st.form("imported_coupon_analysis"):

        prediction_fixtures = []

        for i, match in enumerate(imported, 1):

            st.markdown(
                f"**Матч {i}: {match['home']} — {match['away']}**"
            )

            col1, col2 = st.columns(2)

            with col1:
                home_xg = st.number_input(
                    "xG хозяев",
                    min_value=0.1,
                    max_value=5.0,
                    value=1.3,
                    step=0.1,
                    key=f"import_hxg_{i}"
                )

            with col2:
                away_xg = st.number_input(
                    "xG гостей",
                    min_value=0.1,
                    max_value=5.0,
                    value=1.1,
                    step=0.1,
                    key=f"import_axg_{i}"
                )

            prediction_fixtures.append({
                "home": match["home"],
                "away": match["away"],
                "home_xg": home_xg,
                "away_xg": away_xg
            })

        calculate = st.form_submit_button(
            "РАССЧИТАТЬ ВСЕ 16 МАТЧЕЙ",
            width="stretch"
        )

    if calculate:

        try:

            results = build_coupon(
                prediction_fixtures
            )

            st.session_state["last_coupon"] = results

            st.success(
                "Расчёт всех 16 матчей завершён!"
            )

            st.subheader("Таблица прогнозов")

            st.dataframe(
                results,
                width="stretch",
                hide_index=True
            )

            combination = " | ".join(
                row["Прогноз"] for row in results
            )

            st.subheader("Итоговая комбинация")

            st.code(combination)

            st.download_button(
                "СКАЧАТЬ ПРОГНОЗ CSV",
                data=__import__("pandas").DataFrame(
                    results
                ).to_csv(index=False).encode("utf-8-sig"),
                file_name="toto16_predictions.csv",
                mime="text/csv"
            )

        except Exception as error:

            st.error(
                f"Ошибка расчёта: {error}"
            )
# =========================================
# TOTO 16 VERSION 3.6.1
# REAL WINNER 16 FIXTURE LOADER
# =========================================

st.divider()
st.header("🇮🇱 Автоматическая загрузка Winner 16")


if st.button(
    "ЗАГРУЗИТЬ ПОСЛЕДНИЙ КУПОН WINNER 16",
    width="stretch"
):
    try:
        with st.spinner("Загружаем купон..."):
            data = load_winner16()

        matches = data.get("matches", [])

        st.session_state["winner16_data"] = data

        saved = save_round(data)

        if saved:
            st.success("Тур сохранён в истории!")
        else:
            st.info("Этот тур уже есть в истории.")

        st.write("Номер тура:", data.get("round"))
        st.write("Количество матчей:", len(matches))

        if matches:
            st.json(matches)
        else:
            st.warning("Матчи не распознаны.")

    except Exception as error:
        st.error(f"Ошибка загрузки: {error}")


    except Exception as error:

        st.error(
            f"Ошибка загрузки Winner 16: {error}"
        )
# TOTO 16 VERSION 3.7
st.divider()
st.header("📚 История Winner 16")

history = get_history()

if history:
    for row in history:
        st.write({
            "ID": row[0],
            "Тур": row[1],
            "Матчей": row[2],
            "Дата": row[4]
        })
else:
    st.info("История пока пустая.")
# =========================================
# TOTO 16 VERSION 3.9.1
# TEAM FORM API TEST
# =========================================

st.divider()

st.header("⚽ Проверка автоматической формы команд")

team_id_test = st.number_input(
    "ID футбольной команды",
    min_value=1,
    value=57,
    step=1,
    key="team_id_api_test"
)

if st.button(
    "Загрузить последние 5 матчей",
    key="load_team_form_test",
    width="stretch"
):

    try:
        with st.spinner("Получаем статистику команды..."):

            form = load_team_form(int(team_id_test))

        st.success("Статистика успешно загружена!")

        st.metric(
            "Количество матчей",
            form["played"]
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Забито в среднем",
                form["scored"]
            )

        with col2:
            st.metric(
                "Пропущено в среднем",
                form["conceded"]
            )

        st.json(form)

    except Exception as error:
        st.error(f"Ошибка API: {error}")
