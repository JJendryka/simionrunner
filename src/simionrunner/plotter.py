import argparse
import itertools
import time

from matplotlib import pyplot as plt
from matplotlib.colors import Normalize
import numpy as np
from simionrunner.data_store import DataStore

import logging

logger = logging.getLogger(__name__)


class Plotter:
    def __init__(
        self, args: argparse.Namespace, data_store: DataStore, is_3d: bool = False
    ):
        self.args = args
        self.data_store = data_store
        self.fig = plt.figure()
        self.ax = self.fig.add_subplot(111)
        self.is_3d = is_3d

        self.plot_index = 0
        self.max_plot_index = self.calc_max_plot_index()

        self.plot = None

        self.init()

        plt.ion()
        plt.show()
        plt.pause(1e-3)

    def calc_max_plot_index(self) -> int:
        if self.is_3d:
            return np.size(self.data_store.results[0, 0])
        else:
            return np.size(self.data_store.results[0])

    def init(self):
        if self.is_3d:
            fill = list(0 for _ in range(self.data_store.params.ndim - 3))
            xs = self.data_store.params[:, :, *fill, 0]
            ys = self.data_store.params[:, :, *fill, 1]
            data = self.data_store.results[:, :, *fill]

            self.plot = self.ax.pcolormesh(xs, ys, data, shading="nearest")

            self.ax.set_ylim(np.min(ys), np.max(ys))
            self.ax.set_ylabel(self.data_store.names[1])
        else:
            fill = list(0 for _ in range(self.data_store.params.ndim - 2))
            xs = self.data_store.params[:, *fill, 0]
            data = self.data_store.results[:, *fill]

            (self.plot,) = self.ax.plot(xs, data, marker="o")

        self.ax.set_xlim(np.min(xs), np.max(xs))
        self.ax.set_xlabel(self.data_store.names[0])
        self.set_title()

    def set_title(self):
        index = self.get_index()
        if self.is_3d:
            index = (0, 0, *index)
            names = self.data_store.names[2:]
            params = self.data_store.params[index][2:]
        else:
            index = (0, *index)
            names = self.data_store.names[1:]
            params = self.data_store.params[index][1:]

        title = ", ".join(f"{name}={value}" for name, value in zip(names, params))
        self.ax.set_title(title)

    def get_index(self) -> tuple[int]:
        a = 2 if self.is_3d else 1
        it = np.ndindex(self.data_store.results.shape[a:][::-1])
        index = next(itertools.islice(it, self.plot_index, None))[::-1]
        return index

    def update(self):
        if self.plot is None:
            return

        index = self.get_index()

        if self.is_3d:
            data = self.data_store.results[:, :, *index]
            self.plot.set_array(data)
            self.plot.set_norm(Normalize(vmin=np.min(data), vmax=np.max(data)))
        else:
            data = self.data_store.results[:, *index]
            self.plot.set_ydata(data)

            self.ax.relim()
            self.ax.autoscale_view(True, False, True)

        plt.draw()
        plt.pause(1e-3)

        if not data.mask.any():
            self.save_image()

        if not data.mask.any() and self.plot_index + 1 < self.max_plot_index:
            self.plot_index += 1
            self.set_title()
            self.update()

    def save_image(self):
        a = 2 if self.is_3d else 1
        print(*([0] * a))
        param_str = "_".join(
            f"{name}={self.data_store.params[*([0]*a), *self.get_index(), i+a]}"
            for i, name in enumerate(self.data_store.names[a:])
        )
        filename = self.args.output / f"result_{param_str}.png"
        self.fig.savefig(filename)
