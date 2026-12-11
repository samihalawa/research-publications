# Engineering Case Study: Making MCP Protocol Upgrades Explicit in Production Agent Clients

**Sami Halawa Ribas** · Independent Researcher, Madrid, Spain  
11 December 2026

## Problem

MCP clients are often upgraded as ordinary dependencies. That framing is unsafe when a protocol generation changes session assumptions, request continuation, routing, authorization, and extension boundaries. The 2026-07-28 MCP specification introduces a stateless core direction, multi-round-trip requests, header-based routing, cacheable list results, authorization hardening, and a formal extension framework. Tasks also moved from an experimental core feature into a separate extension with a redesigned lifecycle.

A service may pass a smoke test while still relying on legacy semantics for a long-running operation or leaking request context through shared HTTP client configuration.

## Contribution

I developed a source-grounded compatibility contract and migration method for MCP clients used by Python/FastAPI and LangGraph agent systems. The work is deliberately scoped as a technical report and engineering design, not as a claim of production deployment or measured reliability improvement.

The main contribution is a four-dimensional peer profile that keeps separate:

- negotiated protocol generation;
- core capabilities;
- optional extensions;
- transport, routing, and authorization context.

This avoids the common but invalid shortcut of treating “supports MCP version X” as proof that every feature and extension is available.

## Implementation pattern

The design uses an immutable, request-scoped peer profile. Feature gates check advertised capabilities and extensions independently. Routing headers and authorization audience are attached to a specific endpoint/request context, not mutated on a shared global client. Error handling preserves provenance between remote protocol errors, transport failures, local timeouts, validation errors, and authorization failures.

For LangGraph, the peer profile is explicit graph state or injected runtime context. For FastAPI, it is constructed through request-scoped dependencies. Retry logic must consider idempotency and error provenance rather than replaying every failed tool call.

## Migration checks

The paper defines twelve proposed conformance checks, covering version negotiation, core/extension separation, legacy Tasks isolation, header isolation, issuer/resource validation, scope escalation, cache isolation, SDK mismatch, error provenance, restart recovery, extension downgrade, and secret-safe observability.

These checks are a proposed test plan. They have not been represented as live-server test results.

## Evidence and outcomes

The evidence consists of primary MCP specification and release materials, the official TypeScript SDK roadmap, and 2026 research on production agent reliability and tool-calling evaluation. The report includes a migration matrix and a minimal Python peer-profile example.

No customer systems, production traces, throughput measurements, or reliability deltas were used. The practical outcome is a reviewable design contract and a test plan that engineering teams can implement against their own pinned MCP SDK/server combinations.

## Limitations

The report is a qualitative specification-diff analysis, not a formal protocol interpretation or empirical interoperability benchmark. Implementers must validate the exact normative specification and their deployed SDK/server versions.

## Research paper

See [paper.md](paper.md) and the [research repository](https://github.com/samihalawa/research-publications/tree/main/mcp-stateless-client-compatibility).

## CV / publications citation

Halawa Ribas, S. (2026). *Migrating MCP Clients Across the 2025-11-25 and 2026-07-28 Protocol Generations: A Compatibility Contract for Stateless Tool Execution*. Technical report, version 1.0. https://github.com/samihalawa/research-publications/tree/main/mcp-stateless-client-compatibility

Status: public technical report; not peer reviewed; no DOI assigned.
