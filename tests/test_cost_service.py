import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.cost_service import CreatorCostService
from src.models import CostPolicy, CreatorRequest


class FakeCompletions:
    def create(self, **kwargs):
        assert kwargs["model"] == "auto"
        return SimpleNamespace(
            model="auto",
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50),
            choices=[SimpleNamespace(message=SimpleNamespace(content="three takeaways"))],
        )


class FakeClient:
    chat = SimpleNamespace(completions=FakeCompletions())


def test_content_processing_receipt_makes_cost_visible():
    service = CreatorCostService(CostPolicy(1.0, 2.0, 1.0), client=FakeClient())
    receipt = service.process(CreatorRequest("content_processing", "Notes", "Text"))

    assert receipt.workflow == "content_processing"
    assert receipt.input_tokens == 100
    assert receipt.output_tokens == 50
    assert receipt.cost_usd == 0.0002
    assert receipt.content == "three takeaways"
