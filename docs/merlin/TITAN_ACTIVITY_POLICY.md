# Titan protection requirement for Merlin

**Operator instruction recorded December 5, 2026, America/Phoenix:** require
Titan protection for business information and all Merlin activity.

**Current status: requirement recorded; global runtime enforcement unverified.**
The inspected source and the synthetic evidence do not qualify a deployed Titan
route for business use. This document does not activate encryption, change a
service configuration, or attest that all Merlin traffic is protected.

## Required workflow behavior

Before an operation handles real business information or content-bearing Merlin
activity, identify the intended route and obtain current evidence that Titan
protection is active and qualified for that operation. The requirement covers
inputs, outputs, conversations, research payloads, tool exchanges, stored
artifacts, logs, backups, and synchronization wherever they carry that content.
Verify the actual operation, rather than relying on a feature name, model
response, configuration label, or earlier unrelated test.

If the protection route is missing, unverified, unavailable, or no longer
qualified, **stop that protected operation**. Report the unmet requirement and
the next verification needed. Do not silently fall back to an unprotected route,
send business content to a public research provider, or label existing traffic
as Titan-protected without evidence.

The operator's current test request permits synthetic qualification experiments,
public-source research for qualification, and minimal status/control checks
without real business content. These activities must retain their bounded scope
and must not be represented as proof of full protection.

## Evidence required before an activation claim

A future activation claim needs evidence tied to the actual deployed revision,
the intended business entry point, the applicable operating configuration, and
the result of testing that route with synthetic records. Coverage must identify
the activities protected and those still blocked. An unavailable protection
route must prevent protected work from continuing.

The current evidence contains separate local experiments. Their passes do not
establish that hosted Merlin uses the tested protection or that every content
path is covered. The available hosted connector did not expose a control for
applying or independently verifying a global Titan requirement during this work.

## Enforcement boundary

Repository agents that load `AGENTS.md` must follow this workflow requirement.
The operator's personal Merlin workflow instructions also carry the requirement.
Neither mechanism establishes a runtime control in an independently running
Merlin host, browser, connector, service, or runner. Read the current deployment
evidence before reporting such enforcement.

While this PR remains unmerged, other chats must read its branch or commit
explicitly; the default branch does not acquire these instructions automatically.

## Public evidence and continuation

Use the [evidence index](../evidence/merlin-business-titan-20261205/README.md) for
results and outstanding checks. Publish high-level outcomes and limitations for
this request. Keep Titan implementation details, source, raw traffic, secrets,
and business records out of the public PR.

The next qualification task is to identify and verify the intended business
entry point against an actual Titan-protected deployment using synthetic data.
Until that succeeds, retain the unqualified production status and the workflow
block on real business content.
