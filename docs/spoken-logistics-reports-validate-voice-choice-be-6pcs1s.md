# Spoken Logistics Reports: Validate Voice Choice Before the Speech Call

Use a two-stage gate: validate the report and voice locally, then send one bounded speech request. In a logistics catalog, that gate keeps a malformed SKU description from becoming a confident-sounding audio error. It also gives me a clear quality-versus-latency choice: fast validation for every report, slower pronunciation checks only for voices or fields that changed.

## The decision matrix I use before shipping audio

| Situation | Validation depth | Latency target | Action |
| --- | --- | --- | --- |
| Same voice, known field schema | Schema and allow-list checks | Low | Submit immediately |
| New voice, locale, or pronunciation rule | Schema plus a short probe | Medium | Cache the probe result, then submit |
| Low-confidence extraction from a messy report | Human-readable preview and confidence gate | High | Hold the request for review |
| Regulated or customer-visible dispatch note | Full transcript, voice, and output audit | Highest | Submit only after an approval record |

The recommendation is simple: make the speech request the last step in a typed pipeline. A voice ID is input data, not a UI decoration. If it fails an allow-list, locale, or sample check, the pipeline should stop before any audio bytes are created.

This is a revenue-per-hour decision. I would rather spend 40 milliseconds rejecting a bad voice than spend a minute generating an unusable recording that a dispatcher must replay and explain. Ship weekly, outsource the undifferentiated work, and keep the policy in code where it can be reviewed.

## What should the gate prove?

Start with the customer report as an untrusted string. Logistics descriptions often mix abbreviations, pallet counts, temperature ranges, and identifiers: “12 plt, frozen berries, dock B-07, ETA 06:40.” The enrichment step should produce a small, explicit object before text-to-speech sees it.

The object needs a stable locale, a selected voice, and a rendering policy. It also needs limits. A report that expands from 80 characters to 8,000 after enrichment may be valid text, but it is a poor spoken notification and a cost surprise. Length, control characters, and unsupported markup belong in the same gate as voice validation.

Voice validation has three layers:

1. **Identity:** the requested voice is present in the local catalog and is permitted for the report’s locale and tenant.
2. **Compatibility:** output format, speaking rate, and pronunciation features match the speech adapter’s contract.
3. **Usability:** a short probe contains the difficult tokens in this domain, such as “B-07,” “-18 °C,” and “ETA,” and produces a playable result within the latency budget.

The probe is not a benchmark. It is a smoke test. Cache it by voice, locale, and adapter version, then invalidate the cache when any of those values changes.

I first assumed a valid voice ID meant a valid request. It does not.

## How do I turn a customer report into spoken audio and validate the voice?

Keep the adapter behind a narrow interface. The rest of the application should not know whether the backend is a self-hosted service or a hosted API. That boundary also makes it possible to run deterministic tests without sending audio.

```ts
type VoiceSpec = {
  id: string;
  locale: string;
  format: "mp3" | "wav" | "opus";
  maxChars: number;
};

type SpeechInput = {
  text: string;
  voice: VoiceSpec;
  rate: number;
};

type ProbeResult = {
  ok: boolean;
  reason?: string;
  checkedAt: string;
};

interface SpeechAdapter {
  synthesize(input: SpeechInput): Promise<Uint8Array>;
}

function validateInput(input: SpeechInput, allowed: ReadonlySet<string>): string[] {
  const errors: string[] = [];
  if (!allowed.has(input.voice.id)) errors.push("voice is not allowed");
  if (!input.voice.locale.match(/^[a-z]{2}-[A-Z]{2}$/)) errors.push("invalid locale");
  if (input.text.trim().length === 0) errors.push("empty text");
  if (input.text.length > input.voice.maxChars) errors.push("text exceeds voice limit");
  if (!Number.isFinite(input.rate) || input.rate < 0.5 || input.rate > 2) {
    errors.push("rate outside policy");
  }
  if (/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/u.test(input.text)) {
    errors.push("control character in text");
  }
  return errors;
}

async function speakReport(
  input: SpeechInput,
  adapter: SpeechAdapter,
  allowedVoices: ReadonlySet<string>,
): Promise<Uint8Array> {
  const errors = validateInput(input, allowedVoices);
  if (errors.length > 0) throw new Error(`speech gate: ${errors.join(", ")}`);
  return adapter.synthesize(input);
}
```

The important detail is the order. `synthesize` is unreachable while validation errors exist. The error should carry a stable reason code in production, so a queue worker can decide whether to retry, dead-letter, or request human review. Do not retry an allow-list failure; retries only amplify latency.

For the probe, use a fixed sentence assembled from representative catalog fields. Compare only properties you can observe reliably: a response arrives, the media type is allowed, the byte count is non-zero, and the duration is inside a broad limit. Audio quality needs a separate human or model evaluation path; a successful HTTP response cannot prove pronunciation.

## Quality and latency: where is the useful cutoff?

There are two queues in this design. The first enriches and validates text. The second creates audio. Keeping them separate lets the first queue stay quick when a dispatcher only needs a preview, while the second can apply stronger checks for a customer-facing dispatch note.

I use a per-field policy. Warehouse codes and temperatures get pronunciation probes because one wrong token changes an action. A polite greeting does not. This avoids the trap of testing every sentence with the slowest evaluator.

Measure the gates separately: validation duration, probe cache hit rate, speech request duration, and rejected-input count. Record a correlation ID, voice ID, locale, adapter version, and a hash of the normalized text. Avoid storing raw customer reports in logs unless the retention policy explicitly permits it.

The runner-up strategy is useful when the report is one-off or the voice catalog changes often: skip caching and run a probe per request. That raises latency, but it reduces stale capability data. A small team can choose this while the catalog is unstable, then add caching once the invalidation event is reliable.

This gate is a poor fit for live, turn-by-turn narration where an extra probe would break the interaction budget. In that case, use a preapproved voice pool and accept weaker per-request validation; the trade is lower latency for a narrower safety boundary.

The limitation is deliberate: a smoke probe can detect an unavailable voice or broken format, but it cannot certify that “B-07” sounds right to every listener. Human review, pronunciation dictionaries, or a domain-specific evaluator still add latency and maintenance. I keep those checks for high-impact notifications and let routine previews use the cheaper gate. That split is easier to operate than pretending one test covers every failure mode, especially when a catalog has mixed locales, changing abbreviations, and customer-specific naming rules that no generic speech endpoint can infer safely.

Ship the smallest gate that protects the next decision.

Different speech systems expose different voice catalogs and output controls. Amazon Polly, Google Cloud Text-to-Speech, and Azure Speech each document their own voice identifiers, locales, and output formats. Treat those catalogs as adapter data. A shared application contract should contain only the fields your policy can enforce, so switching an adapter does not rewrite the logistics workflow.

## What belongs in the audit trail?

Store the decision, not just the audio URL. An audit record should answer five questions later: which normalized report was submitted, which voice and locale passed, which policy version made the decision, when the probe was last valid, and whether a person approved the result. A content hash links the record to the exact text without copying sensitive descriptions into every log line.

When a report is rejected, return a useful next action. “Voice is not allowed for en-US” can route to a catalog fix. “Text exceeds 2,000 characters” can route to summarization. “Probe expired after adapter upgrade” can enqueue a fresh probe. Those are operational states, not generic 500 errors.

The durable rule is to fail before synthesis and to make every exception visible to the queue owner. That keeps audio generation predictable while leaving room to spend extra latency where a wrong spoken token can delay a truck.

## References

- https://platform.openai.com/docs/guides/batch
- https://docs.aws.amazon.com/polly/latest/dg/voicelist.html
- https://cloud.google.com/text-to-speech/docs/voices
- https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support
- https://www.rfc-editor.org/rfc/rfc5646
