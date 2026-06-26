---
name: conversion-audit
description: Walk a SaaS signup/activation flow as a new user and produce a prioritized friction report. Use when asked to audit signup, onboarding, trial-to-paid, or team activation flows.
argument-hint: "<url> [--flow <signup|onboarding|trial-to-paid|team-activation>] [--email <test-email>] [--login <username>] [--password <password>]"
allowed-tools:
  - mcp__playwright__browser_navigate
  - mcp__playwright__browser_screenshot
  - mcp__playwright__browser_click
  - mcp__playwright__browser_type
  - mcp__playwright__browser_wait_for
  - mcp__playwright__browser_evaluate
  - mcp__playwright__browser_network_requests
  - mcp__playwright__browser_take_screenshot
  - Write
  - Read
  - Bash
---

<objective>
Walk a SaaS signup/activation flow end-to-end as a first-time user, capture evidence at each step, identify friction patterns, measure time-to-first-value, and produce a ranked friction report with conversion impact estimates.
</objective>

<context>
User input: $ARGUMENTS

**Arguments:**
- `<url>` — Entry point URL (required — the signup/trial/landing page). If missing, ask before proceeding.
- `--flow <type>` — Flow type hint: `signup`, `onboarding`, `trial-to-paid`, `team-activation` (default: infer from URL/page)
- `--email <addr>` — Test email to use (default: generate a throwaway address pattern like `audit+<timestamp>@mailinator.com`)
- `--login <username>` — Username/email to use when logging into an existing account (skips signup, jumps straight to post-login flow)
- `--password <password>` — Password for the account specified by `--login`

**Login mode:** If both `--login` and `--password` are provided, skip the signup portion of the flow. Navigate to the product's login page, authenticate with the provided credentials, and begin the audit from the post-login state (onboarding, dashboard, first-value flow). Record "Login provided — signup steps skipped" in the report header.

**Anti-patterns to flag:**
- Forced credit card before trial value
- Ambiguous or hidden pricing
- Unclear value proposition on landing/signup page
- Broken or missing email verification flow
- Team-invite dead ends (invite sent but no clear next step)
- Empty-state traps (logged in, blank dashboard, no guidance)
- "Where do I start?" moments after first login
- Excessive required fields on signup
- Social proof or trust signals absent at high-anxiety moments
- No progress indicator in multi-step flows
</context>

<process>

## Step 1: Parse Arguments & Setup

Extract from `$ARGUMENTS`:
- **URL** — required entry point
- **Flow type** — from `--flow` flag or infer later
- **Test email** — from `--email` or generate: `audit+<unix-timestamp>@mailinator.com`
- **Login** — from `--login` flag (optional; if provided, skip signup and authenticate instead)
- **Password** — from `--password` flag (required if `--login` is provided)

If URL is missing, ask the user and stop.
If `--login` is provided but `--password` is missing, ask for the password before proceeding.

Set audit start time:
```
AUDIT_START=$(date +%s)
```

Initialize step counter and findings list (track in memory as you go).

## Step 2: Open Isolated Browser Session

Launch Playwright in isolated context (fresh profile, no cookies/storage).

**If `--login` and `--password` were provided (existing account mode):**
- Navigate to the entry point URL (or detect the login page if the URL is the product homepage)
- Locate the login form, enter the provided credentials, and submit
- Take a screenshot labeled `step-00-login`
- After successful authentication, take `step-01-post-login` and begin the audit from the logged-in state
- Skip the signup/registration steps in Step 3; start from "First dashboard / home screen"

**If no credentials provided (new user mode):**
- Navigate to the entry point URL
- Take an initial screenshot labeled `step-00-entry`
- Record: page title, primary headline/value proposition, primary CTA text and placement, any friction signals visible before interaction (credit card mention, pricing ambiguity)

## Step 3: Walk the Flow Step by Step

For **each distinct screen/step** in the flow, capture a structured observation block:

```
STEP N — <descriptive name>
  Page title:        <title>
  Primary CTA:       <button/link text>
  Required fields:   <list or "none">
  Optional fields:   <list or "none">
  Time since start:  <seconds elapsed>
  Screenshot:        step-NN-<slug>.png
  Friction flags:    <list any anti-patterns detected, or "none">
  Notes:             <anything surprising or worth calling out>
```

**Flow stages to walk (adapt to what the product actually shows):**

1. **Landing / entry page** — headline, CTA, trust signals, pricing visibility
2. **Signup form** — fields, OAuth options, password requirements, legal copy
3. **Email verification** — is it required immediately? Is the CTA clear? What happens if skipped?
4. **Onboarding wizard / setup steps** — how many steps, progress indicator, skip options
5. **First dashboard / home screen** — empty state, guidance, suggested first action
6. **First meaningful action** — create a thing, connect a source, invite a teammate, make an API call — whatever "first value" is for this product
7. **Team invitation flow** (if applicable) — invite form, what the invitee receives, dead-end check

At each step:
- Take a screenshot
- Record the structured observation block above
- Note the elapsed time in seconds

## Step 4: Measure Time-to-First-Value

When the user (you, acting as new user) completes the first **meaningful action** — not just logging in, but actually doing the thing the product is for — record:

```
TIME_TO_FIRST_VALUE = <seconds from signup submit to first successful meaningful action>
```

Define "meaningful action" based on product type:
- API product → first successful API call or key generated
- CMS / content tool → first content model or page created
- Analytics → first data source connected or dashboard rendered
- Collaboration → first document created or teammate invited
- Other → first action that delivers the core product promise

If you cannot reach first value because the flow breaks or hits a dead end, record where it broke and why.

## Step 5: Compile Findings

After completing the walk, synthesize all step observations into structured findings.

For each friction item found, create a finding record:

```
FINDING-N
  Friction:          <what the problem is, one sentence>
  Step:              <which step it occurs at>
  Severity:          <1–5>  (1=minor annoyance, 5=flow-killing blocker)
  Conversion impact: <Low / Medium / High / Critical>
  Evidence:          <screenshot reference>
  Fix:               <concrete recommendation>
```

**Severity guide:**
- 5 — Blocks completion entirely (broken verification, no CTA, infinite spinner)
- 4 — Most users will drop off (forced credit card, completely empty state, confusing branching)
- 3 — Meaningful friction that trained users push through (too many fields, unclear next step, missing progress)
- 2 — Annoyance that slows users down (copy ambiguity, weak empty state, minor UX gap)
- 1 — Polish issue (label wording, spacing, missing tooltip)

**Conversion impact guide:**
- Critical — Directly prevents trial-to-paid conversion
- High — Significantly reduces activation rate
- Medium — Reduces team expansion or return visits
- Low — Affects satisfaction but not directly measurable conversion

Rank all findings by `(Severity × conversion_weight)` descending.

## Step 6: Write the Report

Produce the full report as a Markdown document.

**Save path:** `~/Desktop/conversion-audit-<domain>-<YYYY-MM-DD>.md`
(derive domain from the entry URL, sanitize to `kebab-case`)

```markdown
---
audit_target: <URL>
flow_type: <inferred or specified>
date: <YYYY-MM-DD>
auditor: Claude Code (conversion-audit skill)
time_to_first_value: <N seconds | "Not reached — blocked at: <step>">
total_findings: <N>
critical_findings: <N>
---

# Conversion Audit: <Product Name>

**URL:** <entry URL>
**Flow:** <flow type>
**Date:** <date>
**Time-to-first-value:** <N seconds | not reached>

---

## Executive Summary

- <Bullet 1: Overall assessment and single biggest conversion risk>
- <Bullet 2: Most impactful quick win>
- <Bullet 3: Systemic pattern or structural issue, if any>

---

## Flow Walkthrough

### Step 1 — <name>
**Screenshot:** `step-01-<slug>.png`
**Page title:** ...
**Primary CTA:** ...
**Required fields:** ...
**Time elapsed:** ...s
**Observations:** ...

[repeat for each step]

---

## Ranked Findings

| # | Friction | Step | Severity | Conversion Impact | Fix |
|---|----------|------|----------|-------------------|-----|
| 1 | ... | ... | 5 | Critical | ... |
| 2 | ... | ... | 4 | High | ... |
...

---

## Finding Details

### FINDING-1 — <title>
**Friction:** ...
**Step:** ...
**Severity:** 5/5
**Conversion impact:** Critical
**Screenshot:** `step-NN-<slug>.png`
**Fix:** ...

[repeat for each finding]

---

## Time-to-First-Value Breakdown

| Milestone | Elapsed Time |
|-----------|-------------|
| Page load | 0s |
| Signup form submitted | Ns |
| Email verified | Ns |
| Onboarding complete | Ns |
| **First meaningful action** | **Ns** |

---

*Audit performed by Claude Code (conversion-audit skill) on <date>*
```

After writing the file, output the save path to the user.

## Step 7: Confirm to User

Print a summary:
```
Conversion audit complete.

Product:              <name>
Entry URL:            <url>
Steps walked:         <N>
Findings:             <N total> (<N critical>, <N high>, <N medium>, <N low>)
Time-to-first-value:  <N seconds | not reached>

Report saved to: <path>
```

</process>

<error_handling>

- **URL missing:** Ask for it before doing anything.
- **Page fails to load:** Report the error, note it as a Severity 5 finding if it's the entry point.
- **Email verification required with no test inbox access:** Note it as a finding, describe what the verification screen looks like, and record time-to-first-value as "blocked at email verification."
- **Flow hits a dead end (broken button, no CTA, infinite spinner):** Record as a Severity 5 finding, screenshot it, stop that branch, and note in the report.
- **Product requires paid account to reach meaningful action:** Record the paywall as a finding, classify impact as Critical, and note time-to-first-value as "blocked at paywall."
- **Screenshot tool unavailable:** Describe the screen in text detail and note screenshots are unavailable.
- **Multi-tab or email-redirect flows:** Follow redirects within the browser; note if the flow requires leaving the browser (e.g., clicking a link in email you cannot access).

</error_handling>

<principles>
1. Act as a genuine first-time user — no shortcuts, no direct-to-dashboard URLs.
2. Every finding must have a concrete, actionable fix — no vague "improve UX" recommendations.
3. Severity and conversion impact must be calibrated to team-plan conversion specifically, not just general UX quality.
4. Screenshots are evidence — reference them in every finding.
5. Time-to-first-value is the single most important metric — always measure and report it.
6. If a flow is genuinely good, say so — false positives in friction reports erode trust in the audit.
</principles>
