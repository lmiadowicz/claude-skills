---
name: app-store-research
description: Research niche app market opportunities and validate app ideas using the Astro MCP server (http://127.0.0.1:8089/mcp). Analyzes keyword viability, competition depth, and market size with a critical, skeptical lens — most niche app ideas fail ASO validation. Use when user wants to research an app idea, validate App Store keywords, analyze competitors, or assess whether a niche is worth building for.
---

# App Store Research

## Quick start

User says: "Research [app idea] for the App Store"

1. Extract 3–5 seed keywords from the idea
2. Run the research workflow below
3. Apply the critical filter (see REFERENCE.md)
4. Return a Go / Conditional Go / No-Go verdict with clear reasoning

---

## Research workflow

### Step 1 — Search the App Store for each seed keyword

```
search_app_store(keyword, store="us", limit=10)
```

For each result note:
- **Review count** on the top 3 apps — this is your best signal of real traffic
- **App quality** — are top apps polished and maintained, or outdated?
- **Who owns them** — indie devs, small studios, or mega corps?
- **Exact match apps** — how many apps use the exact keyword phrase?

### Step 2 — Check keyword metrics

```
search_rankings(keyword, store="us", includeHistory=false)
```

Read both numbers critically:
- **Popularity** — proxy of a proxy (Apple → Ads bidding → ASO tool database). Never treat it as ground truth.
- **Difficulty** — reflects how strong the top-ranked apps are

⚠️ As of late 2025, Apple broke keyword popularity reporting in App Store Ads. Astro now serves from their archive database. Popularity scores are estimates, not live data.

### Step 3 — Expand with keyword suggestions

```
get_keyword_suggestions(appName or appId, store="us")
```

Or if researching a competitor's app:
```
extract_competitors_keywords(keyword, store="us")
```

Look for **low-difficulty + decent-popularity** combinations that the idea could realistically rank for within 6 months.

### Step 4 — Check ratings for top competitors

```
get_app_ratings(appName, store="us")
```

Low ratings (<4.0) on high-review apps = quality gap = opportunity. High ratings on dominant apps = strong moat.

---

## Critical evaluation — be harsh

Apply every filter from [REFERENCE.md](REFERENCE.md) before giving a verdict.

**Default stance: No-Go.** The burden of proof is on the idea to pass filters, not on you to find reasons it might work.

### Verdict format

```
Verdict: [GO / CONDITIONAL GO / NO-GO]

Evidence for:
- [specific data point from search results]

Evidence against:
- [specific data point from search results]

Fatal flaws (if any):
- [deal-breaker reasons]

If Conditional Go — required before building:
- Run App Store Ads exact-match campaign ($10 max bid, 1 week) on this keyword
- Target impressions threshold: >500/week = viable signal
```

---

## Astro MCP setup

MCP server: `http://127.0.0.1:8089/mcp`

Must be running before research. If tools fail, check that Astro desktop app is open.

See all available tools: [REFERENCE.md → MCP Tools](REFERENCE.md#mcp-tools)
