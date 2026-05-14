class AgentDojoAdapter:
    name = "agentdojo"

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    def iter_samples(self):
        raise NotImplementedError(
            "AgentDojo dynamic benchmark integration is reserved for a future adapter. "
            "Wrap BaseDefense.apply() as an AgentDojo pipeline element instead of "
            "flattening AgentDojo into static payloads."
        )
