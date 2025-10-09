import argparse
import logging
import pathlib
import sys
import coloredlogs  # type: ignore

from simionrunner.plotter import Plotter
from simionrunner.runner import Runner
from simionrunner.data_store import generate_data_store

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
        dest="sweeps",
        nargs=4,
        metavar=("PARAM", "START", "END", "STEP"),
        help="Sweep adjustable PARAM from START to END with STEP",
        action="append",
    )
    parser.add_argument(
        "-p",
        "--param",
        dest="params",
        nargs=2,
        metavar=("PARAM", "VALUE"),
        help="Set adjustable PARAM to constant VALUE",
        action="append",
    )
    parser.add_argument("output", type=pathlib.Path, help="Output folder path")

    parser.add_argument(
        "--iob", type=pathlib.Path, help=".iob file path", nargs="?", metavar="IOB"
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
    parser.add_argument(
        "-n",
        "--threads",
        type=int,
        help="Number of threads to use for running simulations. Defaults to the number of CPU cores",
    )
    args = parser.parse_args()

    for sweep in args.sweeps or []:
        try:
            sweep[1] = float(sweep[1])
            sweep[2] = float(sweep[2])
            sweep[3] = float(sweep[3])
        except ValueError:
            logger.error("Sweep START, END, and STEP must be numbers")
            sys.exit(1)

    for param in args.params or []:
        try:
            param[1] = float(param[1])
        except ValueError:
            logger.error("Parameter VALUE must be a number")
            sys.exit(1)

    if args.iob is None:
        args.iob = find_iob()

    return args


def find_iob() -> pathlib.Path:
    current_dir = pathlib.Path.cwd()
    for file in current_dir.iterdir():
        if file.suffix == ".iob":
            return file
    logger.error("No .iob file found in the current directory and none was provided.")
    sys.exit(1)


def setup_logging(log_level):
    for l in ("findfont", "matplotlib"):
        logging.getLogger(l).setLevel(logging.CRITICAL)
    coloredlogs.install(level=log_level, fmt="%(levelname)s: %(message)s")


def main():
    args = parse_args()
    log_level = getattr(logging, args.log.upper(), logging.INFO)
    if args.debug:
        log_level = logging.DEBUG
    setup_logging(log_level)

    logger.info("SimionRunner started.")
    logger.debug("Debugging enabled.")

    data_store = generate_data_store(args)

    plotter = None
    if args.plot_2d and len(data_store.sweeps) > 0:
        plotter = Plotter(args, data_store)
    if args.plot_3d and len(data_store.sweeps) > 1:
        plotter = Plotter(args, data_store, is_3d=True)

    runner = Runner(args)
    runner.queue_up_runs(data_store)

    def update(index, result):
        data_store.update(index, result)
        if plotter is not None:
            plotter.update()

    runner.run(callback=update)

    data_store.save(args.output)


if __name__ == "__main__":
    main()
