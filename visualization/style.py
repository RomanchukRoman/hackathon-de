# Назначение файла:
# Настройка единого стиля визуализации,
# цветовой палитры, отображения и сохранения графиков.

import os
from pathlib import Path

import seaborn as sns
import matplotlib.pyplot as plt


# Цветовая палитра проекта
COLORS = [
    "#2563EB",
    "#0D9488",
    "#F59E0B",
    "#8B5CF6",
    "#64748B"
]


# Папка для сохранения графиков
CHARTS_DIR = Path(__file__).resolve().parent / "charts"


# Общий стиль оформления
def set_style():
    sns.set_theme(
        style="whitegrid",
        palette=COLORS,
        font="DejaVu Sans"
    )

    plt.rcParams.update({
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.titleweight": "bold",
        "axes.titlesize": 16,
        "axes.labelsize": 11,
        "axes.labelcolor": "#334155",
        "text.color": "#0F172A",
        "xtick.color": "#64748B",
        "ytick.color": "#64748B",
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.7
    })


# Сохранение и отображение графика
def save_chart(fig, filename, show=True):

    CHARTS_DIR.mkdir(exist_ok=True)

    fig.savefig(
        CHARTS_DIR / filename,
        dpi=300,
        bbox_inches="tight"
    )

    # При автоматическом запуске не открываем окно
    if show and os.getenv("SHOW_CHARTS", "1") == "1":
        plt.show()

    plt.close(fig)