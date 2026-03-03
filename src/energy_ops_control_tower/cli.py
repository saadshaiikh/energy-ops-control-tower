import argparse
import logging

from .logging import configure_logging


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Energy Operations Control Tower")
    sub = parser.add_subparsers(dest="command", required=True)

    run_all_parser = sub.add_parser("run-all")
    run_all_parser.add_argument(
        "--skip-ml",
        action="store_true",
        help="Skip anomaly detection and forecasting steps",
    )
    run_all_parser.add_argument(
        "--skip-visuals",
        action="store_true",
        help="Skip visualization/chart generation",
    )
    sub.add_parser("extract")
    sub.add_parser("load")
    sub.add_parser("build-marts")
    sub.add_parser("score-anomalies")
    sub.add_parser("forecast")
    sub.add_parser("visualize")
    sub.add_parser("export-report")

    args = parser.parse_args()

    logging.getLogger(__name__).info("Running command: %s", args.command)
    if args.command == "run-all":
        from .pipeline import run_all

        run_all(skip_ml=args.skip_ml, skip_visuals=args.skip_visuals)
    elif args.command == "extract":
        from .pipeline import extract

        extract()
    elif args.command == "load":
        from .pipeline import load

        load()
    elif args.command == "build-marts":
        from .pipeline import build_marts

        build_marts()
    elif args.command == "score-anomalies":
        from .pipeline import score_anomalies

        score_anomalies()
    elif args.command == "forecast":
        from .pipeline import forecast

        forecast()
    elif args.command == "visualize":
        from .pipeline import visualize

        visualize()
    elif args.command == "export-report":
        from .pipeline import export_report

        export_report()


if __name__ == "__main__":
    main()
