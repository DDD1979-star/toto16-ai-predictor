

import streamlit as st
import math
import pandas as pd
from predictor import predict_match
st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)

st.markdown("""
<style>
.main .block-container {
    padding-top: 1.5rem;
    max-width: 950px;
}
.match-card {
    padding: 12px;
    border: 1px solid #555;
    border-radius: 12px;
    margin-bottom: 10px;
}
</style>
""", unsafe_allow_html=True)


def poisson(k, lam):


def predictprediction = predict_match(
    match["home_xg"],
    match["away_xg"]
)

p = [
    prediction["1"],
    prediction["X"],
    prediction["2"]
]

    for h in range(11):
        for a in range(11):
            prob = (
                poisson(h, home_xg)
                * poisson(a, away_xg)
            )

            if h > a:
                p1 += prob
            elif h == a:
                px += prob
            else:
                p2 += prob

    total = p1 + px + p2

    return [
        p1 / total * 100,
        px / total * 100,
        p2 / total * 100
    ]


st.title("⚽ TOTO 16 AI PREDICTOR")
st.caption("Версия 2.0 | Мобильная аналитическая система")

st.info(
    "Введите 16 матчей. Модель рассчитает "
    "вероятности победы, ничьей и поражения."
)

st.subheader("Настройка тура")

with st.form("toto16_form"):

    matches = []

    for i in range(16):

        st.markdown(f"### Матч {i + 1}")

        col1, col2 = st.columns(2)

        with col1:
            home = st.text_input(
                "Хозяева",
                key=f"home_{i}",
                placeholder="Команда хозяев"
            )

        with col2:
            away = st.text_input(
                "Гости",
                key=f"away_{i}",
                placeholder="Команда гостей"
            )

        col3, col4 = st.columns(2)

        with col3:
            home_xg = st.number_input(
                "xG хозяев",
                min_value=0.05,
                max_value=5.0,
                value=1.35,
                step=0.05,
                key=f"hxg_{i}"
            )

        with col4:
            away_xg = st.number_input(
                "xG гостей",
                min_value=0.05,
                max_value=5.0,
                value=1.05,
                step=0.05,
                key=f"axg_{i}"
            )

        matches.append({
            "home": home,
            "away": away,
            "home_xg": home_xg,
            "away_xg": away_xg
        })

        st.divider()

    submitted = st.form_submit_button(
        "🚀 РАССЧИТАТЬ ВСЕ 16 МАТЧЕЙ",
        use_container_width=True
    )

if submitted:

    results = []
    errors = []

    for i, match in enumerate(matches):

        if not match["home"].strip():
            errors.append(f"Матч {i+1}: не указаны хозяева")
            continue

        if not match["away"].strip():
            errors.append(f"Матч {i+1}: не указаны гости")
            continue

        p = predict(
            match["home_xg"],
            match["away_xg"]
        )

        labels = ["1", "X", "2"]

        ranking = sorted(
            range(3),
            key=lambda x: p[x],
            reverse=True
        )

        results.append({
            "Матч": (
                match["home"] + " - " + match["away"]
            ),
            "1 (%)": round(p[0], 1),
            "X (%)": round(p[1], 1),
            "2 (%)": round(p[2], 1),
            "Прогноз": labels[ranking[0]],
            "Двойной исход": (
                labels[ranking[0]]
                + labels[ranking[1]]
            ),
            "Уверенность (%)": round(
                p[ranking[0]], 1
            )
        })

    if errors:
        st.warning(
            "Не все матчи заполнены:\n\n"
            + "\n".join(errors)
        )

    if results:
        st.session_state["results"] = results

if "results" in st.session_state:

    results = st.session_state["results"]

    st.divider()
    st.header("📊 Результаты анализа")

    st.success(
        f"Рассчитано матчей: {len(results)} из 16"
    )

    for i, r in enumerate(results):

        with st.container(border=True):

            st.markdown(f"**Матч {i+1}: {r['Матч']}**")

            c1, c2, c3 = st.columns(3)

            c1.metric("1", f"{r['1 (%)']}%")
            c2.metric("X", f"{r['X (%)']}%")
            c3.metric("2", f"{r['2 (%)']}%")

            st.write(
                f"Основной прогноз: **{r['Прогноз']}**"
            )

            st.write(
                f"Двойной исход: **{r['Двойной исход']}**"
            )

    st.subheader("Итоговая таблица")

    df = pd.DataFrame(results)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "📥 Скачать результаты CSV",
        data=csv,
        file_name="toto16_predictions.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.caption(
        "Вероятности рассчитаны математической моделью "
        "Пуассона на основе введённых xG. "
        "Это не гарантированные результаты."
    )

st.divider()

st.subheader("О системе")

st.write("""
Версия 2.0 использует математическую модель Пуассона.
Она рассчитывает вероятности исходов 1-X-2.

Автоматическая загрузка расписания, статистики команд
и реальных xG пока не подключена.
""")

