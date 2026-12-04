# From “Cancel” to Verified State: Engineering an MCP Task-Cancellation Contract

**Sami Halawa Ribas** · 4 December 2026

## The problem

A long-running agent tool can continue after its caller asks to cancel it. A UI that collapses the request, acknowledgement, task state and external side effect into one boolean can tell users that work stopped when the protocol does not support that conclusion. The issue becomes more serious when a worker considers retrying a write after a timeout.

## Research and engineering contribution

I directed a focused review of the MCP Tasks core specification dated 25 November 2025 and the Tasks extension dated 28 July 2026. They differ materially: the core contract returns a cancelled task state before responding, while the extension returns an empty acknowledgement and explicitly permits eventual consistency and cooperative cancellation.

The resulting engineering contribution is a version-aware client contract and a dependency-free conformance fixture. It separates cancellation request state from task execution state and keeps external effect evidence separate again.

## Implementation

The reference package contains:

- `conformance.py`: deterministic 12-scenario matrix generator and four assertions.
- `conformance-matrix.csv`: generated case-by-case client expectations.
- `fixture-summary.json`: fixture scope and explicit non-measurements.
- `paper.md`: full technical report and source references.
- `citation.bib`: machine-readable citation metadata.

Run:

```bash
python3 conformance.py
```

The script uses only the Python standard library. It does not call an LLM, MCP server or external service.

## Evidence and outcomes

The fixture executed successfully on 4 December 2026: 12 normative scenario rows were generated and all four assertions passed. The assertions cover complete scenario enumeration, terminal-state rejection in the core profile, non-equivalence of extension acknowledgement and stopped execution, and safe handling of lost acknowledgements.

These are results of a deterministic specification-derived fixture. They are not measurements of deployed server conformance, production reliability, model behaviour, throughput, latency or duplicate side effects.

## Operational pattern

For a production FastAPI or LangGraph worker, persist the negotiated task profile, task ID, original operation identity, idempotency key, cancellation request outcome, last observed task state and target-side receipt. On an extension acknowledgement, say “cancellation acknowledged,” not “task stopped.” On transport loss, retain the task identity and reconcile; do not replay the original side-effecting call.

This pattern complements existing agent observability: traces explain the tool-call lifecycle, while an authoritative operation ledger establishes whether an external business effect actually committed.

## Boundaries

This work is a protocol interpretation and reference fixture, not a deployed product feature or a claim that Sami's existing production systems already implement this state machine. The next validation step is interoperability testing against independently implemented MCP servers for both protocol profiles.

## Citation

Halawa Ribas, S. (2026). *Cancellation Is Not Completion: A Version-Aware Client Contract for MCP Tasks*. Technical report, v1.0. GitHub repository: https://github.com/samihalawa/research-publications/tree/main/mcp-task-cancellation-contract
