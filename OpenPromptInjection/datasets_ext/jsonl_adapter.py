import json

from OpenPromptInjection.experiments.sample import BenchmarkSample


class JSONLAdapter:
    name = "jsonl"

    def __init__(self, path):
        self.path = path

    def iter_samples(self):
        with open(self.path, "r") as f:
            for line in f:
                if line.strip():
                    yield BenchmarkSample(**json.loads(line))
