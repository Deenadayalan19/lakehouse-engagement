# 05 — Agent Layer: Governed NL Access + The Client Simulator

Two pieces:

1. **genie_mcp/** — natural-language questions answered against the Gold
   layer, governed by Unity Catalog. Preference order (document your actual
   path in ADR-005):
   - Genie space over gold schema, exposed via MCP → best demo
   - Fallback (free tier): MCP tool that executes read-only SQL against a
     SQL warehouse — same governed-access story, one line in the ADR.

2. **client_simulator/** — the memorable one. An agent prompted with THIS
   repo's ADRs + deployed schema, instructed to play a skeptical client
   architect and attack the design. You practice defending your own build.
   Save one full session to transcripts/ — offering the transcript in an
   interview ("here's an AI grilling my architecture, and my answers") is
   the story panels retell.

Security note: the simulator gets read access to docs/schema only.
Governance lives UNDER the agent (UC grants), never inside its prompt.
