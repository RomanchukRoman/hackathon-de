## Локальное окружение

### Требования
- Docker Desktop (Windows: с WSL2), доступно не менее 4 ГБ памяти.
- Свободные порты 8080 (Airflow) и 5433 (БД хранилища).

### Состав
- `airflow-apiserver`, `airflow-scheduler`, `airflow-dag-processor` — Airflow, LocalExecutor.
- `postgres` — служебная БД Airflow.
- `dwh-postgres` — БД хранилища (схемы `stg`, `dds`).

### Первый запуск
1. Клонировать репозиторий и перейти на ветку:
   ```
   git clone https://github.com/RomanchukRoman/hackathon-de.git
   cd hackathon-de
   git switch feature_new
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

### Запуск загрузки STG
1. В Airflow UI найти DAG из `dags/load.py`, включить его и нажать Trigger.
2. Проверить результат в БД: `SELECT COUNT(*) FROM stg.<таблица>;`.

### Остановка и сброс
- Остановить: `docker compose down` (данные сохраняются).
- Удалить вместе с данными БД: `docker compose down -v`.
