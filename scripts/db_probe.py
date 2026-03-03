import sys

import psycopg2


def main() -> int:
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=5433,
            user="energy",
            password="energy",
            dbname="energy_ops",
            sslmode="disable",
        )
        conn.close()
        print("db_probe: SUCCESS")
        return 0
    except Exception as exc:
        print(f"db_probe: FAILED ({exc})")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
