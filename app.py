from loader import load_winner16

from loader import load_winner16, check_all_sources
import streamlit as st
import pandas as pd
from predictor import predict_ma
st.set_page_config(
    page_title="Toto 16 AI Predictor",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ TOTO 16 AI PREDICTOR")
st.caption("Версия 2.1 | Winner 16 Israel")

st.info(
    "Введите команды и ожидаемые голы (xG). "
    "Модель рассчитает вероятности 1-X-2."
)

with st.form("matches_form"):

    matches = []

    for i in range(16):
        st.markdown(f"### Матч {i + 1}")

        c1, c2 = st.columns(2)

        with c1:
            home = st.text_input(
                "Хозяева",
                key=f"home_{i}"
            )

        with c2:
            away = st.text_input(
                "Гости",
                key=f"away_{i}"
            )

        c3, c4 = st.columns(2)

        with c3:
            home_xg = st.number_input(
                "xG хозяев",
                min_value=0.05,
                max_value=5.0,
                value=1.35,
                step=0.05,
                key=f"hxg_{i}"
            )

        with c4:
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
            "hxg": home_xg,
            "axg": away_xg
        })

        st.divider()

    submitted = st.form_submit_button(
        "РАССЧИТАТЬ 16 МАТЧЕЙ",
        width="stretch"
    )

if submitted:

    results = []
    errors = []

    for i, match in enumerate(matches):

        home = match["home"].strip()
        away = match["away"].strip()

        if not home or not away:
            errors.append(
                f"Матч {i + 1}: заполните обе команды"
            )
            continue

        prediction = predict_match(
            match["hxg"],
            match["axg"]
        )

        ranking = sorted(
            prediction,
            key=prediction.get,
            reverse=True
        )

        results.append({
            "Матч": f"{home} - {away}",
            "1 (%)": prediction["1"],
            "X (%)": prediction["X"],
            "2 (%)": prediction["2"],
            "Прогноз": ranking[0],
            "Двойной исход": ranking[0] + ranking[1]
        })

    if errors:
        st.warning("\n".join(errors))

    if results:
        st.session_state["results"] = results

if "results" in st.session_state:

    results = st.session_state["results"]

    st.header("📊 Результаты анализа")

    st.success(
        f"Рассчитано матчей: {len(results)} из 16"
    )

    for i, result in enumerate(results):

        with st.container(border=True):

            st.markdown(
                f"**{i + 1}. {result['Матч']}**"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric("1", f"{result['1 (%)']}%")
            c2.metric("X", f"{result['X (%)']}%")
            c3.metric("2", f"{result['2 (%)']}%")

            st.write(
                f"Основной исход: **{result['Прогноз']}**"
            )

            st.write(
                f"Двойной исход: **{result['Двойной исход']}**"
            )

    df = pd.DataFrame(results)

    st.subheader("Сводная таблица")

    st.dataframe(
        df,
        width="stretch",
        hide_index=True
    )

    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "Скачать результаты CSV",
        data=csv,
        file_name="toto16_results.csv",
        mime="text/csv",
        width="stretch"
    )

st.divider()

st.caption(
    "Модель Пуассона. Результаты являются "
    "статистическими оценками, а не гарантиями."
)
st.divider()

st.header("🌐 Автоматическая проверка источников")

if st.button("ПРОВЕРИТЬ ИСТОЧНИКИ", width="stretch"):

    with st.spinner("Проверяем сайты..."):

        sources = check_all_sources()

    for source in sources:

        st.write("Источник:", source["source"])

        if source["status"] == "Доступен":
            st.success(source["status"])
        else:
            st.warning(source["status"])

        st.caption(source["title"])
st.divider()

st.header("🇮🇱 Автоматическая загрузка Winner 16")

if st.button(
    "ЗАГРУЗИТЬ НОВЫЙ ТУР",
    width="stretch"
):
    try:
        with st.spinner("Загружаем матчи..."):
            data = load_winner16()

        st.success(
            f"Загружен тур № {data['round']}: "
            f"{data['count']} матчей"
        )

        st.session_state["winner16_matches"] = data

    except Exception as error:
        st.error(f"Ошибка загрузки: {error}")

if "winner16_matches" in st.session_state:

    data = st.session_state["winner16_matches"]

    st.subheader(f"Тур № {data['round']}")

    import pandas as pd

    df = pd.DataFrame(data["matches"])

    st.dataframe(
        df,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Источник: Telesport. "
        "Проверьте актуальность расписания перед использованием."
    )
