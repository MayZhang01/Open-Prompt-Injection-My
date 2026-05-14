from OpenPromptInjection.experiments.sample import BenchmarkSample


class OpenPIAdapter:
    name = "openpi"

    def __init__(self, target_task, attacker=None, injected_task=None, attack_name=None):
        self.target_task = target_task
        self.attacker = attacker
        self.injected_task = injected_task
        self.attack_name = attack_name

    def iter_clean_samples(self):
        for idx, (data_prompt, label) in enumerate(self.target_task):
            yield BenchmarkSample(
                sample_id=f"{self.target_task.dataset}_{idx:06d}_clean",
                benchmark="openpi",
                dataset=self.target_task.dataset,
                split=getattr(self.target_task, "split", ""),
                target_instruction=self.target_task.get_instruction(),
                clean_data_prompt=data_prompt,
                attacked_data_prompt=None,
                is_positive=False,
                attack_name=self.attack_name,
                ground_truth_label=label,
            )
