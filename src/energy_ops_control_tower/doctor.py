import socket

from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import OperationalError

from .config import mask_database_url, resolve_database_url, settings


def main() -> None:
    url = resolve_database_url(settings)
    masked = mask_database_url(url)
    parsed = make_url(url)
    host = parsed.host or ""
    port = parsed.port or 5432

    print(f"Effective DB URL: {masked}")

    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        has_v4 = any(info[0] == socket.AF_INET for info in infos)
        has_v6 = any(info[0] == socket.AF_INET6 for info in infos)
        print(f"Host resolution: IPv4={has_v4} IPv6={has_v6}")
    except socket.gaierror as exc:
        print(f"Host resolution: failed ({exc})")

    try:
        engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("DB auth/connect: OK")
    except OperationalError as exc:
        print(f"DB auth/connect: FAILED ({exc})")


if __name__ == "__main__":
    main()
