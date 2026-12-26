import os
import psycopg2

from dotenv import load_dotenv
from psycopg2 import OperationalError

load_dotenv()


def get_database_connection():
    try:
        connection = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            sslmode=os.getenv("DB_SSLMODE", "require")
        )
        return connection

    except OperationalError as error:
        print(f"Database connection failed: {error}")
        return None

def inspect_database():
    connection = get_database_connection()

    if connection is None:
        return

    try:
        cursor = connection.cursor()

        schema = "cde_capstone_project"

        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
              AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """, (schema,))

        tables = cursor.fetchall()

        for (table_name,) in tables:
            print(f"\nTABLE: {table_name.upper()}")
            print("-" * 50)

            cursor.execute("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = %s
                  AND table_name = %s
                ORDER BY ordinal_position;
            """, (schema, table_name))

            for column, data_type in cursor.fetchall():
                print(f"{column}: {data_type}")

        cursor.close()

    finally:
        connection.close()
        print("\nDatabase connection closed.")

if __name__ == "__main__":

    inspect_database()
