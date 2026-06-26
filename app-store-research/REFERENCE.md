# App Store Research — Reference

## Critical filters

These are applied in order. One fatal flaw = No-Go unless there's overwhelming counter-evidence.

### Instant No-Go conditions

| Signal | Threshold | Why |
|--------|-----------|-----|
| Top 3 apps all have >50K reviews | Any seed keyword | Mega-corp market; you'd need years and millions in marketing |
| All top competitors are large companies | Visual inspection | Budget + brand moat you can't match |
| Keyword difficulty >85 + popularity <20 | search_rankings | High competition, low reward |
| Fewer than 3 apps appear for exact search | search_app_store | Likely nobody searches for this phrase; invented demand |
| The keyword requires user education | Common sense | Users search what they already know to call things |
| App idea is a feature, not a product | Common sense | Will be absorbed by larger apps or blocked by platform |

### Caution signals (investigate further before deciding)

| Signal | Threshold | Action |
|--------|-----------|--------|
| Top apps have 10K–50K reviews | Dominant 1–2 apps | Only proceed if you have a clear quality gap or niche angle |
| Popularity score < 15 | search_rankings | Validate with App Store Ads before building |
| Only 2–3 apps target exact phrase | search_app_store | Could be low traffic OR underserved niche — ads test required |
| Keywords are highly seasonal | Common sense | Model the revenue curve, not peak season only |
| App has no clear monetization | — | Free apps with no IAP or subscription rarely survive |

### Opportunity signals

| Signal | What it means |
|--------|--------------|
| Top apps have mixed review counts (some 50, some 10K) | Fragmented, unsettled market — room to enter |
| High reviews + low rating (<4.0) on #1 app | Quality gap — users are unhappy with existing solutions |
| Difficulty <60, popularity >20 | Accessible keyword with real traffic |
| 5+ apps with 500–5K reviews | Healthy mid-market — niching further may work |
| Competitor keywords show long-tail variations nobody targets | Niche opportunity clusters |

---

## The Adam Lyttle two-step validation system

Source: "How I do App Store Keyword Research in 2025"

### Step 1 — Manual competition check (in Astro)

For each keyword:
1. Check who ranks in the top 10 for the exact phrase
2. Count how many apps use the exact keyword phrase (not partial)
3. Look at review counts on those apps

**Interpretation:**
- 2 apps, both with 50K+ reviews, both from funded companies → dominated, avoid
- 5 apps, mixed reviews, some indie → winnable with quality
- 0–2 apps with <500 reviews → validate traffic before investing

### Step 2 — App Store Ads exact-match experiment

*(Only feasible if app already exists on the store)*

Run an exact-match keyword campaign:
- Max bid: $10 (to guarantee delivery)
- Duration: 1 week minimum
- Watch: **impressions** and **TTR (tap-through rate)**

**Thresholds:**
- <500 impressions/week → likely not enough organic traffic; reconsider
- 500–2K impressions/week → viable niche
- >5K impressions/week → strong keyword

Cost is a feature: $73 for 1 week of data is cheap vs. 6 months of optimization work on a dead keyword.

---

## Why keyword popularity data is unreliable (2025)

1. Apple doesn't share real search volume
2. ASO tools infer popularity from App Store Ads bidding data
3. Bidding data measures *advertiser demand*, not *user search volume*
4. In late 2025, Apple started returning incorrect popularity data to Ads
5. Astro now serves from their own archived database (not live Apple data)

**Conclusion:** Popularity scores are directionally useful, not precise. A score of 30 doesn't mean 30× more traffic than a score of 1. Use review counts on ranked apps as a more reliable proxy for actual market size.

---

## Hard truths about niche apps

- **Most niches are too small.** An app ranking #1 for a keyword with 10 impressions/day earns almost nothing.
- **Ranking takes 6–12 months.** If you're wrong about a keyword, you lose a year.
- **Low difficulty often means low traffic.** It's easy to rank #1 for a term nobody searches.
- **Review counts don't lie.** If the market is real, *some* apps have accumulated real reviews. No reviews anywhere = no market.
- **Corporations win keyword wars.** Even niche keywords get absorbed once a large app decides to target them.
- **Your app has to be better, not just present.** Ranking is only step one — conversion and retention matter too.

---

## MCP tools reference

| Tool | When to use |
|------|-------------|
| `search_app_store(keyword, store)` | See who ranks, review counts, app quality |
| `search_rankings(keyword, store)` | Get difficulty + popularity metrics |
| `get_keyword_suggestions(appName, store)` | Find related keyword opportunities |
| `extract_competitors_keywords(keyword, store)` | See what competitor apps rank for |
| `get_app_ratings(appName, store)` | Check rating trends on competitors |
| `add_app(appStoreId)` | Start tracking a competitor app |
| `add_keywords(appName, keywords, store)` | Add keywords to track for your app |
| `list_apps()` | See what's currently tracked |

All tools communicate with Astro at `http://127.0.0.1:8089/mcp`.
