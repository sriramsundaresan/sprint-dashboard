# Spike: Azure Foundry BYOD without storing conversation in BYOD Cosmos DB

## Goal
Demonstrate a pattern where:
- Azure Foundry BYOD reads enterprise knowledge from a dedicated BYOD data source.
- Application chat conversation is stored only in a separate Cosmos DB account/container.
- No conversation payload is written into the BYOD Cosmos DB used for retrieval.

## Architecture (separation of concerns)

1. **BYOD Cosmos DB (read-only for app runtime)**
   - Purpose: knowledge chunks/documents used by Azure AI Search / Foundry retrieval.
   - Access mode in app: read-only.
   - Recommended identity permissions: data reader role only.

2. **Conversation Cosmos DB (read-write for app runtime)**
   - Purpose: chat sessions, turns, user context, and feedback.
   - Access mode in app: read/write.
   - Separate account (preferred) or at least separate database/container with strict role separation.

3. **Application flow**
   - User message enters app.
   - App retrieves context through Foundry BYOD pipeline.
   - App writes the chat turn only to the **conversation** container.
   - App returns response to user.

## Why this works

- Foundry BYOD does not require your app to persist conversation in the BYOD store.
- Conversation persistence is an app-level concern and can be routed to your own store.
- Explicit read-only guardrails on BYOD access prevent accidental writes.

## Included demos

- Prompt-agent demo: `/home/runner/work/sprint-dashboard/sprint-dashboard/spikes/prompt_agent_byod_conversation_isolation_demo.py`
  - Builds a Foundry-style prompt agent definition.
  - Uses prompt-agent execution (simulated runtime) for answer generation.
  - Persists chat turns only in conversation store.
  - Blocks writes to BYOD store.
- Basic isolation demo: `/home/runner/work/sprint-dashboard/sprint-dashboard/spikes/byod_conversation_isolation_demo.py`
  - The script simulates:
  - BYOD container as read-only.
  - Conversation container as write-enabled.
  - Retrieval reads from BYOD.
  - Chat turn writes only to conversation store.
  - A forced write to BYOD throws an error.

## How to run the demo

```bash
python /home/runner/work/sprint-dashboard/sprint-dashboard/spikes/prompt_agent_byod_conversation_isolation_demo.py
```

Optional (environment validation for live Foundry wiring):

```bash
AZURE_FOUNDRY_PROJECT_ENDPOINT=<endpoint> \
AZURE_PROMPT_AGENT_NAME=<agent-name> \
python /home/runner/work/sprint-dashboard/sprint-dashboard/spikes/prompt_agent_byod_conversation_isolation_demo.py --live-foundry
```

Expected output:
- Retrieval result from BYOD data.
- Successful conversation turn persistence in conversation store.
- Explicit failure when trying to write into BYOD store.

## Validation checklist for real implementation

- [ ] BYOD identity has no write permission to BYOD Cosmos DB.
- [ ] Conversation identity has write permission only to conversation Cosmos DB/container.
- [ ] App code paths for chat persistence target only conversation store.
- [ ] Audit logs show no upserts/inserts in BYOD container during chat operations.
- [ ] Optional: add policy/monitor alerts for BYOD write attempts.
