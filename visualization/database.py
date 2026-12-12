# Назначение файла:
# Подключение к PostgreSQL и получение данных
# из аналитических витрин для построения графиков.

import os
import pandas as pd
from sqlalchemy import create_engine


# Подключение к локальному PostgreSQL
def load_data(query):
    engine = create_engine(
        os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://dwh:dwh@localhost:5433/dwh"
        )
    )

    try:
        return pd.read_sql(query, engine)
    finally:
        engine.dispose()