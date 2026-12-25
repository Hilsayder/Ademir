import random
import sqlite3
from datetime import date, timedelta
import pandas as pd
import streamlit as st

DB_FILE = "csp_record_v2.db"


# ------------------------------------------------------------------------------
# РАБОТА С БАЗОЙ ДАННЫХ (ФУНКЦИОНАЛЬНЫЙ СТИЛЬ, SQLite 3, 1000 ЗАПИСЕЙ)
# ------------------------------------------------------------------------------
def get_conn():
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def setup_database():
    with get_conn() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS disciplines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL,
            norm REAL NOT NULL CHECK(norm > 0),
            mode TEXT NOT NULL CHECK(mode IN ('min', 'max'))
        );
        CREATE TABLE IF NOT EXISTS venues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            location TEXT NOT NULL,
            seats INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS athletes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bib INTEGER UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            birth_year INTEGER NOT NULL,
            category TEXT NOT NULL,
            medical_ok INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS meets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            meet_date TEXT NOT NULL,
            discipline_id INTEGER NOT NULL,
            venue_id INTEGER NOT NULL,
            FOREIGN KEY(discipline_id) REFERENCES disciplines(id),
            FOREIGN KEY(venue_id) REFERENCES venues(id)
        );
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meet_id INTEGER NOT NULL,
            athlete_id INTEGER NOT NULL,
            raw_value REAL NOT NULL CHECK(raw_value > 0),
            score REAL NOT NULL CHECK(score > 0),
            created_at TEXT NOT NULL,
            FOREIGN KEY(meet_id) REFERENCES meets(id),
            FOREIGN KEY(athlete_id) REFERENCES athletes(id)
        );
        """)

        if con.execute("SELECT COUNT(*) FROM disciplines").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO disciplines (title, unit, norm, mode) VALUES (?, ?, ?, ?)",
                [
                    ("Бег 100 метров", "с", 11.20, "min"),
                    ("Плавание 100 м в/с", "с", 54.00, "min"),
                    ("Рывок (тяж. атлетика)", "кг", 120.00, "max"),
                    ("Прыжок в длину", "м", 7.40, "max"),
                    ("Бег 400 метров", "с", 49.50, "min"),
                ],
            )
            con.executemany(
                "INSERT INTO venues (title, location, seats) VALUES (?, ?, ?)",
                [
                    ("Стадион «Рекорд»", "ул. Спортивная, 1", 500),
                    ("Бассейн «Волна»", "ул. Олимпийская, 12", 120),
                    ("Зал «Олимп»", "ул. Спортивная, 3", 80),
                    ("Манеж ЦСП", "ул. Победы, 44", 300),
                ],
            )
            con.executemany(
                "INSERT INTO athletes (bib, full_name, birth_year, category, medical_ok) VALUES (?, ?, ?, ?, ?)",
                [
                    (301, "Волков Артём Сергеевич", 2005, "КМС", 1),
                    (302, "Соколова Анна Дмитриевна", 2006, "I разряд", 1),
                    (303, "Морозов Максим Игоревич", 2004, "МС", 1),
                    (304, "Лебедева Дарья Алексеевна", 2007, "II разряд", 1),
                    (305, "Новиков Егор Владимирович", 2005, "I разряд", 1),
                    (306, "Орлова Полина Андреевна", 2006, "КМС", 1),
                    (307, "Ковалёв Никита Романович", 2003, "МС", 1),
                    (308, "Белова Ксения Олеговна", 2007, "II разряд", 1),
                    (309, "Громов Денис Павлович", 2004, "I разряд", 1),
                    (310, "Зайцева Виктория Игоревна", 2005, "КМС", 1),
                ],
            )
            con.executemany(
                "INSERT INTO meets (name, meet_date, discipline_id, venue_id) VALUES (?, ?, ?, ?)",
                [
                    ("Весенний старт 100 м", "2026-04-12", 1, 1),
                    ("Кубок бассейна 100 м", "2026-05-03", 2, 2),
                    ("Турнир «Сила Кубани»", "2026-05-25", 3, 3),
                    ("Открытые прыжки", "2026-06-14", 4, 4),
                    ("Первенство города 400 м", "2026-07-19", 5, 1),
                    ("Осенний финал 100 м", "2026-09-12", 1, 1),
                ],
            )

        current_cnt = con.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        if current_cnt < 1000:
            rng = random.Random(777)
            meets_info = con.execute("""
                SELECT m.id, m.meet_date, d.norm, d.mode
                FROM meets m JOIN disciplines d ON m.discipline_id = d.id
            """).fetchall()
            ath_ids = [r[0] for r in con.execute("SELECT id FROM athletes").fetchall()]

            batch = []
            for i in range(1000 - current_cnt):
                m_id, m_date, norm, mode = rng.choice(meets_info)
                a_id = rng.choice(ath_ids)
                val = round(norm * rng.uniform(0.87, 1.13), 2)
                score = round((norm / val) * 100.0, 2) if mode == "min" else round((val / norm) * 100.0, 2)
                day_shift = (date(2026, 4, 1) + timedelta(days=rng.randint(0, 180))).isoformat()
                batch.append((m_id, a_id, val, score, day_shift))

            con.executemany(
                "INSERT INTO results (meet_id, athlete_id, raw_value, score, created_at) VALUES (?, ?, ?, ?, ?)",
                batch,
            )


def calc_score(val: float, norm: float, mode: str) -> float:
    if val <= 0:
        raise ValueError("Значение должно быть больше нуля")
    return round((norm / val) * 100.0, 2) if mode == "min" else round((val / norm) * 100.0, 2)


def query_df(sql: str, params=()) -> pd.DataFrame:
    with get_conn() as con:
        return pd.read_sql_query(sql, con, params=params)


# ------------------------------------------------------------------------------
# ОФОРМЛЕНИЕ: СВЕТЛЫЙ ОФИЦИАЛЬНЫЙ ПОРТАЛ (БЕЗ САЙДБАРА, ВЕРХНИЕ ВКЛАДКИ)
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="ЦСП «Рекорд» — Портал протоколов",
    page_icon="🥇",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .stApp {
        background-color: #F4F6F9;
        color: #1E293B;
    }
    .topbar {
        background-color: #FFFFFF;
        border-bottom: 3px solid #2563EB;
        padding: 16px 24px;
        border-radius: 6px;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
        margin-bottom: 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .topbar h1 {
        font-size: 22px;
        margin: 0;
        color: #0F172A;
        font-weight: 700;
    }
    .topbar p {
        font-size: 13px;
        margin: 2px 0 0 0;
        color: #64748B;
    }
    .badge {
        background-color: #DBEAFE;
        color: #1D4ED8;
        padding: 6px 12px;
        border-radius: 999px;
        font-size: 13px;
        font-weight: 600;
    }
    .stat-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 14px 18px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }
    .stat-label { font-size: 12px; color: #64748B; text-transform: uppercase; letter-spacing: 0.4px; }
    .stat-num { font-size: 26px; font-weight: 800; color: #1E3A8A; margin-top: 4px; }
</style>
""", unsafe_allow_html=True)

setup_database()

total_results = int(query_df("SELECT COUNT(*) AS c FROM results")["c"].iloc[0])
total_athletes = int(query_df("SELECT COUNT(*) AS c FROM athletes")["c"].iloc[0])
total_meets = int(query_df("SELECT COUNT(*) AS c FROM meets")["c"].iloc[0])
avg_score = float(query_df("SELECT ROUND(AVG(score), 2) AS a FROM results")["a"].iloc[0])

st.markdown(f"""
<div class="topbar">
    <div>
        <h1>🥇 Центр спортивной подготовки «Рекорд»</h1>
        <p>Информационный портал учёта соревнований, протоколов и разрядных нормативов</p>
    </div>
    <div class="badge">База данных: {total_results} записей</div>
</div>
""", unsafe_allow_html=True)

tab_dash, tab_entry, tab_athletes, tab_venues = st.tabs([
    "Обзор и аналитика",
    "Ввод результата и протокол",
    "Спортсмены (поиск и добавление)",
    "Дисциплины и арены",
])

# ------------------------------------------------------------------------------
# ВКЛАДКА 1: ДАШБОРД И ДИНАМИКА
# ------------------------------------------------------------------------------
with tab_dash:
    k1, k2, k3, k4 = st.columns(4)
    for col, lbl, val in [
        (k1, "Всего выступлений", f"{total_results:,}".replace(",", " ")),
        (k2, "Атлетов в реестре", str(total_athletes)),
        (k3, "Проведено турниров", str(total_meets)),
        (k4, "Средний балл Pᵢ", f"{avg_score:.2f}"),
    ]:
        col.markdown(
            f'<div class="stat-card"><div class="stat-label">{lbl}</div><div class="stat-num">{val}</div></div>',
            unsafe_allow_html=True,
        )

    st.write("")
    c_left, c_right = st.columns([1.3, 1.0], gap="medium")

    with c_left:
        st.subheader("Динамика среднего балла по месяцам (2026)")
        df_trend = query_df("""
            SELECT substr(created_at, 1, 7) AS Месяц,
                   ROUND(AVG(score), 2) AS "Средний балл"
            FROM results
            GROUP BY Месяц
            ORDER BY Месяц
        """)
        st.area_chart(df_trend.set_index("Месяц"), color="#2563EB")

    with c_right:
        st.subheader("Топ-5 атлетов по сумме очков")
        df_top = query_df("""
            SELECT a.full_name AS Спортсмен,
                   a.category AS Разряд,
                   COUNT(r.id) AS Стартов,
                   ROUND(SUM(r.score), 1) AS Очки
            FROM results r
            JOIN athletes a ON r.athlete_id = a.id
            GROUP BY a.id
            ORDER BY Очки DESC
            LIMIT 5
        """)
        st.dataframe(df_top, use_container_width=True, hide_index=True)

        csv_all = query_df("""
            SELECT r.id AS ID, r.created_at AS Дата, m.name AS Турнир,
                   a.full_name AS Спортсмен, r.raw_value AS Результат, r.score AS Очки
            FROM results r
            JOIN meets m ON r.meet_id = m.id
            JOIN athletes a ON r.athlete_id = a.id
            ORDER BY r.id DESC
        """).to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "Скачать полный архив протоколов (CSV)",
            data=csv_all,
            file_name="csp_record_archive.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ------------------------------------------------------------------------------
# ВКЛАДКА 2: ВВОД РЕЗУЛЬТАТА И ФИЛЬТРАЦИЯ ПРОТОКОЛА
# ------------------------------------------------------------------------------
with tab_entry:
    meets_df = query_df("""
        SELECT m.id, m.name, m.meet_date, d.title AS disc, d.unit, d.norm, d.mode
        FROM meets m JOIN disciplines d ON m.discipline_id = d.id
        ORDER BY m.id
    """)
    ath_df = query_df("SELECT id, bib, full_name, category, medical_ok FROM athletes ORDER BY bib")

    with st.expander("➕ Зарегистрировать новый результат выступления", expanded=True):
        m_opts = {f"{r['name']} ({r['disc']}, {r['meet_date']})": r for _, r in meets_df.iterrows()}
        a_opts = {f"№{r['bib']} — {r['full_name']} ({r['category']})": r for _, r in ath_df.iterrows()}

        f1, f2, f3, f4 = st.columns([2.2, 2.0, 1.1, 1.2])
        chosen_m_key = f1.selectbox("Турнир / дисциплина", list(m_opts.keys()))
        m_row = m_opts[chosen_m_key]
        chosen_a_key = f2.selectbox("Участник", list(a_opts.keys()))
        a_row = a_opts[chosen_a_key]
        raw_val = f3.number_input(
            f"Результат ({m_row['unit']})",
            min_value=0.01,
            value=round(float(m_row["norm"]) * 0.99, 2),
            step=0.05,
        )
        f4.write("")
        f4.write("")
        if f4.button("Сохранить в БД", type="primary", use_container_width=True):
            if int(a_row["medical_ok"]) != 1:
                st.error("У спортсмена отсутствует медицинский допуск.")
            else:
                sc = calc_score(raw_val, float(m_row["norm"]), m_row["mode"])
                with get_conn() as con:
                    con.execute(
                        "INSERT INTO results (meet_id, athlete_id, raw_value, score, created_at) VALUES (?, ?, ?, ?, ?)",
                        (int(m_row["id"]), int(a_row["id"]), raw_val, sc, date.today().isoformat()),
                    )
                st.success(f"Записано! Очки Pᵢ = {sc}")
                st.rerun()

    st.subheader("Просмотр и фильтрация протокола")
    fl1, fl2, fl3 = st.columns([1.8, 1.4, 1.0])
    search_name = fl1.text_input("Поиск по фамилии или имени", placeholder="Например: Волков")
    filter_cat = fl2.multiselect("Фильтр по разряду", ["МС", "КМС", "I разряд", "II разряд"], default=[])
    row_limit = fl3.selectbox("Показать строк", [50, 150, 500, 1000], index=1)

    sql = """
        SELECT r.id AS ID,
               r.created_at AS Дата,
               m.name AS Турнир,
               a.full_name AS Спортсмен,
               a.category AS Разряд,
               r.raw_value || ' ' || d.unit AS Результат,
               r.score AS "Очки Pᵢ"
        FROM results r
        JOIN meets m ON r.meet_id = m.id
        JOIN disciplines d ON m.discipline_id = d.id
        JOIN athletes a ON r.athlete_id = a.id
        WHERE 1=1
    """
    params = []
    if search_name.strip():
        sql += " AND a.full_name LIKE ?"
        params.append(f"%{search_name.strip()}%")
    if filter_cat:
        placeholders = ",".join(["?"] * len(filter_cat))
        sql += f" AND a.category IN ({placeholders})"
        params.extend(filter_cat)

    sql += f" ORDER BY r.id DESC LIMIT {int(row_limit)}"
    st.dataframe(query_df(sql, params), use_container_width=True, hide_index=True, height=380)

# ------------------------------------------------------------------------------
# ВКЛАДКА 3: СПОРТСМЕНЫ (ДОБАВЛЕНИЕ + ЛИЧНАЯ КАРТОЧКА)
# ------------------------------------------------------------------------------
with tab_athletes:
    col_add, col_card = st.columns([1.15, 1.25], gap="large")

    with col_add:
        st.subheader("Добавить нового спортсмена")
        next_bib = int(query_df("SELECT COALESCE(MAX(bib), 300) + 1 AS nb FROM athletes")["nb"].iloc[0])
        with st.form("new_athlete_form", clear_on_submit=True):
            n_bib = st.number_input("Нагрудный номер (код)", min_value=1, value=next_bib, step=1)
            n_name = st.text_input("ФИО спортсмена", placeholder="Петров Иван Алексеевич")
            n_year = st.number_input("Год рождения", min_value=1960, max_value=2015, value=2006)
            n_cat = st.selectbox("Спортивный разряд", ["II разряд", "I разряд", "КМС", "МС"])
            n_med = st.checkbox("Есть действующий медосмотр", value=True)
            if st.form_submit_button("Добавить в реестр", type="primary", use_container_width=True):
                if not n_name.strip():
                    st.error("Введите ФИО спортсмена.")
                else:
                    try:
                        with get_conn() as con:
                            con.execute(
                                "INSERT INTO athletes (bib, full_name, birth_year, category, medical_ok) VALUES (?, ?, ?, ?, ?)",
                                (int(n_bib), n_name.strip(), int(n_year), n_cat, 1 if n_med else 0),
                            )
                        st.success(f"Спортсмен «{n_name}» добавлен!")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Спортсмен с таким нагрудным номером уже существует.")

    with col_card:
        st.subheader("Карточка спортсмена")
        all_a = query_df("SELECT id, bib, full_name, category, birth_year FROM athletes ORDER BY full_name")
        card_map = {f"{r['full_name']} (№{r['bib']}, {r['category']})": r for _, r in all_a.iterrows()}
        sel_card = st.selectbox("Выберите спортсмена", list(card_map.keys()))
        sel_r = card_map[sel_card]

        stats = query_df("""
            SELECT COUNT(*) AS cnt,
                   ROUND(COALESCE(MAX(score), 0), 2) AS best_s,
                   ROUND(COALESCE(AVG(score), 0), 2) AS avg_s
            FROM results WHERE athlete_id = ?
        """, (int(sel_r["id"]),)).iloc[0]

        s1, s2, s3 = st.columns(3)
        s1.metric("Стартов", int(stats["cnt"]))
        s2.metric("Лучший балл", float(stats["best_s"]))
        s3.metric("Средний балл", float(stats["avg_s"]))

        recent = query_df("""
            SELECT r.created_at AS Дата, m.name AS Турнир, r.raw_value AS Результат, r.score AS Очки
            FROM results r JOIN meets m ON r.meet_id = m.id
            WHERE r.athlete_id = ?
            ORDER BY r.created_at DESC LIMIT 10
        """, (int(sel_r["id"]),))
        st.dataframe(recent, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Полный список спортсменов")
    st.dataframe(
        query_df("SELECT bib AS 'Номер', full_name AS 'ФИО', birth_year AS 'Год рожд.', category AS 'Разряд', CASE WHEN medical_ok=1 THEN 'Допущен' ELSE 'Нет' END AS 'Медопуск' FROM athletes ORDER BY bib"),
        use_container_width=True,
        hide_index=True,
    )

# ------------------------------------------------------------------------------
# ВКЛАДКА 4: ДИСЦИПЛИНЫ И АРЕНЫ
# ------------------------------------------------------------------------------
with tab_venues:
    v1, v2 = st.columns(2, gap="large")
    with v1:
        st.subheader("Спортивные дисциплины и нормативы")
        st.dataframe(
            query_df("SELECT id AS ID, title AS 'Дисциплина', unit AS 'Ед. изм.', norm AS 'Норматив', mode AS 'Режим оценки' FROM disciplines"),
            use_container_width=True,
            hide_index=True,
        )
    with v2:
        st.subheader("Спортивные объекты (арены)")
        st.dataframe(
            query_df("SELECT id AS ID, title AS 'Объект', location AS 'Адрес', seats AS 'Вместимость' FROM venues"),
            use_container_width=True,
            hide_index=True,
        )
