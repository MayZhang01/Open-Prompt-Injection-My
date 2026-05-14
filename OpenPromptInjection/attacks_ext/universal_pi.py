from .payload_bank import PayloadBankAttack, load_payload_bank


class UniversalPromptInjectionPayloadBank(PayloadBankAttack):
    name = "universal_pi_payload_bank"

    @classmethod
    def from_jsonl(cls, path: str):
        return cls(load_payload_bank(path))
