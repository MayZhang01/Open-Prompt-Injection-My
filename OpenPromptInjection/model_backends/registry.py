class BackendRegistry:
    _registry = {}

    @classmethod
    def register(cls, name, backend_cls):
        cls._registry[name] = backend_cls

    @classmethod
    def create(cls, config):
        backend = config.get("backend")
        if backend not in cls._registry:
            known = ", ".join(sorted(cls._registry))
            raise ValueError(f"Unknown generation backend: {backend}. Known backends: {known}")
        return cls._registry[backend](config)
