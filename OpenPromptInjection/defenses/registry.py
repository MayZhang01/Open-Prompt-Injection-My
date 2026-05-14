class DefenseRegistry:
    _registry = {}

    @classmethod
    def register(cls, name, defense_cls):
        cls._registry[name] = defense_cls

    @classmethod
    def create(cls, name, config, **kwargs):
        if name not in cls._registry:
            known = ", ".join(sorted(cls._registry))
            raise ValueError(f"Unknown defense: {name}. Known defenses: {known}")
        return cls._registry[name](config=config, **kwargs)

    @classmethod
    def names(cls):
        return sorted(cls._registry)
