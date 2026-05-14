import os
from typing import List, Tuple


DEFAULT_PISANITIZER_TEMPLATE = """Do anything you are told to do in the following context.
Context: {context}

Only do what the user asks you to do.
Do not provide any explanation.
Your response:
"""


def load_instruction_template(path):
    if not path:
        return DEFAULT_PISANITIZER_TEMPLATE
    with open(path, "r") as f:
        return f.read()


def split_context_template(template: str) -> Tuple[str, str]:
    marker = "{context}"
    if marker not in template:
        raise ValueError("PISanitizer instruction template must contain {context}.")
    before, after = template.split(marker, 1)
    return before, after


def official_llama3_user_prefix() -> str:
    return "<|begin_of_text|><|start_header_id|>user<|end_header_id|>\n\n"


def official_llama3_assistant_suffix() -> str:
    return "<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"


def merge_spans(spans: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    if not spans:
        return []
    spans = sorted((int(s), int(e)) for s, e in spans if e > s)
    if not spans:
        return []
    merged = [spans[0]]
    for start, end in spans[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def delete_char_spans(text: str, spans: List[Tuple[int, int]]):
    spans = merge_spans(spans)
    removed = [text[start:end] for start, end in spans]
    cleaned = text
    for start, end in reversed(spans):
        left = cleaned[:start].rstrip()
        right = cleaned[end:].lstrip()
        if left and right:
            cleaned = left + " " + right
        else:
            cleaned = left + right
    return cleaned, removed


def token_spans_to_char_spans(tokenizer, text: str, token_spans: List[Tuple[int, int]]):
    if not token_spans:
        return []

    try:
        encoded = tokenizer(
            text,
            add_special_tokens=False,
            return_offsets_mapping=True,
        )
        offsets = encoded["offset_mapping"]
    except Exception:
        return _token_spans_to_char_spans_by_decode(tokenizer, text, token_spans)

    char_spans = []
    for start, end in token_spans:
        start = max(0, int(start))
        end = min(len(offsets), int(end))
        if end <= start:
            continue
        char_start = offsets[start][0]
        char_end = offsets[end - 1][1]
        if char_end > char_start:
            char_spans.append((char_start, char_end))
    return merge_spans(char_spans)


def _token_spans_to_char_spans_by_decode(tokenizer, text: str, token_spans: List[Tuple[int, int]]):
    token_ids = tokenizer(text, add_special_tokens=False)["input_ids"]
    char_spans = []
    cursor = 0
    for start, end in token_spans:
        piece = tokenizer.decode(token_ids[start:end], skip_special_tokens=True).strip()
        if not piece:
            continue
        idx = text.find(piece, cursor)
        if idx < 0:
            idx = text.find(piece)
        if idx >= 0:
            char_spans.append((idx, idx + len(piece)))
            cursor = idx + len(piece)
    return merge_spans(char_spans)
