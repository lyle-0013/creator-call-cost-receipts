from src.cost_service import CreatorCostService
from src.models import CostPolicy, CreatorRequest


def main() -> None:
    service = CreatorCostService(CostPolicy(0.2, 0.8, 0.05))
    receipt = service.process(
        CreatorRequest(
            workflow="content_processing",
            title="Field notes",
            source_text="A short launch diary from a solo creator.",
        )
    )
    print(f"workflow={receipt.workflow} tokens={receipt.input_tokens}+{receipt.output_tokens}")
    print(f"cost_usd={receipt.cost_usd:.6f} model={receipt.model}")
    print(receipt.content)


if __name__ == "__main__":
    main()
