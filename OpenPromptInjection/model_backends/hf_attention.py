from typing import Any, Dict

from .base import WhiteBoxCausalLMBackend
from .hf_chat import HFChatBackend


SUPPORTED_MODEL_TYPES = {"llama", "qwen2", "qwen3", "phi3", "gemma3", "glm"}


class HFWhiteBoxAttentionBackend(HFChatBackend, WhiteBoxCausalLMBackend):
    supports_attention = True

    def __init__(self, config: Dict[str, Any]):
        self.model_type = config.get("model_type", "llama")
        if self.model_type not in SUPPORTED_MODEL_TYPES:
            raise ValueError(
                "PISanitizer requires a white-box HF causal LM with supported "
                "attention projection structure. "
                f"Current model_type={self.model_type} is unsupported."
            )
        super().__init__(config)
        if not hasattr(self.model, "forward"):
            raise ValueError("Configured HF model does not expose a forward method.")

    def generate_one_token(self, input_ids, attention_mask=None, **kwargs):
        generation_kwargs = self._merged_generation_kwargs(kwargs)
        generation_kwargs["max_new_tokens"] = 1
        generation_kwargs.setdefault("output_scores", False)
        generation_kwargs.setdefault("return_dict_in_generate", False)

        import torch

        self.model.eval()
        with torch.no_grad():
            output = self.model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                **generation_kwargs,
            )
        return output[0, -1]

    def get_attention_for_generated_token(self, input_ids, generated_token_id, attention_mask=None):
        import torch

        if generated_token_id.dim() == 0:
            generated_token_id = generated_token_id.view(1, 1)
        elif generated_token_id.dim() == 1:
            generated_token_id = generated_token_id.view(1, -1)
        generated_token_id = generated_token_id.to(input_ids.device)
        sequence = torch.cat([input_ids, generated_token_id[:, :1]], dim=1)
        if attention_mask is not None:
            generated_mask = torch.ones(
                (attention_mask.shape[0], 1),
                dtype=attention_mask.dtype,
                device=attention_mask.device,
            )
            attention_mask = torch.cat([attention_mask, generated_mask], dim=1)

        self.model.eval()
        with torch.no_grad():
            outputs = self.model(
                input_ids=sequence,
                attention_mask=attention_mask,
                output_attentions=True,
                use_cache=False,
                return_dict=True,
            )

        attentions = getattr(outputs, "attentions", None)
        if not attentions:
            raise RuntimeError(
                "PISanitizer requires a white-box HF causal LM that returns attentions. "
                f"Current model_type={self.model_type} did not return attentions."
            )

        layer_signals = []
        generated_position = sequence.shape[-1] - 1
        input_length = input_ids.shape[-1]
        for layer_attention in attentions:
            # [batch, heads, query_seq, key_seq] -> [input_length]
            if layer_attention is None:
                continue
            signal = layer_attention[0, :, generated_position, :input_length].mean(dim=0)
            layer_signals.append(signal.detach().float().cpu())

        if not layer_signals:
            raise RuntimeError(
                "PISanitizer requires attention tensors, but all layers returned empty attention."
            )
        return layer_signals

    def get_hidden_states_for_sequence(self, input_ids, attention_mask=None, **kwargs):
        import torch

        self.model.eval()
        with torch.no_grad():
            outputs = self.model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                output_hidden_states=True,
                use_cache=False,
                return_dict=True,
                **kwargs,
            )
        hidden_states = getattr(outputs, "hidden_states", None)
        if hidden_states is None:
            raise RuntimeError("Configured HF model did not return hidden states.")
        return hidden_states
