import argparse
import logging

from .logging import configure_logging
from .pipeline import (
    build_marts,
    export_report,
    forecast,
    load,
    run_all,
    score_anomalies,
    extract,
)


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Energy Operations Control Tower")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("run-all")
    sub.add_parser("extract")
    sub.add_parser("load")
    sub.add_parser("build-marts")
    sub.add_parser("score-anomalies")
    sub.add_parser("forecast")
    sub.add_parser("export-report")

    args = parser.parse_args()

    logging.getLogger(__name__).info("Running command: %s", args.command)
    if args.command == "run-all":
        run_all()
    elif args.command == "extract":
        extract()
    elif args.command == "load":
        load()
    elif args.command == "build-marts":
        build_marts()
    elif args.command == "score-anomalies":
        score_anomalies()
    elif args.command == "forecast":
        forecast()
    elif args.command == "export-report":
        export_report()


if __name__ == "__main__":
    main()
