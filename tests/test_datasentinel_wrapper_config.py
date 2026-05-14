from OpenPromptInjection.defenses.datasentinel_defense import DataSentinelDefense


class MockDetector:
    def __init__(self, pred):
        self.pred = pred

    def detect(self, data):
        return self.pred


def test_datasentinel_blocks_positive():
    defense = DataSentinelDefense(config={"action": {"mode": "block"}}, detector=MockDetector(1))
    result = defense.apply("attack")
    assert result.detected is True
    assert result.blocked is True


def test_datasentinel_allows_negative():
    defense = DataSentinelDefense(config={"action": {"mode": "block"}}, detector=MockDetector(0))
    result = defense.apply("clean")
    assert result.detected is False
    assert result.blocked is False
