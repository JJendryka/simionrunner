import argparse
import logging
import pathlib
import coloredlogs  # type: ignore

from simionrunner import simion

logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="SimionRunner CLI")
    parser.add_argument(
        "-l",
        "--log",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Set log level",
    )
    parser.add_argument(
        "-d", "--debug", action="store_true", help="Set log level to DEBUG"
    )
    parser.add_argument(
        "-s",
        "--sweep",
        nargs=4,
        metavar=("PARAM", "START", "END", "STEP"),
        help="Sweep adjustable PARAM from START to END with STEP",
        type=(str, float, float, float),
        action="append",
    )
    parser.add_argument(
        "-v",
        "--value",
        nargs=2,
        metavar=("PARAM", "VALUE"),
        help="Set adjustable PARAM to constant VALUE",
        type=(str, float),
        action="append",
    )
    parser.add_argument(
        "iob", type=pathlib.Path, help=".iob file path", nargs="?", metavar="IOB"
    )
    parser.add_argument(
        "--plot_2d",
        action="store_true",
        help="Generate 2D plots. First swept parameter is used for X-axis",
    )
    parser.add_argument(
        "--plot_3d",
        action="store_true",
        help="Generate 3D plots. First swept parameter is used for X-axis and second for Y-axis",
    )
    return parser.parse_args()


def setup_logging(log_level):
    coloredlogs.install(level=log_level, fmt="%(levelname)s: %(message)s")


def main():
    args = parse_args()
    log_level = getattr(logging, args.log.upper(), logging.INFO)
    if args.debug:
        log_level = logging.DEBUG
    setup_logging(log_level)

    logger.info("SimionRunner started.")
    logger.debug("Debugging enabled.")

    simion_path = simion.find_simion()
    logger.info(f"Found Simion at: {simion_path}")


if __name__ == "__main__":
    main()
