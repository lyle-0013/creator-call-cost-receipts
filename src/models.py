from dataclasses import dataclass
from typing import Literal


Workflow = Literal["delivery", "subscriber_update", "content_processing"]


@dataclass(frozen=True)
class CreatorRequest:
    workflow: Workflow
    title: str
    source_text: str
    subscriber_count: int = 0


@dataclass(frozen=True)
class CallReceipt:
    workflow: Workflow
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    content: str


@dataclass(frozen=True)
class CostPolicy:
    input_usd_per_million: float
    output_usd_per_million: float
    budget_usd: float

    def estimate(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_usd_per_million + output_tokens * self.output_usd_per_million) / 1_000_000
