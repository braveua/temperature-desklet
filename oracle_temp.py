#!/home/brave/mycode/rss/.venv/bin/python 
"""
oracle_temp.py

Читает одно поле (температуру) из Oracle DB и выводит его в stdout.
Библиотека oracledb работает в режиме “Thin” (без необходимости
устанавливать Instant Client) либо в режиме “Thick”, когда клиент
библиотеки уже присутствует в системе.

Для простоты ниже используется режим **Thin** – достаточно установить
сам пакет `oracledb`. Если вы хотите работать в режиме Thick
(используя уже установленный Instant Client), раскомментируйте
соответствующую строку в секции «Настройки».
"""

import os
import sys
import json

# -------------------------------------------------
#                НАСТРОЙКИ
# -------------------------------------------------
# Учётные данные и параметры подключения
DB_USER       = "rasptemp"          # ← замените
DB_PASSWORD   = "rasptemp"      # ← замените
DB_HOST       = "filesrv"          # ← замените (IP или DNS)
DB_PORT       = 1521                 # обычно 1521
DB_SERVICE    = "freepdb1"       # SID/Service Name

# SQL‑запрос, который возвращает ровно одно значение (температуру)
SQL_QUERY = """
    SELECT temp, time
    FROM   temp
    ORDER BY ID DESC
    FETCH FIRST 1 ROW ONLY
"""   # ← при необходимости поправьте имя таблицы/колонки

# Если хотите использовать **режим Thick** (требует Instant Client),
# раскомментируйте строку ниже и убедитесь, что переменная
# LD_LIBRARY_PATH указывает на каталог с libclntsh.so
# os.environ["PATH"] = os.getenv("PATH") + os.pathsep + "/full/path/to/instantclient"

# -------------------------------------------------
#               ФУНКЦИЯ ПОЛУЧЕНИЯ ТЕМПЕРАТУРЫ
# -------------------------------------------------
def fetch_temperature() -> str:
    """
    Подключается к Oracle, выполняет запрос и возвращает температуру
    в виде строки. При любой ошибке возвращает строку «Error».
    """
    try:
        import oracledb
    except ImportError:
        sys.stderr.write("Error: библиотека oracledb не установлена. "
                         "Установите её: pip install oracledb\n")
        return "Error"

    # Режим Thin (по умолчанию) – не требует Instant Client
    # Если хотите принудительно использовать Thick, раскомментируйте:
    # oracledb.init_oracle_client(lib_dir="/full/path/to/instantclient")

    # Формируем строку подключения
    dsn = f"{DB_HOST}:{DB_PORT}/{DB_SERVICE}"

    try:
        # Открываем соединение
        connection = oracledb.connect(
            user=DB_USER,
            password=DB_PASSWORD,
            dsn=dsn,
        )

        cursor = connection.cursor()
        cursor.execute(SQL_QUERY)

        row = cursor.fetchone()
        if row is None:
            # Нет данных – выводим «—» (можно заменить на любое значение)
            return "—"

        # row[0] – первое (и единственное) поле результата
        return str(row[0]), row[1].strftime("%d.%m.%Y %H:%M")

    except oracledb.DatabaseError as exc:
        # Выводим короткое сообщение в stderr, а в stdout – «Error»
        error_obj, = exc.args
        sys.stderr.write(f"Error: {error_obj.message}\n")
        return "Error"

    finally:
        # Закрываем ресурсы, если они были созданы
        try:
            cursor.close()
        except Exception:
            pass
        try:
            connection.close()
        except Exception:
            pass


# -------------------------------------------------
#               Точка входа
# -------------------------------------------------
if __name__ == "__main__":
    # Печатаем результат в stdout – именно то, что будет считывать десклет
    temp, time = fetch_temperature()
    print(temp)