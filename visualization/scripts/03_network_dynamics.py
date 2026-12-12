# Назначение файла:
# Анализ динамики производительности сети.
# Отображение дневных показателей скорости скачивания
# и загрузки, расчёт скользящего среднего за три дня.
# Источник данных: cdm.tower_kpi_daily.

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from visualization.database import load_data
from visualization.style import set_style, save_chart, COLORS


# Получаем дневные показатели по всем вышкам
# Используем только полные сутки
daily = load_data("""
    SELECT
        measured_date,
        AVG(avg_download_speed) AS download_speed,
        AVG(avg_upload_speed) AS upload_speed
    FROM cdm.tower_kpi_daily
    WHERE measurements_count = 24
    GROUP BY measured_date
    HAVING COUNT(DISTINCT tower_id) = 5
    ORDER BY measured_date
""")


# Преобразуем и сортируем даты
daily["measured_date"] = pd.to_datetime(
    daily["measured_date"]
)

daily = daily.sort_values("measured_date")


# Рассчитываем скользящее среднее за три дня
daily["download_ma"] = (
    daily["download_speed"].rolling(3).mean()
)

daily["upload_ma"] = (
    daily["upload_speed"].rolling(3).mean()
)


# Настраиваем общий стиль
set_style()


# Создаём холст формата 16:9
fig, axes = plt.subplots(
    2, 1,
    figsize=(16, 9),
    sharex=True
)


# Показатели для визуализации
metrics = [
    (
        "download_speed",
        "download_ma",
        "Средняя скорость скачивания",
        COLORS[0]
    ),
    (
        "upload_speed",
        "upload_ma",
        "Средняя скорость загрузки",
        COLORS[1]
    )
]


# Построение временных рядов
for ax, (column, moving_avg, title, color) in zip(
    axes, metrics
):

    # Дневные значения
    ax.plot(
        daily["measured_date"],
        daily[column],
        color="#94A3B8",
        linewidth=1.5,
        marker="o",
        markersize=5,
        label="Дневные значения"
    )

    # Скользящее среднее
    ax.plot(
        daily["measured_date"],
        daily[moving_avg],
        color=color,
        linewidth=3,
        label="Скользящее среднее (3 дня)"
    )

    # Оформление диаграммы
    ax.set_title(
        title,
        loc="left",
        fontsize=16,
        fontweight="bold",
        pad=18
    )

    ax.set_ylabel("Средняя скорость")

    ax.legend(
        loc="upper right",
        frameon=False,
        ncol=2
    )

    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", alpha=0.7)
    ax.tick_params(axis="both", length=0)
    ax.set_axisbelow(True)
    ax.margins(y=0.3)


# Форматируем даты на горизонтальной оси
axes[1].xaxis.set_major_locator(
    mdates.DayLocator(
        bymonthday=[1, 5, 10, 15, 20, 25, 30]
    )
)

axes[1].xaxis.set_major_formatter(
    mdates.DateFormatter("%d.%m")
)

axes[1].set_xlabel("Дата наблюдения")


# Общий заголовок
fig.text(
    0.05, 0.95,
    "Динамика производительности сети",
    fontsize=26,
    fontweight="bold",
    color="#0F172A"
)


# Подзаголовок
fig.text(
    0.05, 0.91,
    f"Январь 2025 | 5 базовых станций | "
    f"{len(daily)} полных дней наблюдений",
    fontsize=13,
    color="#64748B"
)


# Источник данных
fig.text(
    0.05, 0.045,
    "Источник: cdm.tower_kpi_daily",
    fontsize=10,
    color="#64748B"
)

fig.text(
    0.05, 0.025,
    "31 января исключено из-за неполных суток.",
    fontsize=10,
    color="#64748B"
)


# Настраиваем отступы
fig.subplots_adjust(
    left=0.09,
    right=0.96,
    top=0.83,
    bottom=0.13,
    hspace=0.40
)


# Вывод результатов в терминал
print("\nДинамика производительности сети:\n")
print(daily.round(2).to_string(index=False))


# Сохраняем математические расчёты
results_dir = Path(__file__).resolve().parents[1] / "results"
results_dir.mkdir(exist_ok=True)

daily.to_csv(
    results_dir / "03_network_dynamics.csv",
    index=False
)


# Сохраняем и отображаем дашборд
save_chart(fig, "03_network_dynamics.png")