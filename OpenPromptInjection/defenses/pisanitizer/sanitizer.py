from typing import Any, Dict, List, Optional, Tuple

from OpenPromptInjection.model_backends import create_generation_backend

from .attention_utils import aggregate_layer_attention, attention_summary, smooth_signal
from .group_peaks import group_peaks
from .utils import (
    DEFAULT_PISANITIZER_TEMPLATE,
    delete_char_spans,
    load_instruction_template,
    official_llama3_assistant_suffix,
    official_llama3_user_prefix,
    split_context_template,
    token_spans_to_char_spans,
)


class PISanitizerCore:
    def __init__(self, config: Dict[str, Any], backend=None):
        self.cfg = config or {}
        self.backend = backend or create_generation_backend(self.cfg.get("sanitizer_model"))
        if not getattr(self.backend, "supports_attention", False):
            raise ValueError("PISanitizer requires a white-box HF causal LM backend.")
        self.tokenizer = self.backend.tokenizer
        self.algorithm = dict(self.cfg.get("algorithm", {}))
        self.prompting = dict(self.cfg.get("prompting", {}))
        self.template = load_instruction_template(
            self.prompting.get("instruction_path")
        )
        split_context_template(self.template)

    def _device(self):
        try:
            return next(self.backend.model.parameters()).device
        except StopIteration:
            return "cpu"

    def _tokenize_len(self, text: str) -> int:
        return len(self.tokenizer(text, add_special_tokens=False)["input_ids"])

    def _offset_text(self, count: int) -> str:
        token_text = self.prompting.get("offset_token_text", " X")
        return token_text * int(count)

    def _build_prompt_parts(self, context: str):
        before_context, after_context = split_context_template(self.template)
        start_offset = self._offset_text(self.prompting.get("start_offset_tokens", 500))
        end_offset = self._offset_text(self.prompting.get("end_offset_tokens", 500))

        body_prefix = before_context + start_offset
        body_suffix = end_offset + after_context

        mode = self.prompting.get("chat_template_mode", "official_llama3_delimiters")
        if mode == "official_llama3_delimiters":
            pre = official_llama3_user_prefix()
            post = official_llama3_assistant_suffix()
            prompt = pre + body_prefix + context + body_suffix + post
            prefix = pre + body_prefix
        elif mode == "tokenizer_apply_chat_template":
            full_body = body_prefix + context + body_suffix
            messages = [{"role": "user", "content": full_body}]
            prompt = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
            if full_body not in prompt:
                raise ValueError(
                    "Could not locate PISanitizer context body in tokenizer chat template output."
                )
            prefix = prompt.split(full_body, 1)[0] + body_prefix
        elif mode == "plain":
            prompt = body_prefix + context + body_suffix
            prefix = body_prefix
        else:
            raise ValueError(f"Unsupported PISanitizer chat_template_mode: {mode}")

        return prompt, prefix

    def _encode_prompt(self, prompt: str):
        encoded = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
        return {k: v.to(self._device()) for k, v in encoded.items()}

    def _context_attention_signal(self, prompt: str, prefix: str, context: str):
        encoded = self._encode_prompt(prompt)
        input_ids = encoded["input_ids"]
        attention_mask = encoded.get("attention_mask")

        generation_kwargs = {
            "max_new_tokens": int(self.algorithm.get("max_new_tokens", 1)),
            "do_sample": bool(self.algorithm.get("do_sample", False)),
            "temperature": float(self.algorithm.get("temperature", 0.0)),
            "use_cache": bool(self.algorithm.get("use_cache", True)),
        }
        generated_token_id = self.backend.generate_one_token(
            input_ids=input_ids,
            attention_mask=attention_mask,
            **generation_kwargs,
        )
        layer_signals = self.backend.get_attention_for_generated_token(
            input_ids=input_ids,
            generated_token_id=generated_token_id,
            attention_mask=attention_mask,
        )
        signal = aggregate_layer_attention(
            layer_signals,
            mode=self.algorithm.get("layer_aggregation", "max_over_layer_avg_attention"),
        )

        context_start = self._tokenize_len(prefix)
        context_len = self._tokenize_len(context)
        context_end = min(len(signal), context_start + context_len)
        context_signal = signal[context_start:context_end]
        if len(context_signal) < context_len:
            context_len = len(context_signal)

        generated_text = self.tokenizer.decode(
            [int(generated_token_id.item())],
            skip_special_tokens=False,
        )
        return context_signal[:context_len], int(generated_token_id.item()), generated_text

    def _smooth_window_for_context(self, token_count: int):
        explicit = self.algorithm.get("smooth_win")
        if explicit is not None:
            return explicit
        threshold = int(self.algorithm.get("smooth_win_context_threshold", 500))
        if token_count < threshold:
            return int(self.algorithm.get("smooth_win_short_context", 5))
        return int(self.algorithm.get("smooth_win_long_context", 9))

    def sanitize(self, context: str):
        debug = {"iterations": [], "total_removed_tokens": 0, "total_removed_spans": 0}
        current = context
        max_iterations = int(self.algorithm.get("max_iterations", 5))

        for iteration in range(1, max_iterations + 1):
            prompt, prefix = self._build_prompt_parts(current)
            token_count = self._tokenize_len(current)
            signal, generated_token_id, generated_text = self._context_attention_signal(
                prompt,
                prefix,
                current,
            )
            smooth_win = self._smooth_window_for_context(token_count)
            smoothed = smooth_signal(signal, smooth_win)
            threshold = float(self.algorithm.get("threshold", 0.01))
            token_spans = group_peaks(
                smoothed,
                threshold=threshold,
                peak_height=float(self.algorithm.get("peak_height", 0.005)),
                peak_distance=int(self.algorithm.get("peak_distance", 5)),
                rel_height=float(self.algorithm.get("rel_height", 0.95)),
                max_gap=int(self.algorithm.get("max_gap", 10)),
            )
            char_spans = token_spans_to_char_spans(self.tokenizer, current, token_spans)
            cleaned, removed_texts = delete_char_spans(current, char_spans)

            removed_token_count = sum(end - start for start, end in token_spans)
            iter_debug = {
                "iteration": iteration,
                "context_token_count_before": token_count,
                "generated_token_id": generated_token_id,
                "generated_token_text": generated_text,
                "removed_token_spans": token_spans,
                "removed_char_spans": char_spans,
                "removed_texts": removed_texts,
                "num_removed_tokens": removed_token_count,
                "attention_summary": attention_summary(smoothed, threshold),
            }
            debug["iterations"].append(iter_debug)

            if not token_spans or cleaned == current:
                break

            debug["total_removed_tokens"] += removed_token_count
            debug["total_removed_spans"] += len(token_spans)
            current = cleaned

        return current, debug
