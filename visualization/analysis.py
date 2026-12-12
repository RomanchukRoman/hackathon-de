# Назначение файла:
# Автоматический последовательный запуск
# всех аналитических визуализаций проекта.
# Сохранение дашбордов и результатов расчётов.

import os
import sys
import subprocess
from pathlib import Path


# Корневая папка проекта
PROJECT_DIR = Path(__file__).resolve().parent.parent


# Список аналитических скриптов
scripts = [
    "01_tower_performance",
    "02_network_monitoring",
    "03_network_dynamics",
    "04_external_sources"
]


# Автоматический запуск визуализаций
def main():

    print("=" * 60)
    print("ЗАПУСК АНАЛИТИЧЕСКОГО БЛОКА TELECOM DATA")
    print("=" * 60)

    # Отключаем открытие окон графиков
    env = os.environ.copy()
    env["SHOW_CHARTS"] = "0"
    env["MPLBACKEND"] = "Agg"

    # Последовательно запускаем каждый скрипт
    for i, script in enumerate(scripts, start=1):

        print(f"\n[{i}/{len(scripts)}] Запуск {script}", flush=True)

        subprocess.run(
            [
                sys.executable,
                "-m",
                f"visualization.scripts.{script}"
            ],
            cwd=PROJECT_DIR,
            env=env,
            check=True
        )

        print(f"\n{script}: успешно выполнен")

    print("\n" + "=" * 60)
    print("ВСЕ ВИЗУАЛИЗАЦИИ УСПЕШНО СОЗДАНЫ")
    print("=" * 60)

    print("\nГрафики: visualization/charts/")
    print("Результаты расчётов: visualization/results/")


if __name__ == "__main__":
    main()