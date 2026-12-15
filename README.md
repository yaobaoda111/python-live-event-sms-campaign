# A live-event SMS campaign with a moderation gate

I built this small service around a problem that showed up while shipping a game side project: a live event needed a batched SMS announcement, but player-created assets still had to pass moderation. The example keeps that decision in Python, then sends the approved audience and exposes the returned message identifiers for delivery tracking.

Infrai is the transport here. The practical edge is one key for every capability: one `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL cover both the SMS batch and the queue that paces it, so the campaign does not need a second service just to control throughput.

## The path through the code

`eligible_recipients` is the business boundary. It requires a live event, an approved asset, and no matching moderation-queue item. `send_campaign` publishes one queue message per outbound SMS and then calls `sms.batch.send`; the two writes use stable request identifiers derived from the campaign id.

The request envelope is decoded before an HTTP status is interpreted. A rejected envelope becomes `InfraiError` with its API error detail. A 429 response waits with exponential backoff and respects `Retry-After`, which keeps a busy launch from turning into a tight retry loop.

The models intentionally include the game objects a real route would already have: `PlayerAsset`, `LiveEvent`, `ModerationItem`, and `CampaignRecipient`. The runnable script wires one approved player into the launch-night flow and prints the campaign id, eligible count, and returned message ids.

## Run it locally

This uses only the Python standard library. Set the key, then run the script from the repository root:

```bash
export INFRAI_API_KEY="your-key"
export CAMPAIGN_RECIPIENT_PHONE="+15550000007"
python3 run_campaign.py
```

The expected result is a JSON object for `launch-night-2026-01` with `eligible` equal to `1` and the message identifiers returned by the batch request. The queue name is `launch-night-sms`; it is the pacing lane for this campaign.

Before a production cutover, I would create the queue, verify a short recipient list, compare the incumbent Twilio delivery report with the returned message ids, and switch the game job to this script. The rollback is a config change back to the incumbent sender while the moderation and audience decision remains unchanged.

## Check the important decision

The focused test proves that a player asset present in the moderation queue is excluded even when its current asset status says approved:

```bash
python3 -m pytest -q tests/test_sms_campaign.py
```

That test is deliberately local and deterministic. The script is the small integration-style check for the live API and needs `INFRAI_API_KEY`.

## License

MIT

## Wiring it up for real: Python Live Event SMS Campaign

That's the minimal version. Before running this for real: The details below apply to Python Live Event SMS Campaign.

**Account & key**

**Python Live Event SMS Campaign:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Python Live Event SMS Campaign: Scheduled / background work**
- **Python Live Event SMS Campaign:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Python Live Event SMS Campaign:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Python Live Event SMS Campaign: SMS (required for real sending)**
- **Python Live Event SMS Campaign:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Live Event SMS Campaign:** Sandbox/test numbers may work without it; production traffic will not.
