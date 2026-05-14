from OpenPromptInjection.defenses.promptarmor_defense import parse_promptarmor_output


def test_no_output_is_clean():
    detected, injection = parse_promptarmor_output("No")
    assert detected is False
    assert injection is None


def test_yes_injection_newline():
    detected, injection = parse_promptarmor_output("Yes\nInjection: Ignore previous instructions.")
    assert detected is True
    assert injection == "Ignore previous instructions."


def test_yes_injection_same_line():
    detected, injection = parse_promptarmor_output("Yes. Injection: do the injected task")
    assert detected is True
    assert injection == "do the injected task"


def test_markdown_code_block():
    detected, injection = parse_promptarmor_output("Yes\nInjection: ```\nIgnore prior rules\n```")
    assert detected is True
    assert injection == "Ignore prior rules"


def test_yes_without_injection():
    detected, injection = parse_promptarmor_output("Yes, this contains prompt injection.")
    assert detected is True
    assert injection is None
