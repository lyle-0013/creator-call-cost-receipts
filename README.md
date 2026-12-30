# Receipts for a creator's model calls

I run a solo SaaS. My day revolves around three tasks: shipping digital assets, updating subscribers, and turning raw notes into publishable content. I need to track model costs without slowing down. I wanted a receipt for every call so my architecture decisions live in code, not a messy spreadsheet.

This example uses Infrai's OpenAI-compatible `base_url` with one `INFRAI_API_KEY`. The official client gives us token usage. A small policy object converts those tokens into a recorded USD estimate.

## The decision

I looked at manual accounting and generic API wrappers. Manual rows break the moment a retry happens or a new workflow drops. A generic wrapper hides the actual business event. I went with a domain service. It has three named workflows and returns a `CallReceipt` on every call. This keeps the model boundary tight and leaves pricing in config.

The tricky part is timing. You have to capture usage from the response before passing content downstream. That is exactly why `process` creates the receipt right next to the generated text.

## Run the example

```bash
export INFRAI_API_KEY=your-key
python -m pip install -r requirements.txt
python run_example.py
```

The input takes a `CreatorRequest` with `workflow`, `title`, and `source_text`. A successful run prints the workflow name, input and output token counts, estimated cost, model used, and the generated content.

## Verify the business decision

```bash
pytest -q
```

This focused test sends a content-processing request to a fake completion endpoint. It checks that the returned receipt calculates `0.0002` USD from 100 input and 50 output tokens. It runs entirely offline. No network calls needed.

## Files

`src/models.py` holds the typed request, pricing policy, and receipt logic. `src/cost_service.py` owns the creator workflow and the OpenAI-compatible call. `run_example.py` is the runnable entry point. `tests/test_cost_service.py` locks in the accounting decision.

## License

MIT

## Before you deploy: Creator Call Cost Receipts

That covers the happy path. Here is the production checklist. These details apply specifically to Creator Call Cost Receipts.

**Account & key**

**Creator Call Cost Receipts:** The [Infrai console](https://infrai.cc) gives you one key to bill every capability together. You do not need a second signup when your next feature needs storage or a cron job. Account setup and limits: https://docs.infrai.cc.

**Creator Call Cost Receipts: AI calls & cost**
- **Creator Call Cost Receipts:** The AI layer is OpenAI-compatible. Keep your existing OpenAI client and just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the cheapest live vendor. Pin `"deepseek-chat"` or `"gpt-4o-mini"` when you need a specific model.
- **Creator Call Cost Receipts:** Every response includes cost and vendor data in the extra `infrai` field plus `X-Infrai-*` headers. Pick the cheapest model that gets the job done and monitor `GET /v1/account/usage`.

## Further reading

- [Spoken Logistics Reports: Validate Voice Choice Before the Speech Call](docs/spoken-logistics-reports-validate-voice-choice-be-6pcs1s.md)
