# Назначение файла:
# Формирование обзорного аналитического дашборда сети.
# Отображение ключевых KPI и сравнение базовых станций
# по скорости скачивания, загрузке, задержке и перегрузкам.
# Источник данных: cdm.tower_kpi_hourly.

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from visualization.database import load_data
from visualization.style import set_style, save_chart, COLORS


# Получаем данные из часовой витрины
hourly = load_data("""
    SELECT
        tower_id,
        download_speed,
        upload_speed,
        latency,
        congestion
    FROM cdm.tower_kpi_hourly
    ORDER BY tower_id
""")


# Рассчитываем общие показатели сети
towers_count = hourly["tower_id"].nunique()
measurements_count = len(hourly)

avg_download = hourly["download_speed"].mean()
avg_upload = hourly["upload_speed"].mean()
avg_latency = hourly["latency"].mean()
avg_congestion = hourly["congestion"].mean() * 100


# Рассчитываем показатели каждой вышки
performance = hourly.groupby("tower_id").agg(
    download_speed=("download_speed", "mean"),
    upload_speed=("upload_speed", "mean"),
    latency=("latency", "mean"),
    congestion_rate=("congestion", "mean")
).reset_index()

performance["congestion_rate"] *= 100


# Настраиваем общий стиль
set_style()


# Создаём холст формата 16:9
fig = plt.figure(figsize=(16, 9))

grid = fig.add_gridspec(
    3, 6,
    height_ratios=[0.95, 1.4, 1.4]
)

# Отдельная сетка для KPI-карточек
cards_grid = grid[0, :].subgridspec(
    1, 6,
    wspace=0.12
)


# Общий заголовок
fig.text(
    0.05, 0.95,
    "Общая характеристика сети",
    fontsize=26,
    fontweight="bold",
    color="#0F172A"
)

fig.text(
    0.05, 0.91,
    "Январь 2025 | Часовая аналитическая витрина",
    fontsize=13,
    color="#64748B"
)


# Карточки ключевых показателей
kpi_data = [
    (
        "Количество\nвышек",
        str(towers_count)
    ),
    (
        "Всего\nизмерений",
        f"{measurements_count:,}".replace(",", " ")
    ),
    (
        "Средняя скорость\nскачивания",
        f"{avg_download:.2f}"
    ),
    (
        "Средняя скорость\nзагрузки",
        f"{avg_upload:.2f}"
    ),
    (
        "Средняя\nзадержка",
        f"{avg_latency:.2f}"
    ),
    (
        "Доля\nперегрузок",
        f"{avg_congestion:.2f}%"
    )
]


# Создаём шесть одинаковых карточек
for i, (label, value) in enumerate(kpi_data):

    ax = fig.add_subplot(cards_grid[0, i])
    ax.axis("off")

    # Фон карточки
    card = FancyBboxPatch(
        (0.01, 0.02),
        0.98, 0.96,
        boxstyle="round,pad=0.01,rounding_size=0.04",
        transform=ax.transAxes,
        facecolor="#F1F5F9",
        edgecolor="none"
    )

    ax.add_patch(card)

    # Название показателя
    ax.text(
        0.08, 0.88,
        label,
        transform=ax.transAxes,
        fontsize=11,
        color="#64748B",
        va="top",
        linespacing=1.1
    )

    # Значение показателя
    ax.text(
        0.08, 0.12,
        value,
        transform=ax.transAxes,
        fontsize=25,
        fontweight="bold",
        color="#0F172A",
        va="bottom"
    )


# Создаём четыре диаграммы одинакового размера
axes = [
    fig.add_subplot(grid[1, 0:3]),
    fig.add_subplot(grid[1, 3:6]),
    fig.add_subplot(grid[2, 0:3]),
    fig.add_subplot(grid[2, 3:6])
]


# Показатели для визуализации
metrics = [
    ("download_speed", "Средняя скорость скачивания"),
    ("upload_speed", "Средняя скорость загрузки"),
    ("latency", "Средняя задержка сети"),
    ("congestion_rate", "Доля перегрузок, %")
]


# Построение сравнительных диаграмм
for ax, (column, title) in zip(axes, metrics):

    bars = ax.bar(
        performance["tower_id"].astype(str),
        performance[column],
        color=COLORS,
        width=0.55,
        zorder=3
    )

    # Числовые подписи над столбцами
    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=5,
        fontsize=11,
        fontweight="bold",
        color="#334155"
    )

    # Заголовок диаграммы
    ax.set_title(
        title,
        loc="left",
        fontsize=15,
        fontweight="bold",
        pad=14
    )

    # Оформление шкалы
    ax.set_ylim(
        0,
        max(performance[column].max() * 1.25, 1)
    )

    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", alpha=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)


# Общая подпись горизонтальной оси
fig.text(
    0.5, 0.065,
    "Идентификатор вышки",
    ha="center",
    fontsize=11,
    color="#64748B"
)


# Источник данных
fig.text(
    0.05, 0.025,
    "Источник: cdm.tower_kpi_hourly",
    fontsize=10,
    color="#64748B"
)


# Настраиваем отступы
fig.subplots_adjust(
    left=0.05,
    right=0.96,
    top=0.85,
    bottom=0.11,
    hspace=0.55,
    wspace=0.65
)


# Вывод результатов в терминал
print("\nОбщая характеристика сети:\n")

for label, value in kpi_data:
    print(f"{label.replace(chr(10), ' ')}: {value}")

print("\nПоказатели по вышкам:\n")
print(performance.round(2).to_string(index=False))


# Сохраняем результаты расчётов
results_dir = Path(__file__).resolve().parents[1] / "results"
results_dir.mkdir(exist_ok=True)

performance.to_csv(
    results_dir / "01_tower_performance.csv",
    index=False
)


# Сохраняем и отображаем дашборд
save_chart(fig, "01_tower_performance.png")