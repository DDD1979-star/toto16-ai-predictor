
import streamlit as st
import pandas as pd
import math

st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)

def poisson(k, lam):
    return math.exp(-lam) * lam**k / math.factorial(k)

def predict(home_xg, away_xg):
    p1 = 0.0
    px = 0.0
    p2 = 0.0

    for h in range(11):
        for a in range(11):
            probability = (
                poisson(h, home_xg) *
                poisson(a, away_xg)
            )

            if h > a:
                p1 += probability
            elif h == a:
                px += probability
            else:
                p2 += probability

    total = p1 + px + p2

    return [
        p1 / total * 100,
        px / total * 100,
        p2 / total * 100
    ]

st.title("TOTO 16 AI PREDICTOR")
st.subheader("Футбольная аналитика")

st.info("Введите команды и ожидаемые голы (xG).")

data = pd.DataFrame([
    {
        "Хозяева": "",
        "Гости": "",
        "xG хозяев": 1.35,
        "xG гостей": 1.05
    }
    for _ in range(16)
])

edited = st.data_editor(
    data,
    use_container_width=True,
    hide_index=True
)

if st.button("РАССЧИТАТЬ ПРОГНОЗЫ"):
    results = []

    for _, row in edited.iterrows():
        home = str(row["Хозяева"]).strip()
        away = str(row["Гости"]).strip()

        if not home or not away:
            continue

        p = predict(
            float(row["xG хозяев"]),
            float(row["xG гостей"])
        )

        labels = ["1", "X", "2"]
        order = sorted(
            range(3),
            key=lambda i: p[i],
            reverse=True
        )

        results.append({
            "Матч": home + " - " + away,
            "1": round(p[0], 1),
            "X": round(p[1], 1),
            "2": round(p[2], 1),
            "Прогноз": labels[order[0]],
            "Двойной исход": (
                labels[order[0]] + labels[order[1]]
            )
        })

    if results:
        st.success("Анализ завершён")
        st.dataframe(
            pd.DataFrame(results),
            use_container_width=True
        )
    else:
        st.warning("Заполните названия команд.")

st.caption(
    "Версия 1.0. Демонстрационная математическая модель. "
    "Данные xG вводятся вручную."
)
