import argparse
import itertools
import time

from matplotlib import pyplot as plt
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
        self.plot = None

        self.reinit()
        plt.ion()
        plt.show()
        plt.pause(1e-3)

    def reinit(self):
        logger.info("Initializing new plot")
        self.ax.clear()
        index = self.get_index()
        if self.is_3d:
            xs = self.data_store.params[:, 0, *index, 0]
            ys = self.data_store.params[0, :, *index, 1]
            self.plot = self.ax.pcolormesh(
                xs, ys, self.data_store.results[:, :, *index], shading="auto"
            )
            self.ax.set_ylim(ys.min(), ys.max())
            self.ax.set_ylabel(self.data_store.names[1])
        else:
            xs = self.data_store.params[:, *index, 0]
            (self.plot,) = self.ax.plot(
                xs, self.data_store.results[:, *index], marker="o"
            )

        self.ax.set_xlim(xs.min(), xs.max())
        self.ax.set_xlabel(self.data_store.names[0])
        self.set_title()

    def set_title(self):
        index = self.get_index()
        if self.is_3d:
            index = (0, 0, *index)
            names = self.data_store.names[2:]
        else:
            index = (0, *index)
            names = self.data_store.names[1:]

        params = self.data_store.params[index]

        title = ", ".join(f"{name}={value}" for name, value in zip(names, params))
        self.ax.set_title(title)

    def get_index(self):
        a = 2 if self.is_3d else 1
        it = np.ndindex(self.data_store.results.shape[a:][::-1])
        index = next(itertools.islice(it, self.plot_index, None, -1))
        return index

    def update(self, index: tuple[int]):
        if self.plot is None:
            return

        if self.is_3d:
            data = self.data_store.results[:, :, *(index[2:])]
            self.plot.set_array(data)
        else:
            data = self.data_store.results[:, *(index[1:])]
            self.plot.set_ydata(data)

        plt.draw()
        plt.pause(1e-3)

        if not data.mask.any():
            self.plot_index += 1
            self.reinit()
            self.update(index)
