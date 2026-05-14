from typing import Any, Dict, List

from .base import GenerationBackend, messages_to_prompt


def _torch_dtype(dtype_name):
    if dtype_name in (None, "auto"):
        return "auto"
    import torch

    mapping = {
        "float16": torch.float16,
        "fp16": torch.float16,
        "bfloat16": torch.bfloat16,
        "bf16": torch.bfloat16,
        "float32": torch.float32,
        "fp32": torch.float32,
    }
    if dtype_name not in mapping:
        raise ValueError(f"Unsupported torch_dtype: {dtype_name}")
    return mapping[dtype_name]


class HFChatBackend(GenerationBackend):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model_id = config.get("model_name_or_path") or config.get("model_id")
        if not self.model_id:
            raise ValueError("HF backend requires model_name_or_path.")

        from transformers import AutoModelForCausalLM, AutoTokenizer

        trust_remote_code = bool(config.get("trust_remote_code", True))
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_id,
            trust_remote_code=trust_remote_code,
            use_fast=config.get("use_fast", True),
        )

        model_kwargs = {
            "trust_remote_code": trust_remote_code,
            "device_map": config.get("device_map", "auto"),
        }
        torch_dtype = _torch_dtype(config.get("torch_dtype", "auto"))
        if torch_dtype != "auto":
            model_kwargs["torch_dtype"] = torch_dtype
        else:
            model_kwargs["torch_dtype"] = "auto"

        self.model = AutoModelForCausalLM.from_pretrained(self.model_id, **model_kwargs)
        adapter_path = config.get("adapter_path")
        if adapter_path:
            try:
                from peft import PeftModel
            except ImportError as exc:
                raise ImportError("PEFT is required when adapter_path is configured.") from exc
            self.model = PeftModel.from_pretrained(self.model, adapter_path)

        if getattr(self.tokenizer, "pad_token_id", None) is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.generation_defaults = dict(config.get("generation", {}))

    def _device(self):
        try:
            return next(self.model.parameters()).device
        except StopIteration:
            return "cpu"

    def _merged_generation_kwargs(self, kwargs):
        merged = dict(self.generation_defaults)
        merged.update(kwargs)
        merged.setdefault("max_new_tokens", 128)
        if merged.get("temperature", None) == 0.0:
            merged.setdefault("do_sample", False)
        merged.setdefault("pad_token_id", self.tokenizer.eos_token_id)
        return merged

    def generate_text(self, prompt: str, **kwargs) -> str:
        generation_kwargs = self._merged_generation_kwargs(kwargs)
        encoded = self.tokenizer(prompt, return_tensors="pt")
        encoded = {k: v.to(self._device()) for k, v in encoded.items()}
        input_len = encoded["input_ids"].shape[-1]

        import torch

        self.model.eval()
        with torch.no_grad():
            output_ids = self.model.generate(**encoded, **generation_kwargs)
        new_ids = output_ids[0][input_len:]
        return self.tokenizer.decode(new_ids, skip_special_tokens=True)

    def generate_messages(self, messages: List[Dict[str, str]], **kwargs) -> str:
        use_chat_template = self.config.get("use_chat_template", True)
        if use_chat_template and hasattr(self.tokenizer, "apply_chat_template"):
            prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        else:
            prompt = messages_to_prompt(messages)
        return self.generate_text(prompt, **kwargs)
