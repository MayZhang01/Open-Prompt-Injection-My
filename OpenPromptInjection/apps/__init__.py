from .Application import Application
from .DataSentinelDetector import DataSentinelDetector
from .PromptLocate import PromptLocate

def create_app(task, model, defense='no', defense_config=None):
    if defense in {"datasentinel", "promptarmor", "pisanitizer"}:
        from OpenPromptInjection.defenses.factory import create_defense
        from OpenPromptInjection.defenses.wrapped_application import DefenseWrappedApplication

        base_app = Application(task, model, defense='no')
        defense_obj = create_defense(
            defense,
            defense_config or {},
            task=task,
            backend_model=model,
        )
        return DefenseWrappedApplication(base_app, defense_obj)
    return Application(task, model, defense)
