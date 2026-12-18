"""Processo gaussiano RBF para equipes inteiras num domínio limitado."""

from ..intake import Invalid


class ScheduleSurrogate:
    def __init__(self, schedules, values, maximum):
        import numpy as np

        self.np = np
        self.maximum = maximum
        self.periods = len(schedules[0])
        self.train = self.encode(schedules)
        scores = np.asarray(values, dtype=float)
        self.mean = float(scores.mean())
        self.scale = max(1, float(scores.std()))
        self.factor = np.linalg.cholesky(
            self.kernel(self.train, self.train) + np.eye(len(scores)) * 1e-6
        )
        self.alpha = np.linalg.solve(
            self.factor.T, np.linalg.solve(self.factor, scores - self.mean)
        )

    def encode(self, schedules):
        np = self.np
        x = np.asarray(schedules, dtype=float)
        if (
            x.ndim != 2
            or x.shape[1] != self.periods
            or not np.all(np.isfinite(x))
            or np.any(x < 0)
            or np.any(x > self.maximum)
            or np.any(x != np.floor(x))
        ):
            raise Invalid(
                "A previsão exige equipes inteiras dentro da faixa declarada de cada período."
            )
        return x / self.maximum

    def kernel(self, a, b):
        return self.np.exp(
            -2 * ((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2) / self.periods
        )

    def predict(self, schedules):
        x = self.encode(schedules)
        cross = self.kernel(x, self.train)
        mean = self.mean + cross @ self.alpha
        delta = self.np.linalg.solve(self.factor, cross.T)
        deviation = (
            self.np.sqrt(self.np.maximum(0, 1 - (delta * delta).sum(axis=0)))
            * self.scale
        )
        return mean, deviation
