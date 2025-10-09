import argparse
import threading
import numpy as np
import numpy.ma as ma
import logging
import queue
import os
import signal

from simionrunner import simion
from simionrunner.data_store import DataStore
from simionrunner.simion import SimionArgs, SimionRun

logger = logging.getLogger(__name__)

stop_event = threading.Event()


class Runner:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.runs_queue: queue.Queue[tuple[tuple[int], SimionRun]] = queue.Queue()
        self.results_queue: queue.Queue[tuple[tuple[int], int | None]] = queue.Queue()

        self.simion_path = simion.find_simion()
        logger.info(f"Found Simion at: {self.simion_path}")

    def queue_up_runs(self, data: DataStore):
        for index in np.ndindex(data.params.shape[:-1][::-1]):
            index = index[::-1]
            params = dict(zip(data.names, data.params[index]))
            self.runs_queue.put(
                (
                    index,
                    SimionRun(self.args.iob, simion_path=self.simion_path, args=params),
                )
            )

    def run(self, callback=None):
        install_signal_handlers()

        threads = []
        for _ in range(self.args.threads or os.cpu_count() or 1):
            threads.append(threading.Thread(target=self.worker))
        for thread in threads:
            thread.start()
        while (
            any(thread.is_alive() for thread in threads) and not stop_event.is_set()
        ) or not self.results_queue.empty():
            if not self.results_queue.empty():
                index, result = self.results_queue.get()
                if callback:
                    callback(index, result)

        for thread in threads:
            thread.join()

    def worker(self):
        while not self.runs_queue.empty() and not stop_event.is_set():
            index, run = self.runs_queue.get()
            logger.debug(f"Starting run {index}")
            result = run.run()
            logger.debug(f"Run {index} completed with result: {result}")
            self.results_queue.put((index, result))


def handle_stop_signal(*_):
    logger.info("Received stop signal, terminating runs...")
    simion.stop_event.set()
    stop_event.set()


def install_signal_handlers():
    signal.signal(signal.SIGINT, handle_stop_signal)
    signal.signal(signal.SIGTERM, handle_stop_signal)
