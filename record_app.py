import random
import sqlite3
from dataclasses import dataclass
from typing import List, Tuple
import pandas as pd
import streamlit as st


# ==============================================================================
# 1. МОДЕЛИ ПРЕДМЕТНОЙ ОБЛАСТИ (ЦСП «Рекорд»)
# ==============================================================================
@dataclass
class SportType:
    id_sport: int
    name: str
    unit: str
    base_norm: float
    eval_type: str  # 'МинВремя' или 'МаксРез'


@dataclass
class Stadium:
    id_stadium: int
    name: str
    address: str
    capacity: int


@dataclass
class Athlete:
    id_athlete: int
    code: int
    fio: str
    birth_year: int
    rank: str
    med_ok: bool


@dataclass
class EventItem:
    id_event: int
    title: str
    event_date: str
    id_sport: int
    sport_name: str
    unit: str
    base_norm: float
    eval_type: str
    stadium_name: str
    status: str


# ==============================================================================
# 2. СЛОЙ ДОСТУПА К БАЗЕ ДАННЫХ (SQLite 3, 3НФ, 1000 записей)
# ==============================================================================
class RecordDB:
    def __init__(self, db_path: str = "record_sport.db"):
        self.db_path = db_path
        self._init_db()

    def _conn(self):
        c = sqlite3.connect(self.db_path, check_same_thread=False)
        c.execute("PRAGMA foreign_keys = ON;")
        return c

    def _init_db(self):
        with self._conn() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS Виды_спорта (
                id_спорта INTEGER PRIMARY KEY AUTOINCREMENT,
                наименование VARCHAR(80) NOT NULL UNIQUE,
                ед_измерения VARCHAR(10) NOT NULL,
                базовый_норматив DECIMAL(8,2) NOT NULL CHECK (базовый_норматив > 0),
                тип_оценки VARCHAR(15) NOT NULL CHECK (тип_оценки IN ('МинВремя', 'МаксРез'))
            );
            CREATE TABLE IF NOT EXISTS Стадионы (
                id_стадиона INTEGER PRIMARY KEY AUTOINCREMENT,
                наименование VARCHAR(100) NOT NULL UNIQUE,
                адрес VARCHAR(150) NOT NULL,
                вместимость INTEGER NOT NULL CHECK (вместимость > 0)
            );
            CREATE TABLE IF NOT EXISTS Спортсмены (
                id_спортсмена INTEGER PRIMARY KEY AUTOINCREMENT,
                табельный_код INTEGER NOT NULL UNIQUE,
                фио VARCHAR(120) NOT NULL,
                год_рождения INTEGER NOT NULL CHECK (год_рождения >= 1950),
                разряд VARCHAR(20) NOT NULL,
                мед_допуск BOOLEAN NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS Мероприятия (
                id_мероприятия INTEGER PRIMARY KEY AUTOINCREMENT,
                название VARCHAR(120) NOT NULL,
                дата_проведения DATE NOT NULL,
                id_спорта INTEGER NOT NULL,
                id_стадиона INTEGER NOT NULL,
                статус_протокола VARCHAR(20) NOT NULL DEFAULT 'Открыт',
                FOREIGN KEY (id_спорта) REFERENCES Виды_спорта(id_спорта) ON DELETE RESTRICT,
                FOREIGN KEY (id_стадиона) REFERENCES Стадионы(id_стадиона) ON DELETE RESTRICT
            );
            CREATE TABLE IF NOT EXISTS Журнал_выступлений (
                id_выступления INTEGER PRIMARY KEY AUTOINCREMENT,
                id_мероприятия INTEGER NOT NULL,
                id_спортсмена INTEGER NOT NULL,
                результат DECIMAL(8,2) NOT NULL CHECK (результат > 0),
                очки DECIMAL(8,2) NOT NULL CHECK (очки > 0),
                место INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (id_мероприятия) REFERENCES Мероприятия(id_мероприятия) ON DELETE RESTRICT,
                FOREIGN KEY (id_спортсмена) REFERENCES Спортсмены(id_спортсмена) ON DELETE RESTRICT
            );
            """)

    def seed_data(self, target_records: int = 1000):
        with self._conn() as c:
            if c.execute("SELECT COUNT(*) FROM Виды_спорта").fetchone()[0] == 0:
                c.executescript("""
                INSERT INTO Виды_спорта (наименование, ед_измерения, базовый_норматив, тип_оценки) VALUES
                    ('Лёгкая атлетика (бег 100 м)', 'с', 11.20, 'МинВремя'),
                    ('Плавание (100 м вольный стиль)', 'с', 54.00, 'МинВремя'),
                    ('Тяжёлая атлетика (рывок)', 'кг', 120.00, 'МаксРез'),
                    ('Лёгкая атлетика (прыжки в длину)', 'м', 7.40, 'МаксРез');
                INSERT INTO Стадионы (наименование, адрес, вместимость) VALUES
                    ('Главный стадион «Рекорд»', 'г. Краснодар, ул. Спортивная, 1', 500),
                    ('Плавательный бассейн «Волна»', 'г. Краснодар, ул. Олимпийская, 12', 120),
                    ('Зал тяжёлой атлетики «Олимп»', 'г. Краснодар, ул. Спортивная, 3', 80);
                INSERT INTO Спортсмены (табельный_код, фио, год_рождения, разряд, мед_допуск) VALUES
                    (201, 'Волков Артём Сергеевич', 2005, 'КМС', 1),
                    (202, 'Соколова Анна Дмитриевна', 2006, 'I разряд', 1),
                    (203, 'Морозов Максим Игоревич', 2004, 'МС', 1),
                    (204, 'Лебедева Дарья Алексеевна', 2007, 'II разряд', 1),
                    (205, 'Новиков Егор Владимирович', 2005, 'I разряд', 1),
                    (206, 'Орлова Полина Андреевна', 2006, 'КМС', 1),
                    (207, 'Ковалёв Никита Романович', 2003, 'МС', 1),
                    (208, 'Белова Ксения Олеговна', 2007, 'II разряд', 1),
                    (209, 'Громов Денис Павлович', 2004, 'I разряд', 1),
                    (210, 'Зайцева Виктория Игоревна', 2005, 'КМС', 1);
                INSERT INTO Мероприятия (название, дата_проведения, id_спорта, id_стадиона) VALUES
                    ('Весеннее первенство ЦСП по бегу 100 м', '2026-05-18', 1, 1),
                    ('Открытый кубок по плаванию 100 м', '2026-05-22', 2, 2),
                    ('Городской турнир по тяжёлой атлетике', '2026-05-25', 3, 3),
                    ('Летний кубок по прыжкам в длину', '2026-06-14', 4, 1),
                    ('Осеннее первенство ЦСП по бегу 100 м', '2026-09-12', 1, 1);
                """)

            current_count = c.execute("SELECT COUNT(*) FROM Журнал_выступлений").fetchone()[0]
            if current_count < target_records:
                needed = target_records - current_count
                rng = random.Random(2026)
                events_meta = c.execute("""
                    SELECT m.id_мероприятия, v.базовый_норматив, v.тип_оценки
                    FROM Мероприятия m
                    JOIN Виды_спорта v ON m.id_спорта = v.id_спорта
                """).fetchall()
                athlete_ids = [r[0] for r in c.execute("SELECT id_спортсмена FROM Спортсмены").fetchall()]

                batch = []
                for _ in range(needed):
                    ev_id, base_norm, eval_type = rng.choice(events_meta)
                    ath_id = rng.choice(athlete_ids)
                    # Реалистичный разброс вокруг базового норматива (±12%)
                    res_val = round(base_norm * rng.uniform(0.88, 1.12), 2)
                    if res_val <= 0:
                        res_val = base_norm
                    pts = CompetitionController.calc_points(res_val, base_norm, eval_type)
                    batch.append((ev_id, ath_id, res_val, pts))

                c.executemany("""
                    INSERT INTO Журнал_выступлений (id_мероприятия, id_спортсмена, результат, очки)
                    VALUES (?, ?, ?, ?)
                """, batch)

                # Пересчитываем места для всех мероприятий
                for ev_id, _, _ in events_meta:
                    rows = c.execute("""
                        SELECT id_выступления FROM Журнал_выступлений
                        WHERE id_мероприятия = ?
                        ORDER BY очки DESC, id_выступления ASC
                    """, (ev_id,)).fetchall()
                    c.executemany(
                        "UPDATE Журнал_выступлений SET место = ? WHERE id_выступления = ?",
                        [(idx, r[0]) for idx, r in enumerate(rows, start=1)]
                    )

    def get_total_records(self) -> int:
        with self._conn() as c:
            return int(c.execute("SELECT COUNT(*) FROM Журнал_выступлений").fetchone()[0])

    def get_sports(self) -> List[SportType]:
        with self._conn() as c:
            rows = c.execute("SELECT id_спорта, наименование, ед_измерения, базовый_норматив, тип_оценки FROM Виды_спорта").fetchall()
            return [SportType(*r) for r in rows]

    def get_stadiums(self) -> List[Stadium]:
        with self._conn() as c:
            rows = c.execute("SELECT id_стадиона, наименование, адрес, вместимость FROM Стадионы").fetchall()
            return [Stadium(*r) for r in rows]

    def get_athletes(self) -> List[Athlete]:
        with self._conn() as c:
            rows = c.execute("SELECT id_спортсмена, табельный_код, фио, год_рождения, разряд, мед_допуск FROM Спортсмены ORDER BY табельный_код").fetchall()
            return [Athlete(r[0], r[1], r[2], r[3], r[4], bool(r[5])) for r in rows]

    def get_events(self) -> List[EventItem]:
        with self._conn() as c:
            rows = c.execute("""
                SELECT m.id_мероприятия, m.название, m.дата_проведения, m.id_спорта,
                       v.наименование, v.ед_измерения, v.базовый_норматив, v.тип_оценки,
                       s.наименование, m.статус_протокола
                FROM Мероприятия m
                JOIN Виды_спорта v ON m.id_спорта = v.id_спорта
                JOIN Стадионы s ON m.id_стадиона = s.id_стадиона
                ORDER BY m.id_мероприятия
            """).fetchall()
            return [EventItem(*r) for r in rows]

    def add_performance(self, id_event: int, id_athlete: int, result_val: float, points: float):
        with self._conn() as c:
            c.execute("""
                INSERT INTO Журнал_выступлений (id_мероприятия, id_спортсмена, результат, очки)
                VALUES (?, ?, ?, ?)
            """, (id_event, id_athlete, result_val, points))
            rows = c.execute("""
                SELECT id_выступления FROM Журнал_выступлений
                WHERE id_мероприятия = ? ORDER BY очки DESC, id_выступления ASC
            """, (id_event,)).fetchall()
            c.executemany(
                "UPDATE Журнал_выступлений SET место = ? WHERE id_выступления = ?",
                [(idx, r[0]) for idx, r in enumerate(rows, start=1)]
            )

    def get_event_protocol(self, id_event: int) -> List[Tuple]:
        with self._conn() as c:
            return c.execute("""
                SELECT j.место, s.табельный_код, s.фио, s.разряд,
                       j.результат || ' ' || v.ед_измерения,
                       j.очки,
                       v.базовый_норматив || ' ' || v.ед_измерения,
                       m.статус_протокола
                FROM Журнал_выступлений j
                JOIN Спортсмены s ON j.id_спортсмена = s.id_спортсмена
                JOIN Мероприятия m ON j.id_мероприятия = m.id_мероприятия
                JOIN Виды_спорта v ON m.id_спорта = v.id_спорта
                WHERE j.id_мероприятия = ?
                ORDER BY j.место ASC
            """, (id_event,)).fetchall()

    def get_overall_rating(self) -> List[Tuple]:
        with self._conn() as c:
            return c.execute("""
                SELECT s.табельный_код, s.фио, s.разряд,
                       COUNT(j.id_выступления) AS стартов,
                       ROUND(SUM(j.очки), 2) AS сумма_очков,
                       ROUND(AVG(j.очки), 2) AS средний_балл
                FROM Журнал_выступлений j
                JOIN Спортсмены s ON j.id_спортсмена = s.id_спортсмена
                GROUP BY s.id_спортсмена
                ORDER BY сумма_очков DESC
            """).fetchall()


# ==============================================================================
# 3. КОНТРОЛЛЕР БИЗНЕС-ЛОГИКИ
# ==============================================================================
class CompetitionController:
    def __init__(self, db: RecordDB):
        self.db = db

    @staticmethod
    def calc_points(result_val: float, base_norm: float, eval_type: str) -> float:
        if result_val <= 0:
            raise ValueError("Физический результат должен быть строго больше нуля.")
        if eval_type == "МинВремя":
            return round((base_norm / result_val) * 100.0, 2)
        return round((result_val / base_norm) * 100.0, 2)

    def register_performance(self, event: EventItem, athlete: Athlete, result_val: float) -> float:
        if not athlete.med_ok:
            raise ValueError("Спортсмен не имеет действующего медицинского допуска.")
        pts = self.calc_points(result_val, event.base_norm, event.eval_type)
        self.db.add_performance(event.id_event, athlete.id_athlete, result_val, pts)
        return pts


# ==============================================================================
# 4. УНИКАЛЬНЫЙ ТЁМНЫЙ СПОРТИВНЫЙ ИНТЕРФЕЙС (DARK NAVY + EMERALD ACCENT)
# ==============================================================================
st.set_page_config(
    page_title="RECORD SPORT | ЦСП «Рекорд»",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp { background-color: #0B1120; color: #F1F5F9; }
    section[data-testid="stSidebar"] { background-color: #111827; border-right: 1px solid #1E293B; }
    .hero-banner {
        background: linear-gradient(135deg, #064E3B 0%, #0F172A 100%);
        border: 1px solid #10B981;
        border-radius: 12px;
        padding: 20px 26px;
        margin-bottom: 22px;
    }
    .hero-title { font-size: 26px; font-weight: 800; color: #ECFDF5; margin: 0; letter-spacing: 0.5px; }
    .hero-sub { font-size: 14px; color: #A7F3D0; margin-top: 6px; }
    div[data-testid="stMetric"] {
        background-color: #1E293B;
        border: 1px solid #334155;
        border-left: 4px solid #10B981;
        padding: 14px 18px;
        border-radius: 10px;
    }
    div[data-testid="stMetricLabel"] { color: #94A3B8 !important; font-size: 13px !important; }
    div[data-testid="stMetricValue"] { color: #34D399 !important; font-weight: 700 !important; }
    .stButton > button[kind="primary"] {
        background-color: #10B981 !important;
        color: #064E3B !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 8px !important;
    }
    .stButton > button[kind="primary"]:hover { background-color: #34D399 !important; }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def init_system():
    db = RecordDB("record_sport.db")
    db.seed_data(target_records=1000)
    ctrl = CompetitionController(db)
    return db, ctrl

db, ctrl = init_system()
total_records = db.get_total_records()

with st.sidebar:
    st.markdown("## ⚡ RECORD SPORT")
    st.caption("Центр спортивной подготовки «Рекорд» (г. Краснодар)")
    st.divider()
    page = st.radio(
        "РАЗДЕЛЫ СИСТЕМЫ",
        [
            "⏱️ Журнал выступлений",
            "🏟️ База спортсменов и арен",
            "🏆 Протоколы и аналитика"
        ]
    )
    st.divider()
    st.metric("Записей в базе SQLite", f"{total_records:,}".replace(",", " "))
    st.info("Автоматический расчёт рейтинговых очков Pᵢ и ранжирование призовых мест в реальном времени.")

st.markdown("""
<div class="hero-banner">
    <div class="hero-title">⚡ АИС «РЕКОРД-СПОРТ» — СУДЕЙСКИЙ ПОРТАЛ</div>
    <div class="hero-sub">Центр спортивной подготовки «Рекорд» • Учёт соревнований, нормативов и спортивных достижений</div>
</div>
""", unsafe_allow_html=True)

if page == "⏱️ Журнал выступлений":
    events = db.get_events()
    athletes = db.get_athletes()

    event_map = {f"{e.title} ({e.event_date})": e for e in events}
    athlete_map = {f"[{a.code}] {a.fio} — {a.rank}": a for a in athletes}

    left_col, right_col = st.columns([1.15, 1.85], gap="large")

    with left_col:
        st.subheader("📝 Регистрация результата")
        sel_event_label = st.selectbox("Соревнование", list(event_map.keys()))
        sel_event = event_map[sel_event_label]

        st.caption(f"📍 Площадка: **{sel_event.stadium_name}** | Критерий: **{sel_event.eval_type}**")

        sel_athlete_label = st.selectbox("Спортсмен", list(athlete_map.keys()))
        sel_athlete = athlete_map[sel_athlete_label]

        default_val = round(sel_event.base_norm * 0.98, 2)
        res_val = st.number_input(
            f"Зафиксированный результат ({sel_event.unit})",
            min_value=0.01,
            value=default_val,
            step=0.05
        )

        m_a, m_b = st.columns(2)
        m_a.metric("Норматив", f"{sel_event.base_norm:.2f} {sel_event.unit}")
        preview_pts = ctrl.calc_points(res_val, sel_event.base_norm, sel_event.eval_type)
        m_b.metric("Очки Pᵢ", f"{preview_pts:.2f}")

        st.write("")
        if st.button("✔ Зафиксировать в протоколе", type="primary", use_container_width=True):
            try:
                pts = ctrl.register_performance(sel_event, sel_athlete, res_val)
                st.success(f"Запись добавлена! Начислено {pts:.2f} балл.")
                st.rerun()
            except Exception as e:
                st.error(f"Ошибка: {e}")

    with right_col:
        st.subheader(f"📋 Текущий протокол: {sel_event.title}")
        prot_rows = db.get_event_protocol(sel_event.id_event)
        df_prot = pd.DataFrame(
            prot_rows,
            columns=["Место", "Код", "ФИО спортсмена", "Разряд", "Результат", "Очки", "Норматив", "Статус"]
        )
        st.dataframe(df_prot, use_container_width=True, hide_index=True, height=380)

elif page == "🏟️ База спортсменов и арен":
    st.subheader("👥 Реестр спортсменов ЦСП «Рекорд»")
    athletes = db.get_athletes()
    df_ath = pd.DataFrame([
        {
            "Таб. код": a.code,
            "ФИО спортсмена": a.fio,
            "Год рождения": a.birth_year,
            "Спортивный разряд": a.rank,
            "Мед. допуск": "✅ Допущен" if a.med_ok else "❌ Нет допуска"
        } for a in athletes
    ])
    st.dataframe(df_ath, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.subheader("🏃 Виды спорта и нормативы")
        df_sp = pd.DataFrame([
            {
                "ID": s.id_sport,
                "Дисциплина": s.name,
                "Ед. изм.": s.unit,
                "Норматив": s.base_norm,
                "Модель расчёта": s.eval_type
            } for s in db.get_sports()
        ])
        st.dataframe(df_sp, use_container_width=True, hide_index=True)

    with c2:
        st.subheader("🏟️ Спортивные объекты (стадионы)")
        df_st = pd.DataFrame([
            {
                "ID": st_item.id_stadium,
                "Объект": st_item.name,
                "Адрес": st_item.address,
                "Вместимость": st_item.capacity
            } for st_item in db.get_stadiums()
        ])
        st.dataframe(df_st, use_container_width=True, hide_index=True)

elif page == "🏆 Протоколы и аналитика":
    rat_rows = db.get_overall_rating()
    df_rat = pd.DataFrame(
        rat_rows,
        columns=["Таб. код", "ФИО спортсмена", "Разряд", "Стартов", "Сумма очков", "Средний балл"]
    )

    k1, k2, k3 = st.columns(3)
    k1.metric("Всего стартов в базе", f"{int(df_rat['Стартов'].sum()):,}".replace(",", " "))
    k2.metric("Активных спортсменов", len(df_rat))
    k3.metric("Лидер рейтинга (очки)", f"{df_rat['Сумма очков'].max():,.2f}".replace(",", " "))

    st.write("")
    col_tbl, col_chart = st.columns([1.4, 1.0], gap="large")
    with col_tbl:
        st.subheader("🏅 Общий зачёт спортсменов")
        st.dataframe(df_rat, use_container_width=True, hide_index=True)
        csv_data = df_rat.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 Экспортировать протокол в CSV",
            data=csv_data,
            file_name="protokol_record_sport.csv",
            mime="text/csv"
        )

    with col_chart:
        st.subheader("📈 Диаграмма суммарных очков")
        chart_df = df_rat.set_index("ФИО спортсмена")[["Сумма очков"]]
        st.bar_chart(chart_df, color="#10B981")
