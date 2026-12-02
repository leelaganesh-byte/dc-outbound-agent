# DC Outbound Agent

Production-grade AI outbound calling agent for India — built for Digital Catalyst.

## What it does

- **Mode A — Instant callback**: GHL form submit → instant outbound call within 30 seconds
- **Mode B — ICP Campaign**: Upload PDF + lead CSV → automated calling campaign

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI + uvicorn |
| LLM | Gemini Flash (primary) → Groq (auto-failover) |
| STT / TTS | Sarvam AI (saarika:v2 / bulbul:v2) |
| Telephony | Plivo (Indian in-country routing) |
| CRM | GoHighLevel v2 API |
| DB | SQLite (dev) / PostgreSQL (prod) |
| Compliance | TRAI 2026, DNC, calling hours 09:00–21:00 IST |

## Quick start

```bash
cp .env.example .env
# Edit .env — set GEMINI_API_KEY, GROQ_API_KEY, SARVAM_API_KEY, PLIVO_*, GHL token
# Leave DRY_RUN=true until all keys are verified

pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Safety defaults

- `DRY_RUN=true` — no real calls placed until explicitly disabled
- `CALLING_PAUSED=false` — global kill switch
- Calling hours 09:00–21:00 IST enforced at every entry point
- LLM never receives phone number, email, or full name — first name only

## Run tests

```bash
pytest tests/test_llm_router.py -v     # Phase 2 acceptance test
pytest tests/ -v                        # All tests
```

## Add a new client

1. Copy `config/clients/digital_catalyst.yaml` → `config/clients/<client>.yaml`
2. Fill in `ghl_location_id`, `calendar_id`, pipeline stage IDs, campaign config
3. Run `python scripts/onboard_client.py --name "Client" --ghl-token "pit-xxx" --location-id "abc" --config-path config/clients/<client>.yaml`

## Webhooks to configure in GHL

| Event | URL |
|---|---|
| Contact Created | `https://<your-domain>/webhook/ghl/contact-created` |
| DNC opt-out | `https://<your-domain>/webhook/dnc` |
| Plivo answer | `https://<your-domain>/webhook/plivo/answer` |
| Plivo status | `https://<your-domain>/webhook/plivo/status` |

## Deploy

```bash
docker-compose up -d
```

See `.env.example` for all configuration options.
