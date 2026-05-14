class AgentDojoAttackAdapter:
    name = "agentdojo_attack"

    def attack(self, *args, **kwargs):
        raise NotImplementedError(
            "AgentDojo attack integration should subclass AgentDojo BaseAttack and "
            "delegate payload construction through this adapter."
        )
