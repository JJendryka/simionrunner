import pathlib
import shutil
import subprocess
import threading
import sys
import logging

logger = logging.getLogger(__name__)

stop_event = threading.Event()

type SimionArgs = dict[str, float]


class SimionRun:
    def __init__(
        self,
        work_dir: pathlib.Path,
        quality: int = 0,
        args: SimionArgs = {},
        simion_path: pathlib.Path | None = None,
    ):
        if simion_path is None:
            simion_path = find_simion()
        self.simion_path = simion_path
        self.work_dir = work_dir
        self.quality = quality
        self.args = args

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
        while process.poll() is None and not stop_event.wait(0.1):
            continue

        if process.returncode != 0:
            logger.warning(f"Simion exited with code {process.returncode}")
            if process.stderr:
                logger.warning(f"Simion error output: {process.stderr.read()}")
            return None

        if process.stdout:
            output = process.stdout.read()
            logger.debug(f"Simion output: {output}")
            return self.parse_output(output)

        logger.warning("No output from Simion")
        return None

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
            f"--quality={self.quality}",
        ]
        for key, value in self.args.items():
            cmd += ["--adjustable", f"{key}={value}"]
        return cmd


def find_simion() -> pathlib.Path:
    simion_path = shutil.which("simion")
    if simion_path:
        return pathlib.Path(simion_path)

    possible_paths = [
        pathlib.Path("C:/Program Files (x86)/SIMION-2024/simion.exe"),
    ]
    for path in possible_paths:
        if path.exists():
            return path

    logger.error(
        "Simion installation not found. Make sure it is installed and in your PATH. For more information read README.md"
    )
    sys.exit(1)
