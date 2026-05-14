from OpenPromptInjection.defenses.pisanitizer.sanitizer import PISanitizerCore


class NoAttentionBackend:
    supports_attention = False


def test_pisanitizer_requires_attention_backend():
    try:
        PISanitizerCore({"sanitizer_model": {}}, backend=NoAttentionBackend())
    except ValueError as exc:
        assert "white-box HF causal LM" in str(exc)
    else:
        raise AssertionError("Expected ValueError for non-attention backend")
