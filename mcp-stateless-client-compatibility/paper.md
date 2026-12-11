# Migrating MCP Clients Across the 2025-11-25 and 2026-07-28 Protocol Generations: A Compatibility Contract for Stateless Tool Execution

**Sami Halawa Ribas**  
Independent Researcher, Madrid, Spain  
Version 1.0 · 11 December 2026  
Status: source-grounded technical report; not peer reviewed

## Abstract

The Model Context Protocol (MCP) changed materially between its 2025-11-25 and 2026-07-28 specification generations. The later generation moves toward a stateless protocol core, adds multi-round-trip requests and header-based routing, formalizes extensions, and changes the placement and lifecycle of long-running Tasks. These changes create a migration problem that is easy to underestimate: a client can remain syntactically capable of issuing tool calls while being semantically incompatible with a server's negotiated protocol generation, routing model, extension set, or authorization requirements.

This report develops a version-aware compatibility contract for MCP clients. It contributes (1) a capability inventory that separates protocol-version support from optional feature and extension support; (2) a negotiation and routing decision procedure; (3) a migration matrix for clients moving from the 2025-11-25 generation to 2026-07-28; (4) explicit fail-closed rules for authorization, header routing, and unsupported extension semantics; and (5) a conformance test plan designed for Python/FastAPI and LangGraph deployments. The work is a specification analysis and engineering method, not an empirical benchmark. No production telemetry or interoperability experiment is claimed.

## 1. Introduction

MCP is increasingly used as an integration substrate for agents that invoke external tools, retrieve resources, and delegate work. The protocol's operational surface is no longer just a JSON-RPC method name plus arguments. It includes version negotiation, transport behavior, authorization discovery, capabilities, routing context, and optional extensions. A client that treats protocol version as a cosmetic label risks confusing syntactic compatibility with semantic compatibility.

The 2026-07-28 specification is especially consequential. Its release notes describe a stateless core, multi-round-trip requests, header-based routing, cacheable list results, authorization hardening, a formal extension framework, and updated Tier 1 SDKs [1]. The release candidate notes explain that Tasks, previously experimental in the 2025-11-25 core, graduated into an extension with a redesigned lifecycle; the extension uses server-directed task creation and client-driven get/update/cancel operations [2]. The TypeScript SDK roadmap also documents a v2 line aligned with the 2026-07-28 specification and notes that its v1 line remains tied to 2025-11-25 [3].

These are not interchangeable implementation details. They alter assumptions about session state, request continuation, task tracking, and SDK feature coverage. This report asks: what minimum client contract prevents a production agent from silently downgrading semantics while migrating between these generations?

## 2. Scope and contribution

The analysis is limited to the public protocol and SDK material cited here. It does not claim that every deployed MCP server has migrated, nor does it test any vendor implementation. The contribution is a practical migration contract rather than a new protocol proposal.

The central distinction is between four independent dimensions:

1. **Protocol generation** — the negotiated specification semantics.
2. **Core capabilities** — features advertised and supported by the peer.
3. **Extension capabilities** — separately identified optional behaviors, including Tasks.
4. **Transport and authorization context** — the mechanism by which requests are routed and authenticated.

A client must not infer one dimension from another. In particular, supporting a protocol version does not prove support for an extension, and receiving a valid JSON-RPC response does not prove that the request was routed or authorized under the intended context.

## 3. Related work and specification changes

### 3.1 Version 2025-11-25

The 2025-11-25 release added experimental Tasks support to the core specification, among other changes. The changelog records OAuth discovery improvements, incremental scope consent, URL-mode elicitation, sampling tool support, and Tasks for durable requests [4]. The existence of a core Tasks feature in this generation is a migration concern because the later design intentionally relocates Tasks into an extension.

### 3.2 Version 2026-07-28

The official release announcement lists a stateless protocol core, multi-round-trip requests, header-based routing, cacheable list results, authorization hardening, a formal extension framework, and updated Tier 1 SDKs [1]. The 2026-07-28 basic specification also reserves and revises certain error-code semantics; clients must distinguish protocol errors from local implementation errors and preserve compatibility with older peers where the specification requires it [5].

### 3.3 Tasks redesign

The release-candidate migration note states that Tasks graduated from experimental core functionality into an extension. The new lifecycle uses a task handle returned from tool invocation, followed by client-driven task operations; task creation is server-directed, and the previous list operation is removed because it could not be safely scoped without sessions [2]. This is a semantic migration, not merely a renamed endpoint.

### 3.4 Production evaluation implications

Recent work on production agents reports reliability as a leading development challenge and finds that deployed systems frequently rely on controllable, short workflows and human evaluation [6]. Research on agentic tool-calling evaluation further identifies sensitivity to seemingly small implementation choices such as prompts, seeds, multi-turn templates, and history handling [7]. This motivates treating protocol compatibility as an explicit test dimension rather than relying on end-to-end task success alone.

## 4. Method: specification-diff engineering

This report applies a reproducible document-analysis method:

1. Identify the two protocol generations and their official changelog/release documents.
2. Extract changes that alter client-visible behavior, state assumptions, routing, authorization, or extension boundaries.
3. Classify each change as negotiation, capability, transport, authorization, lifecycle, or SDK-support concern.
4. Derive a client-side invariant for each class.
5. Convert each invariant into a migration test with an observable pass/fail condition.

This is a qualitative specification-diff method. It does not use a corpus of server implementations, synthetic performance scores, or measured deployment failures. The output is a proposed engineering contract whose conformance should be evaluated against actual servers before production adoption.

## 5. The compatibility contract

### 5.1 Maintain a four-part peer profile

For every remote MCP endpoint, persist a peer profile containing:

- negotiated protocol version;
- transport and routing mode;
- core capabilities;
- explicitly negotiated or advertised extensions;
- authorization issuer/resource metadata and granted scopes;
- SDK implementation and version;
- last successful initialization and conformance timestamp.

Do not compress this into a single boolean such as `mcp_supported`. A peer can support the 2026-07-28 core while not supporting Tasks, or support an older generation with its own core Tasks behavior.

### 5.2 Negotiate before enabling features

The client must complete initialization and protocol-version negotiation before enabling version-dependent behavior. If the negotiated version is unknown or unsupported, fail closed for operations whose semantics depend on that version. A fallback is permitted only when the older behavior is explicitly specified and the operation remains semantically equivalent.

The client should expose the negotiated version and capability profile to the application layer. An agent planner must not independently guess which operations are available based on tool names or historical observations.

### 5.3 Treat extensions as separately gated contracts

The Tasks extension must be represented independently of core version support. The client should:

- detect whether the peer advertises the relevant extension;
- verify that the SDK version implements the extension lifecycle;
- use task handles only when the extension is available;
- reject unsupported task operations rather than silently translating them to an older lifecycle;
- preserve the task identifier and peer identity across polling and cancellation operations.

A migration adapter may translate an older core Tasks workflow into the new extension model only when it can preserve the observable lifecycle guarantees. Otherwise it must expose a compatibility error and require an explicit deployment decision.

### 5.4 Bind routing and authorization to the request

Header-based routing and authorization metadata must be treated as part of request identity. A client should construct the outbound request from a typed context object rather than from mutable global headers. The context should include endpoint identity, negotiated protocol version, routing headers, authorization audience/resource, and trace identifier.

For pooled HTTP clients, per-request routing and authorization headers must not leak between tenants or endpoints. A request lacking required routing context must be rejected before transmission. An authorization failure must not trigger an automatic retry with broader credentials or a different resource audience.

### 5.5 Separate remote protocol errors from local failures

The application should retain provenance for errors: remote protocol response, transport failure, timeout, local validation error, authorization failure, or SDK incompatibility. This distinction is essential for retries and user-facing explanations. A local timeout is not evidence that the remote operation did not execute; similarly, a valid protocol error must not be rewritten as a generic transport failure.

### 5.6 Cache only under the protocol's stated conditions

Where list results are cacheable, the cache key must include all context that can change the result: endpoint, principal/authorization scope, negotiated version, relevant routing headers, and capability profile. Cache invalidation must occur when any of these inputs changes. Cross-tenant reuse is prohibited unless the protocol and application explicitly establish that the data is public and context-independent.

## 6. Migration matrix

| Concern | 2025-11-25 generation | 2026-07-28 generation | Required client action |
|---|---|---|---|
| Core model | Session-oriented assumptions remain common | Stateless core direction | Remove hidden dependence on server session continuity |
| Multi-round-trip | Earlier interaction model | Explicit multi-round-trip request support | Persist request/continuation context explicitly |
| Routing | Earlier transport conventions | Header-based routing support | Bind routing headers per request |
| Lists | Earlier list behavior | Cacheable list results | Scope cache keys and invalidation |
| Tasks | Experimental core feature | Separate extension with redesigned lifecycle | Gate by extension support; do not assume equivalence |
| Authorization | Prior discovery/consent model | Additional OAuth/OIDC hardening | Validate issuer/resource and scope context |
| SDK | v1.x generation | v2.0.0 line | Pin SDK and protocol profile together |

The table is a summary for migration planning, not a complete normative restatement of either specification.

## 7. Reference implementation pattern for Python services

A FastAPI gateway or LangGraph tool node should use an explicit peer-profile object and a single compatibility gate:

```python
from dataclasses import dataclass
from typing import FrozenSet

@dataclass(frozen=True)
class PeerProfile:
    endpoint_id: str
    protocol_version: str
    capabilities: FrozenSet[str]
    extensions: FrozenSet[str]
    sdk_version: str
    auth_resource: str

def require_feature(peer: PeerProfile, feature: str) -> None:
    if feature not in peer.capabilities and feature not in peer.extensions:
        raise RuntimeError(
            f"Peer {peer.endpoint_id} does not advertise {feature}"
        )

def require_protocol(peer: PeerProfile, allowed: set[str]) -> None:
    if peer.protocol_version not in allowed:
        raise RuntimeError(
            f"Unsupported MCP protocol version: {peer.protocol_version}"
        )
```

This small example illustrates the boundary; it is not a complete MCP SDK implementation. In a production system, profile construction must use actual initialization and authorization results, not manually configured claims. The profile should be immutable for the lifetime of an operation and refreshed when the connection or credentials change.

For LangGraph, the peer profile belongs in explicit graph state or injected runtime context, not in an unscoped module global. A retry node should consult the error provenance and operation idempotency before replaying a tool call. For FastAPI, dependency injection can construct a request-scoped MCP client context, preventing accidental cross-request header reuse.

## 8. Conformance test plan

The following tests are proposed. They are not reported as executed against live MCP servers.

1. **Version negotiation:** unknown version blocks version-dependent operations.
2. **Core/extension separation:** 2026-07-28 core without Tasks extension does not expose task operations.
3. **Legacy Tasks isolation:** a 2025-11-25 peer is routed through an explicit legacy adapter, never silently treated as the new extension.
4. **Header isolation:** concurrent requests to two endpoints cannot exchange routing or authorization headers.
5. **Issuer/resource validation:** mismatched authorization issuer or resource is rejected.
6. **Scope escalation:** authorization failure does not trigger a retry with broader scopes.
7. **Cache isolation:** results from one principal or routing context are not returned to another.
8. **SDK mismatch:** unsupported SDK/protocol combinations are blocked at startup.
9. **Error provenance:** remote protocol errors, local timeouts, and transport failures remain distinguishable.
10. **Restart recovery:** persisted operation context is sufficient to resume only those multi-round-trip operations whose semantics permit resumption.
11. **Extension downgrade:** loss of extension support during reconnection produces an explicit compatibility transition.
12. **Observability:** logs include protocol version, peer identifier, extension set, trace ID, and error class without recording bearer tokens or secret headers.

## 9. Discussion

The key operational risk is semantic downgrade. A system may appear healthy because initialization succeeds and simple tools respond, while advanced operations use assumptions from an older generation. The four-part peer profile makes that downgrade visible and testable.

A second risk is accidental state reintroduction. Stateless protocol direction does not eliminate application state; it makes the client responsible for managing the state it needs. In agent systems, that state should be explicit, scoped, and durable where required. It should not be hidden in process globals, HTTP connection defaults, or implicit conversation history.

A third risk is extension ambiguity. Extensions are an interoperability boundary. A client should not infer extension support from a protocol version or from a server's unrelated capabilities. The Tasks redesign demonstrates why extension support needs its own lifecycle tests.

Finally, protocol conformance and task success are different measures. An agent can complete a business task despite an unsafe fallback, and a protocol-conformant client can still make poor planning decisions. Production evaluation should measure protocol behavior, authorization isolation, retry correctness, and task-level outcomes separately.

## 10. Limitations

This report is based on public specification, release, SDK, and research documents available on 11 December 2026. It is not a formal standards interpretation, security audit, or empirical interoperability study. No deployed systems, customer data, or production metrics were examined. The reference code is illustrative and does not replace a maintained MCP SDK. The migration matrix omits details that are not material to the client contract described here. Implementers must verify the exact normative text and SDK support for the versions they deploy.

## 11. Conclusion

MCP migration should be treated as a compatibility-contract change, not a dependency bump. Production clients should track protocol generation, core capabilities, extensions, and transport/authorization context independently; gate features on negotiated support; scope routing and cache state per request; and test downgrade behavior explicitly. This approach gives Python/FastAPI and LangGraph systems a practical path to adopt the 2026-07-28 generation without silently importing assumptions from the earlier session-oriented and experimental-Tasks model.

## References

[1] Model Context Protocol maintainers. “The 2026-07-28 Specification.” 28 July 2026. https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/blog/content/posts/2026-07-28-spec-ga/index.md

[2] Model Context Protocol maintainers. “The 2026-07-28 Specification Release Candidate.” 21 May 2026. https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/blog/content/posts/2026-05-21-mcp-2026-07-28-rc.md

[3] Model Context Protocol TypeScript SDK maintainers. “ROADMAP.md.” https://github.com/modelcontextprotocol/typescript-sdk/blob/main/ROADMAP.md

[4] Model Context Protocol maintainers. “2025-11-25 Changelog.” https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-11-25/changelog.mdx

[5] Model Context Protocol maintainers. “2026-07-28 Basic Specification.” https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/index.mdx

[6] Pan, M. et al. “Measuring Agents in Production.” Proceedings of the 43rd International Conference on Machine Learning, PMLR 306, 2026. https://proceedings.mlr.press/v306/pan26a.html

[7] Liu, T. et al. “On Effectiveness and Efficiency of Agentic Tool-calling and RL Training.” Proceedings of the 43rd International Conference on Machine Learning, PMLR 306, 2026. https://proceedings.mlr.press/v306/liu26de.html

## Declarations

**Authorship:** Sami Halawa Ribas. No co-authors are claimed.  
**Affiliation:** Independent Researcher, Madrid, Spain.  
**Funding:** No external funding declared for this report.  
**Conflicts of interest:** No conflicts declared.  
**Ethics/data:** No human-subject research or private datasets were used.  
**AI assistance:** AI tools assisted with literature discovery, drafting, and editorial structuring. The author is responsible for checking the sources, claims, and final text.  
**Peer review:** Not peer reviewed.  
**License:** CC BY 4.0 is proposed for this original report and accompanying materials, subject to repository license confirmation.  
