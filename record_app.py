import sqlite3
from dataclasses import dataclass
from typing import List, Optional, Tuple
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
# 2. СЛОЙ ДОСТУПА К БАЗЕ ДАННЫХ (SQLite 3, 3НФ)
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

    def seed_data(self):
        with self._conn() as c:
            if c.execute("SELECT COUNT(*) FROM Виды_спорта").fetchone()[0] > 0:
                return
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
                (205, 'Новиков Егор Владимирович', 2005, 'I разряд', 1);
            INSERT INTO Мероприятия (название, дата_проведения, id_спорта, id_стадиона) VALUES
                ('Весеннее первенство ЦСП по бегу 100 м', '2026-05-18', 1, 1),
                ('Открытый кубок по плаванию 100 м', '2026-05-22', 2, 2),
                ('Городской турнир по тяжёлой атлетике', '2026-05-25', 3, 3);
            INSERT INTO Журнал_выступлений (id_мероприятия, id_спортсмена, результат, очки, место) VALUES
                (1, 1, 11.05, 101.36, 1),
                (1, 3, 11.18, 100.18, 2),
                (1, 5, 11.45, 97.82, 3),
                (1, 2, 11.80, 94.92, 4),
                (2, 4, 55.20, 97.83, 1);
            """)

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
            # Пересчёт мест в рамках мероприятия по убыванию очков
            rows = c.execute("""
                SELECT id_выступления FROM Журнал_выступлений
                WHERE id_мероприятия = ? ORDER BY очки DESC, id_выступления ASC
            """, (id_event,)).fetchall()
            for idx, (perf_id,) in enumerate(rows, start=1):
                c.execute("UPDATE Журнал_выступлений SET место = ? WHERE id_выступления = ?", (idx, perf_id))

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
# 4. ВЕБ-ИНТЕРФЕЙС STREAMLIT
# ==============================================================================
st.set_page_config(
    page_title="АИС «Рекорд-Спорт» — ЦСП «Рекорд»",
    page_icon="🏆",
    layout="wide"
)

@st.cache_resource
def init_system():
    db = RecordDB("record_sport.db")
    db.seed_data()
    ctrl = CompetitionController(db)
    return db, ctrl

db, ctrl = init_system()

st.title("🏆 АИС «Рекорд-Спорт» — ЦСП «Рекорд» (г. Краснодар)")
st.caption("Учёт спортивных мероприятий, ведение справочников НСИ и автоматический расчёт результатов выступлений")

tab_journal, tab_refs, tab_reports = st.tabs([
    "📋 Журнал учёта выступлений",
    "🗂️ Справочники (Спортсмены, Виды спорта, Стадионы)",
    "📊 Итоговые протоколы и справки"
])

with tab_journal:
    st.subheader("Фиксация нового результата выступления")

    events = db.get_events()
    athletes = db.get_athletes()

    event_map = {f"{e.title} ({e.event_date} — {e.stadium_name})": e for e in events}
    athlete_map = {f"{a.code} — {a.fio} ({a.rank})": a for a in athletes}

    col1, col2, col3 = st.columns([2.2, 2.0, 1.0])
    with col1:
        sel_event_label = st.selectbox("Спортивное мероприятие", list(event_map.keys()))
        sel_event = event_map[sel_event_label]
    with col2:
        sel_athlete_label = st.selectbox("Допущенный спортсмен", list(athlete_map.keys()))
        sel_athlete = athlete_map[sel_athlete_label]
    with col3:
        st.text_input("Единица изм.", value=f"{sel_event.unit} ({sel_event.eval_type})", disabled=True)

    col4, col5, col6, col7 = st.columns([1.2, 1.0, 1.2, 1.3])
    with col4:
        default_val = round(sel_event.base_norm * 0.98, 2)
        res_val = st.number_input(f"Физический результат ({sel_event.unit})", min_value=0.01, value=default_val, step=0.05)
    with col5:
        st.metric("Базовый норматив", f"{sel_event.base_norm:.2f} {sel_event.unit}")
    with col6:
        preview_pts = ctrl.calc_points(res_val, sel_event.base_norm, sel_event.eval_type)
        st.metric("Рейтинговые очки (авто)", f"{preview_pts:.2f} балл.")
    with col7:
        st.write("")
        st.write("")
        if st.button("➕ Записать в журнал", type="primary", use_container_width=True):
            try:
                pts = ctrl.register_performance(sel_event, sel_athlete, res_val)
                st.success(f"Результат сохранён! Начислено {pts:.2f} баллов, таблица мест пересчитана.")
            except Exception as e:
                st.error(f"Ошибка валидации: {e}")

    st.divider()
    st.subheader(f"Текущий протокол выступлений: {sel_event.title}")
    prot_rows = db.get_event_protocol(sel_event.id_event)
    df_prot = pd.DataFrame(
        prot_rows,
        columns=["Место", "Таб. код", "ФИО спортсмена", "Разряд", "Результат", "Очки", "Норматив", "Статус"]
    )
    st.dataframe(df_prot, use_container_width=True, hide_index=True)

with tab_refs:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Список видов спорта")
        df_sp = pd.DataFrame([
            {
                "ID": s.id_sport,
                "Вид спорта / дисциплина": s.name,
                "Ед. изм.": s.unit,
                "Базовый норматив": s.base_norm,
                "Критерий оценки": s.eval_type
            } for s in db.get_sports()
        ])
        st.dataframe(df_sp, use_container_width=True, hide_index=True)

        st.subheader("Список стадионов")
        df_st = pd.DataFrame([
            {
                "ID": st_item.id_stadium,
                "Наименование стадиона": st_item.name,
                "Адрес": st_item.address,
                "Вместимость, чел.": st_item.capacity
            } for st_item in db.get_stadiums()
        ])
        st.dataframe(df_st, use_container_width=True, hide_index=True)

    with c2:
        st.subheader("Список спортсменов")
        df_ath = pd.DataFrame([
            {
                "Код": a.code,
                "ФИО спортсмена": a.fio,
                "Год рожд.": a.birth_year,
                "Разряд": a.rank,
                "Медопуск": "Допущен" if a.med_ok else "Нет"
            } for a in athletes
        ])
        st.dataframe(df_ath, use_container_width=True, hide_index=True)

with tab_reports:
    st.subheader("Сводный рейтинг спортсменов ЦСП «Рекорд»")
    rat_rows = db.get_overall_rating()
    df_rat = pd.DataFrame(
        rat_rows,
        columns=["Таб. код", "ФИО спортсмена", "Разряд", "Кол-во стартов", "Сумма очков", "Средний балл"]
    )
    st.dataframe(df_rat, use_container_width=True, hide_index=True)

    m1, m2, m3 = st.columns(3)
    m1.metric("Всего выступлений в БД", int(df_rat["Кол-во стартов"].sum()))
    m2.metric("Участников в рейтинге", len(df_rat))
    m3.metric("Лучший суммарный балл", f"{df_rat['Сумма очков'].max():.2f}")

    csv_data = df_rat.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 Скачать сводный протокол (CSV для Excel)",
        data=csv_data,
        file_name="protokol_record_sport.csv",
        mime="text/csv"
    )
