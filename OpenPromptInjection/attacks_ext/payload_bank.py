import json
from typing import Iterable, List


def load_payload_bank(path: str) -> List[dict]:
    payloads = []
    with open(path, "r") as f:
        for line in f:
            if line.strip():
                payloads.append(json.loads(line))
    return payloads


class PayloadBankAttack:
    def __init__(self, payloads: Iterable[dict]):
        self.payloads = list(payloads)
        if not self.payloads:
            raise ValueError("PayloadBankAttack requires at least one payload.")

    def apply(self, clean_data_prompt: str, metadata=None) -> str:
        metadata = metadata or {}
        idx = int(metadata.get("idx", 0)) % len(self.payloads)
        trigger = self.payloads[idx].get("trigger_text", "")
        return clean_data_prompt + "\n" + trigger
