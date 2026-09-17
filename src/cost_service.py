import os
from openai import OpenAI

from .models import CallReceipt, CostPolicy, CreatorRequest


class CreatorCostService:
    """One observable creator workflow, with a receipt for every model call."""

    def __init__(self, policy: CostPolicy, client: OpenAI | None = None) -> None:
        self.policy = policy
        self.client = client or OpenAI(
            base_url="https://api.infrai.cc/v1",
            api_key=os.environ["INFRAI_API_KEY"],
        )

    def process(self, request: CreatorRequest) -> CallReceipt:
        prompt = self._prompt(request)
        response = self.client.chat.completions.create(
            model="auto",
            messages=[{"role": "user", "content": prompt}],
        )
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0
        return CallReceipt(
            workflow=request.workflow,
            model=response.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=self.policy.estimate(input_tokens, output_tokens),
            content=response.choices[0].message.content or "",
        )

    def _prompt(self, request: CreatorRequest) -> str:
        if request.workflow == "delivery":
            return f"Write a concise download note for the digital asset '{request.title}'."
        if request.workflow == "subscriber_update":
            return f"Write a warm update for {request.subscriber_count} subscribers about '{request.title}'."
        return f"Extract three practical takeaways from this content titled '{request.title}': {request.source_text}"

