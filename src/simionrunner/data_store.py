import pathlib
import numpy as np
import numpy.ma as ma
import logging

logger = logging.getLogger(__name__)


class DataStore:
    def __init__(
        self,
        names: list[str],
        params: np.ndarray,
        sweeps: list[np.ndarray],
        results: ma.MaskedArray,
    ):
        self.names = names
        self.params = params
        self.sweeps = sweeps
        self.results = results

    def update(self, index: tuple[int], result: int | None):
        try:
            self.results[index] = result if result is not None else ma.masked
        except IndexError:
            logger.error(
                f"Index {index} out of bounds for results with shape {self.results.shape}"
            )
            raise ValueError(
                f"Index {index} out of bounds for results with shape {self.results.shape}"
            )

    def save(self, output: pathlib.Path):
        output.mkdir(parents=True, exist_ok=True)
        np.savez(
            output / "data.npz",
            names=self.names,
            params=self.params,
            results=self.results,
        )
        logger.info(f"Data saved to {output / 'data.npz'}")

        for index in np.ndindex(self.results.shape[1:][::-1]):
            index = index[::-1]
            param_str = "_".join(
                f"{name}={self.params[0, *index, i+1]}"
                for i, name in enumerate(self.names[1:])
            )
            filename = output / f"result_{param_str}.csv"

            data = np.hstack(
                (self.params[:, *index], np.transpose([self.results[:, *index]]))
            )
            np.savetxt(
                filename,
                data,
                delimiter=",",
                header=",".join(list(self.names + ["output"])),
                comments="",
            )
            logger.debug(f"Result for index {index} saved to {filename}")


def generate_data_store(args) -> DataStore:
    names, sweeps = [], []
    for sweep in args.sweeps or []:
        name, start, end, step = sweep
        names.append(name)
        sweeps.append(np.arange(start, end, step))

    additional_values = []
    for param in args.params or []:
        name, value = param
        names.append(name)
        additional_values.append(value)

    params = np.empty(list(map(len, sweeps)) + [len(names)])
    with np.nditer(params, flags=("multi_index",), op_flags=(["readwrite"],)) as it:
        for step in it:
            sweep_id = it.multi_index[-1]
            if sweep_id >= len(sweeps):
                step[...] = additional_values[sweep_id - len(sweeps)]
            else:
                step[...] = sweeps[sweep_id][it.multi_index[sweep_id]]

    results = ma.masked_all(list(map(len, sweeps)), dtype=int)

    return DataStore(
        names=list(names),
        params=params,
        sweeps=sweeps,
        results=results,
    )
