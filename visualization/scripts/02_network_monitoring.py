# Назначение файла:
# Формирование аналитического дашборда мониторинга сети.
# Анализ почасовой нагрузки, ежедневных перегрузок
# и общего количества измерений с перегрузкой по вышкам.
# Источники данных:
# cdm.tower_kpi_hourly и cdm.tower_kpi_daily.

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from visualization.database import load_data
from visualization.style import set_style, save_chart, COLORS


# Получаем данные из дневной витрины
daily = load_data("""
    SELECT
        tower_id,
        measured_date,
        congestion_count,
        measurements_count
    FROM cdm.tower_kpi_daily
    ORDER BY measured_date, tower_id
""")

daily["measured_date"] = pd.to_datetime(
    daily["measured_date"]
)


# Рассчитываем общее количество перегрузок
# каждой вышки за весь исследуемый месяц
monthly_congestion = daily.groupby(
    "tower_id"
).agg(
    congestion_count=("congestion_count", "sum"),
    measurements_count=("measurements_count", "sum")
).reset_index()


# Рассчитываем процент измерений с перегрузкой
monthly_congestion["congestion_rate"] = (
    monthly_congestion["congestion_count"]
    / monthly_congestion["measurements_count"]
    * 100
)


# Определяем наиболее перегруженную вышку
max_congestion = monthly_congestion[
    "congestion_count"
].max()

worst_towers = monthly_congestion.loc[
    monthly_congestion["congestion_count"] == max_congestion,
    "tower_id"
].tolist()

worst_towers_text = ", ".join(
    str(tower) for tower in worst_towers
)

total_congestion = monthly_congestion[
    "congestion_count"
].sum()


# Отбираем полные сутки
full_daily = daily[
    daily["measurements_count"] == 24
].copy()


# Определяем даты с данными всех пяти вышек
complete_dates = full_daily.groupby("measured_date")[
    "tower_id"
].nunique()

complete_dates = complete_dates[
    complete_dates == 5
].index

full_daily = full_daily[
    full_daily["measured_date"].isin(complete_dates)
].copy()


# Получаем данные из часовой витрины
hourly = load_data("""
    SELECT
        tower_id,
        measured_date,
        EXTRACT(HOUR FROM measured_at)::INTEGER AS hour,
        users_connected
    FROM cdm.tower_kpi_hourly
    ORDER BY measured_at, tower_id
""")

hourly["measured_date"] = pd.to_datetime(
    hourly["measured_date"]
)


# Используем только полные дни наблюдений
hourly = hourly[
    hourly["measured_date"].isin(complete_dates)
]


# Рассчитываем среднее количество пользователей
# на одну вышку для каждого часа суток
hourly_load = hourly.groupby("hour").agg(
    avg_users_connected=("users_connected", "mean")
).reset_index()


# Подготавливаем данные для тепловой карты
heatmap_data = full_daily.pivot(
    index="tower_id",
    columns="measured_date",
    values="congestion_count"
)

heatmap_data = heatmap_data.sort_index(axis=1)


# Настраиваем общий стиль
set_style()


# Создаём холст формата 16:9
fig = plt.figure(figsize=(16, 9))


# Создаём области для диаграмм
ax1 = fig.add_axes([0.09, 0.59, 0.85, 0.23])
ax2 = fig.add_axes([0.09, 0.24, 0.65, 0.24])
ax3 = fig.add_axes([0.78, 0.24, 0.16, 0.24])

# Область для цветовой шкалы тепловой карты
cbar_ax = fig.add_axes([0.09, 0.125, 0.65, 0.018])


# ---------------------------------------------
# 1. Почасовая нагрузка
# ---------------------------------------------

ax1.bar(
    hourly_load["hour"],
    hourly_load["avg_users_connected"],
    color=COLORS[0],
    width=0.72,
    zorder=3
)


# Средняя нагрузка за исследуемый период
ax1.axhline(
    hourly["users_connected"].mean(),
    color="#64748B",
    linestyle="--",
    linewidth=1.5,
    label="Среднее за период",
    zorder=4
)


# Оформление диаграммы
ax1.set_title(
    "Среднее количество пользователей по часам суток",
    loc="left",
    fontsize=16,
    fontweight="bold",
    pad=15
)

ax1.set_ylabel("Пользователи на одну вышку")
ax1.set_xlabel("Час суток")

ax1.set_xticks(range(24))

ax1.set_xticklabels(
    [f"{hour:02d}:00" for hour in range(24)],
    fontsize=9
)

ax1.set_ylim(
    0,
    hourly_load["avg_users_connected"].max() * 1.3
)

ax1.legend(
    loc="upper right",
    frameon=False
)

ax1.grid(axis="x", visible=False)
ax1.set_axisbelow(True)
ax1.tick_params(axis="both", length=0)


# ---------------------------------------------
# 2. Тепловая карта ежедневных перегрузок
# ---------------------------------------------

heatmap_max = int(heatmap_data.max().max())

sns.heatmap(
    heatmap_data,
    cmap="YlOrRd",
    annot=True,
    fmt=".0f",
    vmin=0,
    vmax=max(heatmap_max, 1),
    linewidths=1,
    linecolor="white",
    xticklabels=heatmap_data.columns.strftime("%d"),
    annot_kws={
        "fontsize": 9
    },
    cbar_ax=cbar_ax,
    cbar_kws={
        "orientation": "horizontal",
        "label": "Количество измерений с перегрузкой",
        "ticks": list(range(heatmap_max + 1))
    },
    ax=ax2
)


# Оформление тепловой карты
ax2.set_title(
    "Перегрузки по вышкам и дням",
    loc="left",
    fontsize=16,
    fontweight="bold",
    pad=15
)

ax2.set_xlabel("День января")
ax2.set_ylabel("Идентификатор вышки")

ax2.tick_params(
    axis="both",
    length=0,
    labelsize=10
)

plt.setp(
    ax2.get_xticklabels(),
    rotation=0
)

plt.setp(
    ax2.get_yticklabels(),
    rotation=0
)


# ---------------------------------------------
# 3. Общее количество перегрузок по вышкам
# ---------------------------------------------

# Располагаем вышки в том же порядке,
# что и на тепловой карте
monthly_totals = monthly_congestion.set_index(
    "tower_id"
).reindex(heatmap_data.index)


# Наиболее перегруженные вышки выделяем красным
bar_colors = [
    "#DC2626" if tower in worst_towers else "#94A3B8"
    for tower in monthly_totals.index
]


# Позиции столбцов совпадают со строками тепловой карты
positions = [
    i + 0.5 for i in range(len(monthly_totals))
]

bars = ax3.barh(
    positions,
    monthly_totals["congestion_count"],
    color=bar_colors,
    height=0.65,
    zorder=3
)


# Подписываем количество перегрузок
ax3.bar_label(
    bars,
    fmt="%.0f",
    padding=5,
    fontsize=12,
    fontweight="bold",
    color="#334155"
)


# Оформление итоговой диаграммы
ax3.set_title(
    "Итого за месяц",
    loc="left",
    fontsize=15,
    fontweight="bold",
    pad=15
)

ax3.set_xlim(
    0,
    max(max_congestion * 1.3, 1)
)

# Выравниваем столбцы со строками тепловой карты
ax3.set_ylim(ax2.get_ylim())

ax3.set_yticks([])
ax3.set_xticks([])
ax3.grid(False)


# ---------------------------------------------
# 4. Общий заголовок и информация
# ---------------------------------------------

fig.text(
    0.05, 0.95,
    "Мониторинг нагрузки и перегрузок сети",
    fontsize=26,
    fontweight="bold",
    color="#0F172A"
)

fig.text(
    0.05, 0.91,
    f"Январь 2025 | 5 базовых станций | "
    f"{int(total_congestion)} измерений с перегрузкой",
    fontsize=13,
    color="#64748B"
)


# Выделяем наиболее перегруженную станцию
fig.text(
    0.78, 0.17,
    "Максимум за месяц",
    fontsize=11,
    color="#64748B"
)

fig.text(
    0.78, 0.125,
    f"Вышка: {worst_towers_text}",
    fontsize=16,
    fontweight="bold",
    color="#DC2626"
)

fig.text(
    0.78, 0.09,
    f"{int(max_congestion)} измерений",
    fontsize=12,
    color="#334155"
)


# Источники данных
fig.text(
    0.05, 0.045,
    "Источники: cdm.tower_kpi_hourly, "
    "cdm.tower_kpi_daily",
    fontsize=10,
    color="#64748B"
)

fig.text(
    0.05, 0.025,
    "Почасовая нагрузка и тепловая карта: 1–30 января. "
    "Итоги за месяц включают доступные данные 31 января.",
    fontsize=10,
    color="#64748B"
)


# ---------------------------------------------
# 5. Вывод результатов
# ---------------------------------------------

print("\nСредняя нагрузка по часам суток:\n")
print(hourly_load.round(2).to_string(index=False))

print("\nКоличество измерений с перегрузкой по дням:\n")
print(heatmap_data.to_string())

print("\nПерегрузки по вышкам за месяц:\n")
print(monthly_congestion.round(2).to_string(index=False))

print(
    f"\nОбщее количество измерений "
    f"с перегрузкой: {int(total_congestion)}"
)

print(
    f"Наибольшее количество перегрузок — "
    f"вышка: {worst_towers_text}"
)

print(f"Количество: {int(max_congestion)}")


# ---------------------------------------------
# 6. Сохранение результатов
# ---------------------------------------------

results_dir = Path(__file__).resolve().parents[1] / "results"
results_dir.mkdir(exist_ok=True)

hourly_load.to_csv(
    results_dir / "02_hourly_load.csv",
    index=False
)

heatmap_data.to_csv(
    results_dir / "02_daily_congestion.csv"
)

monthly_congestion.to_csv(
    results_dir / "02_monthly_congestion.csv",
    index=False
)


# Сохраняем и отображаем дашборд
save_chart(fig, "02_network_monitoring.png")