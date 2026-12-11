# Назначение файла:
# Сопоставление телекоммуникационных показателей,
# погодных условий и индекса Московской биржи.
# Построение временных рядов и расчёт корреляций.
# Источники данных:
# cdm.tower_kpi_hourly и cdm.tower_kpi_daily.

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from visualization.database import load_data
from visualization.style import set_style, save_chart, COLORS


# Получаем дневные сетевые показатели и IMOEX
daily = load_data("""
    SELECT
        measured_date,
        AVG(avg_users_connected) AS users_connected,
        AVG(avg_download_speed) AS download_speed,
        AVG(avg_upload_speed) AS upload_speed,
        AVG(avg_latency) AS latency,
        AVG(congestion_rate) AS congestion_rate,
        MAX(moex_close_level) AS moex_close_level
    FROM cdm.tower_kpi_daily
    WHERE measurements_count = 24
    GROUP BY measured_date
    HAVING COUNT(DISTINCT tower_id) = 5
    ORDER BY measured_date
""")


# Получаем часовые показатели сети и погоды
hourly = load_data("""
    SELECT
        measured_date,
        measured_at,
        weather_observed_at,
        AVG(users_connected) AS users_connected,
        AVG(download_speed) AS download_speed,
        AVG(upload_speed) AS upload_speed,
        AVG(latency) AS latency,
        AVG(congestion::INTEGER) * 100 AS congestion_rate,
        AVG(temperature) AS temperature,
        AVG(humidity) AS humidity,
        AVG(wind_speed) AS wind_speed
    FROM cdm.tower_kpi_hourly
    GROUP BY
        measured_date,
        measured_at,
        weather_observed_at
    HAVING COUNT(DISTINCT tower_id) = 5
    ORDER BY measured_at
""")


# Преобразуем даты
daily["measured_date"] = pd.to_datetime(
    daily["measured_date"]
)

hourly["measured_date"] = pd.to_datetime(
    hourly["measured_date"]
)


# Оставляем только полные дни наблюдений
hourly = hourly[
    hourly["measured_date"].isin(daily["measured_date"])
].copy()


# Рассчитываем среднесуточную температуру
temperature = hourly.groupby("measured_date").agg(
    temperature=("temperature", "mean")
).reset_index()


# Объединяем дневные показатели с температурой
data = daily.merge(
    temperature,
    on="measured_date",
    how="left"
)


# Отдельно отбираем торговые даты IMOEX
moex = data.dropna(
    subset=["moex_close_level"]
).copy()


# Настраиваем общий стиль
set_style()


# Создаём холст формата 16:9
fig, axes = plt.subplots(
    3, 1,
    figsize=(16, 9),
    sharex=True
)


# ---------------------------------------------
# 1. Динамика температуры
# ---------------------------------------------

axes[0].plot(
    data["measured_date"],
    data["temperature"],
    color=COLORS[1],
    linewidth=2.5,
    marker="o",
    markersize=4
)

axes[0].axhline(
    0,
    color="#94A3B8",
    linewidth=1,
    linestyle="--"
)

axes[0].set_title(
    "Среднесуточная температура воздуха",
    loc="left",
    fontsize=15,
    pad=12
)

axes[0].set_ylabel("Температура, °C")


# ---------------------------------------------
# 2. Динамика задержки сети
# ---------------------------------------------

axes[1].plot(
    data["measured_date"],
    data["latency"],
    color=COLORS[0],
    linewidth=2.5,
    marker="o",
    markersize=4
)

axes[1].set_title(
    "Средняя задержка телекоммуникационной сети",
    loc="left",
    fontsize=15,
    pad=12
)

axes[1].set_ylabel("Средняя задержка")


# ---------------------------------------------
# 3. Динамика индекса IMOEX
# ---------------------------------------------

# Отображаем только существующие торговые даты
axes[2].plot(
    moex["measured_date"],
    moex["moex_close_level"],
    color=COLORS[2],
    linewidth=2.5,
    marker="o",
    markersize=5
)

axes[2].set_title(
    "Индекс Московской биржи (IMOEX)",
    loc="left",
    fontsize=15,
    pad=12
)

axes[2].set_ylabel("Пункты индекса")
axes[2].set_xlabel("Дата наблюдения")


# ---------------------------------------------
# 4. Общее оформление диаграмм
# ---------------------------------------------

for ax in axes:

    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", alpha=0.7)

    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)
    ax.margins(y=0.2)


# Общая календарная ось
axes[2].xaxis.set_major_locator(
    mdates.DayLocator(
        bymonthday=[1, 5, 10, 15, 20, 25, 30]
    )
)

axes[2].xaxis.set_major_formatter(
    mdates.DateFormatter("%d.%m")
)


# Общий заголовок
fig.text(
    0.05, 0.95,
    "Сеть и внешние источники данных",
    fontsize=26,
    fontweight="bold",
    color="#0F172A"
)

fig.text(
    0.05, 0.91,
    f"Январь 2025 | Telecom + Weather + IMOEX | "
    f"{len(data)} полных дней | "
    f"{len(moex)} торговых дат",
    fontsize=13,
    color="#64748B"
)


# Источники и ограничения
fig.text(
    0.05, 0.045,
    "Источники: cdm.tower_kpi_hourly, "
    "cdm.tower_kpi_daily",
    fontsize=10,
    color="#64748B"
)

fig.text(
    0.05, 0.025,
    "Погодные данные: Москва. "
    "Данные IMOEX: торговые дни.",
    fontsize=10,
    color="#64748B"
)


# Настраиваем отступы
fig.subplots_adjust(
    left=0.09,
    right=0.96,
    top=0.83,
    bottom=0.13,
    hspace=0.65
)


# ---------------------------------------------
# 5. Математическая часть
# ---------------------------------------------

network_columns = [
    "users_connected",
    "download_speed",
    "upload_speed",
    "latency",
    "congestion_rate"
]

weather_columns = [
    "temperature",
    "humidity",
    "wind_speed"
]


# Агрегируем данные по уникальным
# погодным наблюдениям
weather_data = hourly.groupby(
    "weather_observed_at"
)[network_columns + weather_columns].mean()


# Корреляции между погодой и сетью
weather_results = []

for network in network_columns:
    for weather in weather_columns:

        pair = weather_data[
            [network, weather]
        ].dropna()

        weather_results.append({
            "network_metric": network,
            "weather_metric": weather,
            "correlation": pair[network].corr(pair[weather]),
            "observations_count": len(pair)
        })

weather_correlations = pd.DataFrame(
    weather_results
)


# Корреляции между IMOEX и сетью
moex_results = []

for metric in network_columns:

    pair = moex[
        [metric, "moex_close_level"]
    ].dropna()

    moex_results.append({
        "network_metric": metric,
        "correlation": pair[metric].corr(
            pair["moex_close_level"]
        ),
        "observations_count": len(pair)
    })

moex_correlations = pd.DataFrame(moex_results)


# ---------------------------------------------
# 6. Вывод результатов
# ---------------------------------------------

print("\nДневные показатели:\n")
print(data.round(2).to_string(index=False))

print("\nКорреляции погоды и сети:\n")
print(
    weather_correlations.round(4)
    .to_string(index=False)
)

print("\nКорреляции IMOEX и сети:\n")
print(
    moex_correlations.round(4)
    .to_string(index=False)
)


# ---------------------------------------------
# 7. Сохранение результатов
# ---------------------------------------------

results_dir = Path(__file__).resolve().parents[1] / "results"
results_dir.mkdir(exist_ok=True)

data.to_csv(
    results_dir / "04_external_sources.csv",
    index=False
)

weather_correlations.to_csv(
    results_dir / "04_weather_correlations.csv",
    index=False
)

moex_correlations.to_csv(
    results_dir / "04_moex_correlations.csv",
    index=False
)


# Сохраняем и отображаем дашборд
save_chart(fig, "04_external_sources.png")