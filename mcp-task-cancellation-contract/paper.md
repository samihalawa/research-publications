# Cancellation Is Not Completion: A Version-Aware Client Contract for MCP Tasks

**Sami Halawa Ribas**  
Independent Researcher, Madrid, Spain  
ORCID: https://orcid.org/0009-0002-2021-1983

Version 1.0 · 4 December 2026 · Technical report / specification analysis

## Abstract

Long-running tool calls create a dangerous ambiguity: a client can request cancellation, receive an acknowledgement, and still have no evidence that the underlying operation stopped. The ambiguity is not merely an implementation bug. Two published Model Context Protocol (MCP) task contracts define materially different cancellation semantics. The MCP core specification dated 25 November 2025 requires a receiver to transition a validly cancelled task to `cancelled` before responding, and to reject cancellation of an already terminal task. The MCP Tasks extension dated 28 July 2026 instead defines an empty acknowledgement, explicitly makes cancellation cooperative and eventually consistent, and permits the task to finish in another terminal state after acknowledgement. A client that treats both responses as proof of stopped execution is therefore incorrect for the extension.

This report contributes a version-aware cancellation contract, a 12-row normative scenario matrix, and an executable fixture that turns the textual requirements into reviewable client expectations. The central design distinction is between *cancellation request state* and *task execution state*. An acknowledgement proves that the cancellation request was acknowledged; it does not, under the extension, prove that execution stopped, side effects were rolled back, or a terminal `cancelled` state will ever be observed. For uncertain or lost responses, clients should retain task identity and reconcile when the protocol permits; they must not replay the original side-effecting tool call merely because cancellation outcome is unknown.

The contribution is a source-grounded engineering interpretation, not a server-conformance benchmark. No live MCP servers, language models, or production workloads were tested.

**Keywords:** Model Context Protocol, MCP Tasks, cancellation, agent reliability, tool calling, distributed systems, state machines, reconciliation

## 1. Problem and contribution

Agent runtimes increasingly invoke tools that outlive one request-response round trip: deployments, exports, batch jobs, database operations and external API workflows. A cancellation button is useful only if the caller understands what the response means. If the client collapses “cancel requested,” “cancel acknowledged,” “execution stopped,” and “side effect reversed” into one boolean, it can misreport task state or trigger unsafe recovery.

This is related to, but distinct from, the duplicate-side-effect problem studied in recent agent research. Work on exactly-once tool effects demonstrates that model, harness and tool-contract responsibilities differ under acknowledgement loss and late commits [4]. The present report narrows the question to a concrete protocol boundary: what may an MCP client infer from `tasks/cancel` under two task contracts?

The contributions are:

1. A direct normative comparison of the MCP core Tasks specification (2025-11-25) and the MCP Tasks extension (2026-07-28), scoped to cancellation and its client-visible result.
2. A two-axis state model that keeps the caller's cancellation request separate from the task's execution status.
3. A 12-case scenario matrix covering two contract profiles, three execution races, and received/lost acknowledgements.
4. An executable, dependency-free fixture that generates the matrix and checks four safety invariants.
5. A recovery pattern for agent runtimes that prevents a cancellation timeout from becoming an unsafe replay of the original write.

This is a specification analysis and engineering methods report. It does not claim that all MCP implementations behave this way, nor that the proposed pattern has been validated against a deployed server.

## 2. Source and version scope

The core Tasks specification introduces task-augmented requests as durable state machines. Its cancellation requirements say that a receiver must reject cancellation for tasks already in `completed`, `failed` or `cancelled` with JSON-RPC error `-32602`; for a valid cancellation it should attempt to stop execution and must transition the task to `cancelled` before sending the response; and a cancelled task must remain cancelled even if execution continues or fails [1].

The later Tasks extension uses a different response contract. A successful `tasks/cancel` returns an empty acknowledgement. Cancellation is explicitly eventually consistent: the observable status may remain non-terminal after the acknowledgement and may ultimately become `completed`, `failed` or `cancelled` if work finishes before cancellation takes effect. Cancellation is cooperative; the server is not obligated to stop the work, and eventual transition to `cancelled` is not guaranteed. The extension further says clients need not poll again after sending cancellation [2].

These documents are treated as distinct protocol profiles, not silently merged into a single universal rule. The report does not establish a formal supersession relationship for every implementation or deployment. Implementations must identify which profile they actually negotiate or implement and test against that contract.

## 3. Normative comparison

| Concern | MCP core 2025-11-25 | Tasks extension 2026-07-28 | Client consequence |
| --- | --- | --- | --- |
| Successful cancel response | A task object with status `cancelled` | Empty acknowledgement | Response parsing must be profile-aware |
| Cancellation timing | Status transitions before response | Eventually consistent | Ack does not imply stopped work in extension |
| Work still running after ack | Task remains `cancelled` even if execution continues | Observable status may remain working | Execution and protocol status are separate dimensions |
| Completion wins race | Cancellation of terminal task must be rejected | Work may reach another terminal state before cancellation takes effect | Do not overwrite a terminal result with a cancellation label |
| Poll after ack | Response itself carries cancelled state; task retention may be short | Client need not poll again | A client that requires final execution evidence needs an application-level reconciliation path |
| External side effects | No rollback guarantee | No rollback guarantee | Neither contract proves compensation or reversal |

The most consequential difference is not a field rename. It changes the epistemic meaning of a successful response. In the core profile, the response asserts a protocol state transition. In the extension, the response acknowledges an intent while the execution state may still be unresolved.

## 4. A two-axis client model

A robust client should not store a single `cancelled: bool`. It should model at least two independent dimensions.

**Cancellation request state**

- `not_requested`
- `requested`
- `acknowledged`
- `response_unknown`
- `rejected`

**Task execution state**

- `working`
- `input_required`
- `completed`
- `failed`
- `cancelled`
- `unknown_or_expired`

The dimensions answer different questions. “Acknowledged” is about the cancellation RPC. “Completed” is about task execution. A successful cancel acknowledgement under the extension can coexist with `working`, `completed`, `failed` or `cancelled`. A timeout can coexist with any of them because the response may have been lost after the server processed the request.

A third application-level dimension may be needed for consequential tools: **effect state** (`not_observed`, `committed`, `compensated`, `unknown`). MCP task status does not establish whether an external payment, deployment, message or database mutation has been committed or reversed. That requires the tool's own receipt, idempotency contract, or authoritative read-back.

## 5. Proposed recovery algorithm

The client records the task ID and original operation identity before requesting cancellation. It then:

1. Marks the cancellation request `requested`; it does not change task execution state.
2. Sends `tasks/cancel` once.
3. On a core-profile task response, validates the returned status and records the protocol state. A terminal-state rejection is preserved as a rejection, not converted to cancellation.
4. On an extension-profile empty acknowledgement, records `acknowledged` only. It does not report “stopped,” “cancelled,” or “rolled back.”
5. On timeout or connection loss, records `response_unknown`. It does not resend the original tool call and does not infer that cancellation succeeded or failed.
6. If the profile and server retention rules allow, reconcile using the task ID and `tasks/get`. If the extension client has discarded task state as permitted by the specification, use an application-owned operation ledger or the target service's authoritative status/read-back endpoint.
7. For side-effecting operations, use a stable idempotency key and target-side deduplication where supported. Reconciliation must precede any retry that could create a second effect.

This algorithm deliberately distinguishes protocol conformance from business-operation recovery. A task may be cancelled while an external effect has already committed. Conversely, a task may complete after a cancellation acknowledgement. A cancellation RPC is not a transaction rollback API.

## 6. Normative scenario fixture

The included `conformance.py` enumerates 12 cases: two protocol profiles × three execution races (still working, completion before cancellation is processed, failure before cancellation is processed) × two transport outcomes (acknowledgement received or lost). It emits `conformance-matrix.csv` and `fixture-summary.json`.

Four assertions check: (a) all 12 combinations exist exactly once; (b) the core profile rejects cancellation of terminal tasks with `-32602`; (c) the extension's empty acknowledgement is never interpreted as proof that execution stopped; and (d) a lost acknowledgement never authorizes replay of the original write.

The fixture ran successfully under Python 3. It generated 12 rows and passed all four assertions. This is a deterministic check of the authored normative mapping, not a measurement of protocol implementations. The output explicitly lists server conformance, model behaviour, production incidence, latency and duplicate side effects as not measured.

## 7. Engineering implications for agent runtimes

An orchestration layer such as LangGraph or a FastAPI worker should persist task identity and cancellation-request state independently from its node/run status. The durable record should include: protocol profile/version; server identity; task ID; original tool-call identity; idempotency key (if applicable); cancellation request timestamp; response outcome; last observed task status; and target-side effect receipt.

The user interface should use precise labels:

- “Cancellation requested” while the RPC is in flight.
- “Cancellation acknowledged” for an extension empty acknowledgement.
- “Task marked cancelled” only after observing that task state or receiving the core-profile cancelled task response.
- “Operation outcome unknown” after transport loss.
- “External effect confirmed” only after target-side evidence.

Tracing should record the request and response separately from subsequent task status observations. OpenAI's Agents SDK documentation describes traces spanning model calls, tool calls, handoffs, guardrails and custom spans, which provides a useful place to preserve this lifecycle evidence [3]. Trace records are diagnostic evidence, not a substitute for an authoritative business ledger.

## 8. Limitations

This report compares two normative documents and derives client expectations. It does not survey deployed MCP servers, test interoperability, or establish which profile is dominant. The 12-row fixture is an exhaustive enumeration of the selected dimensions, not a statistical sample. The recovery algorithm is a design proposal; no FastAPI, LangGraph or cloud deployment was performed for this report. Side-effect compensation, idempotency-key retention, task expiry and authorization semantics require service-specific analysis beyond the cancellation passages compared here.

The cited 2026 exactly-once study [4] is closely related. This report does not claim novelty for the general observation that cancellation and retries can duplicate effects. Its narrower contribution is the explicit client interpretation of two MCP cancellation profiles and a compact conformance artifact.

## 9. Conclusion

A cancellation acknowledgement and a stopped operation are different facts. MCP's core Tasks profile and the later Tasks extension make that distinction at different protocol layers. Clients that need reliable agent operations should preserve protocol version, cancellation-request outcome, task execution status and external effect evidence as separate state. The practical rule is simple: never replay a side-effecting tool call because a cancellation response was lost, and never tell a user that an extension task stopped merely because the cancellation RPC was acknowledged.

## Availability and declarations

- **Author:** Sami Halawa Ribas.
- **Affiliation:** Independent Researcher, Madrid, Spain.
- **ORCID:** 0009-0002-2021-1983.
- **Author contribution:** Research question and engineering scope directed by the author; the AI assistant performed source synthesis, authored the initial fixture and manuscript, and executed the deterministic checks under the author's direction.
- **AI assistance:** Used for literature search, manuscript drafting, code generation and test execution. No human peer review is claimed.
- **Funding / conflicts:** No external funding or competing interest is declared for this report.
- **Ethics:** No human participants, personal data or clinical records were used.
- **Data/code:** All report-specific source and generated normative fixtures are included in this repository directory. The fixture uses only the Python standard library.
- **Status:** Technical report; not peer reviewed.

## References

[1] Model Context Protocol contributors. *Tasks — MCP Specification, 2025-11-25*. https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/basic/utilities/tasks.mdx

[2] Model Context Protocol contributors. *Tasks — MCP Tasks Extension, 2026-07-28*. https://github.com/modelcontextprotocol/ext-tasks/blob/main/specification/2026-07-28/tasks.md

[3] OpenAI. *Integrations and observability — Agents SDK documentation*. https://developers.openai.com/api/docs/guides/agents/integrations-observability

[4] Li, J. (2026). *Where Does Exactly-Once Live? Model, Harness, and Tool-Contract Effects on Duplicate Side Effects in LLM Agents*. arXiv:2609.29095. https://arxiv.org/abs/2609.29095

[5] Xu, S. (2026). *Idempotency Is Not Recovery: A Fault-Injection Study of Language-Model Agent Tool Actions*. arXiv:2611.23353. https://arxiv.org/abs/2611.23353
