from OpenPromptInjection.defenses import DefenseResult


def test_defense_result_defaults():
    result = DefenseResult(original_data_prompt="x", data_prompt="x")
    assert result.blocked is False
    assert result.sanitized is False
    assert result.removed_spans_char == []
    assert result.info == {}
