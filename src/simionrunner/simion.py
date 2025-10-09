import pathlib
import shutil
import subprocess
import threading
import sys
import logging
import signal

logger = logging.getLogger(__name__)

stop_event = threading.Event()

type SimionArgs = dict[str, float]


class SimionRun:
    def __init__(
        self,
        iob_file: pathlib.Path,
        work_dir: pathlib.Path | None = None,
        quality: int = 0,
        args: SimionArgs = {},
        simion_path: pathlib.Path | None = None,
    ):
        if simion_path is None:
            simion_path = find_simion()
        if work_dir is None:
            work_dir = pathlib.Path.cwd()

        self.simion_path = simion_path
        self.work_dir = work_dir
        self.quality = quality
        self.args = args
        self.iob_file = iob_file

    def run(self) -> int | None:
        cmd = self.prepare_command()
        logger.debug(f"Running command: {' '.join(cmd)}")
        process = subprocess.Popen(
            cmd,
            cwd=self.work_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        # Wait for the process to complete or for a stop event
        while process.poll() is None and not stop_event.wait(0.1):
            continue

        # Kill the process if a stop event was set
        if stop_event.is_set():
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
            return None

        # Check if process was successful
        if process.returncode != 0:
            logger.warning(f"Simion exited with code {process.returncode}")
            if process.stderr:
                logger.warning(f"Simion error output: {process.stderr.read()}")
            if process.stdout:
                logger.warning(f"Simion standard output: {process.stdout.read()}")
            return None

        # Check if there is any output
        if not process.stdout:
            logger.warning("No output from Simion")
            return None

        output = process.stdout.read()
        logger.debug(f"Simion output: {output}")
        return self.parse_output(output)

    def parse_output(self, output: str) -> int | None:
        for line in output.splitlines():
            if "Output:" in line:
                try:
                    return int(line.split("Output:")[1].strip())
                except ValueError:
                    logger.error(f"Failed to parse output line: {line}")
                    return None
        logger.error("No output line found in Simion output")
        return None

    def prepare_command(self) -> list[str]:
        cmd = [
            str(self.simion_path),
            "--nogui",
            "--noprompt",
            "fly",
            "--retain-trajectories=0",
            f"--trajectory-quality={self.quality}",
        ]
        for key, value in self.args.items():
            cmd += ["--adjustable", f"{key}={value}"]

        cmd += [str(self.iob_file)]

        return cmd


def find_simion() -> pathlib.Path:
    simion_path = shutil.which("simion")
    if simion_path:
        return pathlib.Path(simion_path)

    possible_paths = [
        pathlib.Path("C:/Program Files/SIMION-2024/simion.exe"),
    ]
    for path in possible_paths:
        if path.exists():
            return path

    logger.error(
        "Simion installation not found. Make sure it is installed and in your PATH. For more information read README.md"
    )
    sys.exit(1)


def handle_stop_signal(*_):
    logger.info("Received stop signal, terminating runs...")
    stop_event.set()


def install_signal_handlers():
    signal.signal(signal.SIGINT, handle_stop_signal)
    signal.signal(signal.SIGTERM, handle_stop_signal)
