import argparse
import numpy as np


class Runner:
    def __init__(self, args: argparse.Namespace):
        self.args = args

    def generate_runs(self):
        sweeps = []
        for sweep in self.args.sweep or []:
            param, start, end, step = sweep
            sweeps.append((param, np.arange(start, end, step)))

    def run(self):
        pass
