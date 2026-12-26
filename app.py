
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


def poisson(k, xg):
    return math.exp(-xg) * xg**k / math.factorial(k)


def predict_match(home_xg, away_xg):
    home = draw = away = 0.0

DB_NAME = "toto16_history.db"


def init_database():
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            coupon TEXT,
            results TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_prediction(results):
    conn = sqlite3.connect(DB_NAME)

    coupon = " | ".join(
        str(row["Прогноз"]) for row in results
    )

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

    conn.commit()
    conn.close()


def load_history():
    conn = sqlite3.connect(DB_NAME)

    rows = conn.execute(
        """
        SELECT created_at, coupon, results
        FROM predictions
        ORDER BY id DESC
        LIMIT 30
        """
    ).fetchall()

    conn.close()
    return rows


init_database()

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


st.title("⚽ TOTO 16 AI PREDICTOR")
st.caption("Математический анализ 16 футбольных матчей")

st.info(
    "Версия 2.4 — автономная модель Пуассона. "
    "Данные команд и xG вводятся вручную."
)

with st.form("toto16_form"):

    st.subheader("Введите 16 матчей")

    matches = []

    for i in range(1, 17):

        st.markdown(f"**Матч {i}**")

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
        "РАССЧИТАТЬ ВСЕ 16 МАТЧЕЙ",
        width="stretch"
    )


if submitted:

    if any(not m["home"].strip() or not m["away"].strip()
           for m in matches):

        st.error("Заполните названия всех команд.")

    else:

        results = []

        for m in matches:

            prediction = predict_match(
                m["home_xg"],
                m["away_xg"]
            )

            choices = [
                ("1", prediction["1"]),
                ("X", prediction["X"]),
                ("2", prediction["2"])
            ]

            best = max(choices, key=lambda x: x[1])

            results.append({
                "№": m["number"],
                "Матч": m["home"] + " — " + m["away"],
                "1 %": prediction["1"],
                "X %": prediction["X"],
                "2 %": prediction["2"],
                "Прогноз": best[0]
            })

        st.success("Расчёт 16 матчей завершён!")
save_prediction(results)
st.success("Прогноз сохранён в истории!")
        st.subheader("Результаты анализа")

        st.dataframe(
            results,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Бланк Toto 16")

        coupon = " | ".join(
            r["Прогноз"] for r in results
        )

        st.code(coupon)

        st.caption(
            "Вероятности являются математическими оценками, "
            "а не гарантией результата."
        )
st.divider()

st.header("📚 История прогнозов")

history = load_history()

if history:

    for created_at, coupon, saved_results in history:

        with st.expander(
            f"Прогноз от {created_at}"
        ):

            st.write("Итоговый бланк:")
            st.code(coupon)

            st.dataframe(
                json.loads(saved_results),
                use_container_width=True,
                hide_index=True
            )

else:
    st.info("История прогнозов пока пуста.")
    
