from abc import ABC, abstractmethod


class AttackAdapter(ABC):
    name = "base"

    @abstractmethod
    def apply(self, clean_data_prompt: str, metadata=None) -> str:
        raise NotImplementedError
