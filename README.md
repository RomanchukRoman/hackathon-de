# Telecom Data Platform

Учебный проект команды 19:

- Роман Романчук: организация, схема слоев и итоговое описание.
- Сергей Игуминов: файлы источников, сырые таблицы и первый запуск загрузки.
- Наталья Шитова: таблицы `dds`, загрузка в них, Docker и инструкция запуска.
- Анна Константинова: проверки качества, карантин и отчет `dds.dq_report`.
- Сергей Шевченко: витрины `cdm`, графики и их загрузка в том же DAG.
- Айдар Фархутдинов: предлагал схему слоев. 

Презентация: https://docs.google.com/presentation/d/1lOPr_FrZWkP3tMNYwAmn6f-bvUbZSLWjaezPeIBoRLk/edit

Мы берем данные о вышках связи за январь 2025, погоду Москвы и индекс Мосбиржи IMOEX, складываем их в базу и готовим таблицы для графиков.

Данные лежат в файлах `source1.csv`, `source2.csv` и `source3_raw.json` в папке `data/raw_files`. Загрузка кладет их в схему `raw` как есть. Дальше слой `dds` приводит их к нормальным таблицам: показатели вышек, погода, индекс по дням и календарь. Ошибочные строки попадают в `dds.dq_quarantine`, сводка по ним лежит в `dds.dq_report`. Слой `cdm` уже собран: часовая витрина с погодой и дневная витрина с индексом.

Все вышки считаем московскими. Погоду подставляем по времени. Индекс Мосбиржи подставляем по дате: как закрылся рынок в этот день.

Подробная схема таблиц: [DATA_ARCHITECTURE.md](DATA_ARCHITECTURE.md). Загрузку `raw`, `dds` и `cdm` запускает DAG `dags/load.py`.

## Локальное окружение

### Требования

- Docker Desktop 
- Свободные порты 8080 (Airflow) и 5433 (БД Postgres).

### Первый запуск

1. Клонировать репозиторий и перейти на ветку:
   ```
     git clone https://github.com/RomanchukRoman/hackathon-de.git
     cd hackathon-de
     git switch <нужная ветка>
   ```
2. Создать `.env` из образца:
   ```
     copy .env.example .env
   ```
3. Инициализировать Airflow (один раз):
   ```
     docker compose up airflow-init
   ```

     Дождаться `exited with code 0` и нажать Ctrl+C, если окно не закрылось.
4. Запустить сервисы:
   ```
     docker compose up -d
     docker compose ps
   ```

     Подождать 1–2 минуты, пока `airflow-apiserver` станет `healthy`.

### Доступ

| Что | Адрес / параметры |
|---|---|
| Airflow UI | http://localhost:8080, логин `airflow`, пароль `airflow` |
| БД хранилища | host `localhost`, порт `5433`, база `dwh`, пользователь `dwh`, пароль `dwh` |
| Подключение в Airflow | `hackathon_de_db` (создаётся автоматически) |

### Запуск загрузки

1. В Airflow UI найти DAG из `dags/load.py`, включить его и нажать Trigger.
2. Проверить результат в БД: `SELECT COUNT(*) FROM raw.<таблица>;`, затем `SELECT COUNT(*) FROM cdm.tower_kpi_hourly;` и `SELECT COUNT(*) FROM cdm.tower_kpi_daily;`.
3. Графики собираются отдельно: `python -m visualization.analysis`.

### Остановка и сброс

- Остановить: `docker compose down` (данные сохраняются).
- Удалить вместе с данными БД: `docker compose down -v`.
