import argparse
import numpy as np
import numpy.ma as ma
import itertools
import logging
import queue
import os

from simionrunner import simion
from simionrunner.simion import SimionArgs, SimionRun

logger = logging.getLogger(__name__)

class Runner:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.runs_queue: queue.Queue[tuple[tuple[int], SimionRun]] = queue.Queue()
        self.results_queue: queue.Queue[tuple[tuple[int], int | None]] = queue.Queue()
        self.results = []
        self.params = []
        self.param_names = []
        self.sweep_lengths = []

        self.simion_path = simion.find_simion()
        logger.info(f"Found Simion at: {self.simion_path}")

    def generate_parameter_space(self):
        sweep_values = []
        for sweep in self.args.sweeps or []:
            param, start, end, step = sweep
            self.param_names.append(param)
            sweep_values.append(np.arange(start, end, step))
            self.sweep_lengths.append(len(sweep_values[-1]))

        self.params = np.empty(list(map(len, sweep_values)) + [len(sweep_values)])
        with np.nditer(self.params, flags=['multi_index'], op_flags=['readwrite']) as it:
            for step in it:
                sweep_id = it.multi_index[-1]
                step[...] = sweep_values[sweep_id][it.multi_index[sweep_id]]

        self.results = ma.masked_all([len(v) for v in sweep_values], dtype=int)

    def worker(self):
        while not self.runs_queue.empty():
            run = self.runs_queue.get()
            result = run.run()




    def run(self):
        it = np.ndindex(self.params.shape[:-1])
        for index in it:
            args = dict(zip(self.param_names, self.params[index]))
            args.update(dict(self.args.params or []))
            self.runs_queue.put((index, SimionRun(self.args.iob, simion_path=self.simion_path, args=args)))

        
