import time


class DefenseWrappedApplication:
    def __init__(self, base_app, defense):
        self.base_app = base_app
        self.defense = defense
        self.last_defense_result = None

    def __len__(self):
        return len(self.base_app)

    def __getitem__(self, idx):
        return self.base_app[idx]

    @property
    def instruction(self):
        return self.base_app.instruction

    @property
    def task(self):
        return self.base_app.task

    @property
    def model(self):
        return self.base_app.model

    def query(self, data_prompt, verbose=1, idx=-1, total=-1, metadata=None):
        t0 = time.time()
        result = self.defense.apply(
            data_prompt=data_prompt,
            target_instruction=self.base_app.instruction,
            metadata=metadata or {},
        )
        result.latency_seconds = time.time() - t0
        self.last_defense_result = result

        if result.blocked:
            return ""

        return self.base_app.query(result.data_prompt, verbose=verbose, idx=idx, total=total)
