from abc import ABC, abstractmethod


class BenchmarkAdapter(ABC):
    name = "base"

    @abstractmethod
    def iter_samples(self):
        raise NotImplementedError
