# Market validation — 🟡 Yellow

> Generated from `/design/market.storia.json`. The verdict, the numbers and the table below are computed in code from that file — edit the analysis section only, and re-run the validation to refresh the rest.

Risky but possible. The goal sits in the upper half of the niche, not at its centre — the factors below are the ones that would move this to green.

## Why this verdict

- 4 of 9 comparables (44%) reach the $10,000 goal.
- Median estimated gross is $6,294, below the $10,000 goal.
- Middle half of the niche earns $3,256–$23,950; the upper quartile is at or above the goal.
- Median review score of the niche is 88% positive (80% is the bar for green).
- 2 of 9 comparables shipped in the last 24 months.

## The numbers

| Metric | Value |
| --- | --- |
| Median estimated gross | $6,294 |
| Middle half (P25–P75) | $3,256 – $23,950 |
| Comparables reaching $10,000 | 44% |
| Median review score | 88% |
| Released in the last 24 months | 2 / 9 |
| Comparables counted | 9 |

## Comparables

| Game | Released | Price | Reviews | Positive | Est. units | Est. gross |
| --- | --- | --- | --- | --- | --- | --- |
| Midnight Hoops — Adventure, Indie, Simulation, Sports | 2026-04-22 | $3 | 305 | 90% | 9,150 | $23,950 |
| Dunk Dunk — Party Game, Local Multiplayer, Basketball, Family Friendly | 2025-05-08 | $7 | 25 | 88% | 750 | $3,932 |
| Dudelings: Arcade Sportsball — Sports, Basketball, Arcade, 2D | 2024-05-06 | $5 | 21 | 100% | 630 | $2,358 |
| _RoboDunk — Sports, Arcade, Rogue-lite, Basketball_ | _2023-09-25_ | _$15_ | _97_ | _95%_ | _2,910_ | _$32,716_ |
| StreetStep: 21st Century Basketball — Sports, PvP, Controller, Anime | 2023-04-19 | $10 | 28 | 82% | 840 | $6,294 |
| Hoops Madness — Sports, Casual, Arcade, e-sports | 2021-03-18 | $6 | 6 | 100% | 180 | $809 |
| PBA Basketball Slam: Arcade Edition — Early Access, Sports, Basketball, Arcade | 2020-08-31 | $5 | 29 | 86% | 870 | $3,256 |
| Dunk Lords — Action, Sports, Basketball, Arcade | 2020-03-18 | $10 | 58 | 86% | 1,740 | $13,037 |
| Basketball Classics — Casual, Sports, Indie, Basketball | 2019-12-18 | $10 | 188 | 92% | 5,640 | $42,258 |
| Regular Human Basketball — Mechs, Basketball, Funny, Party Game | 2018-08-01 | $5 | 428 | 83% | 12,840 | $48,054 |
| _Super Slam Dunk Touchdown — Sports, 4 Player Local, Local Co-Op, Co-op Campaign_ | _2015-12-16_ | _$15_ | _54_ | _78%_ | _1,620_ | _$18,225_ |
| _Final Slam 2 — Action, Casual, Indie, Sports_ | _2014-06-12_ | _$4_ | _469_ | _23%_ | _14,070_ | _$42,104_ |

Rows in italics are excluded from the aggregates.

## Analysis

**How the niche reads.** Premium arcade basketball on Steam is a thin, flat shelf with two spikes. Of the 1,088 lifetime reviews across the nine active comparables, 428 belong to Regular Human Basketball (2018, $5) and 305 to Midnight Hoops (2026, $3) — two titles holding roughly two thirds of all the volume in the niche, while seven of the nine sit below 60 reviews and three sit below 30. Quality is not the differentiator: every active comparable scores 82% positive or better. Volume is. The shelf is also quiet — only two of the nine released inside the last 24 months (Dunk Dunk, 2025-05; Midnight Hoops, 2026-04) — and it is small because most basketball on Steam is something else: free-to-play (3on3 FreeStyle: Rebound, 4,499 reviews; Backyard Basketball '01, 171), VR, or management sim. None of those are substitutable for a 2-on-2 couch game.

**Risk factors.**

- Volume concentration: the niche's typical outcome is tens of reviews, not hundreds. Dunk Lords (58 reviews, 86%) is the closest loop match in the store and the clearest picture of the median case, not of the spike.
- The planned price sits under the niche's centre. Three active comparables list at $10, three at $5, with $7, $6 and $3 filling the rest; at $4.99 each sale returns less, so matching any comparable's estimated gross takes more units than that comparable sold.
- The nearest relatives by loop are priced at 3× the plan: RoboDunk ($15, 97 reviews, 95%) and Super Slam Dunk Touchdown ($15, 54 reviews). The titles that price like BASQUETITO are the quietest ones — Hoops Madness ($6, 6 reviews), Dudelings: Arcade Sportsball ($5, 21 reviews).
- Local-only is the plan's hard constraint and the niche's one high-volume title breaks it: Regular Human Basketball carries both Local Multiplayer and online Multiplayer tags, and holds the only 100,000–200,000 owner band on the list. G-7 rules online out entirely.
- No store presence exists yet. BASQUETITO is a 1280×720 itch.io web shell with keyboard-only input and no gamepad support (G-2), so this reads a lane the project has not entered.

**Mitigations.**

- Re-open the price decision against the measured band ($5–$10 centre) and test $6.99–$9.99; add a price field to G-1, which has none today.
- Record a store tag set in G-1 using the vocabulary the matching titles share — Basketball, Arcade, Local Multiplayer, 4 Player Local, Party Game (the set carried by both Dunk Lords and Dunk Dunk). The current G-1 keywords (`basquete`, `filmed-backdrop`) returned zero storefront hits and cannot be browsed.
- Settle G-7 scope guard 1 (no online) as a written decision with the local-only ceiling attached, rather than as an omission — it is the single rule separating the plan from the only title here with six-figure owners.
- Make the replay story visible on the store page, not only in code: G-2 records 1–3 hours total with no saves and no unlocks, which has to be argued against a $5–$10 ask by the 3 modes × 4 teams × 4 arenas matrix.
- Scope a desktop wrapper and gamepad input before any Steam page; a two-player couch game that is keyboard-only is a store-page liability.

**Limits of this reading.** Two active comparables are still accumulating — PBA Basketball Slam has been in Early Access since 2020, and Midnight Hoops is eight months old — so their estimates are floors rather than totals. Midnight Hoops is the one arguable loop match: it carries the basketball fantasy and the second-highest volume, but its tags read Adventure/Simulation with no Basketball or Arcade tag, and its store page was not verified. The eight approved keywords returned too few premium hits to build a list, so the pool was widened with `hoops`, `dunk`, `streetball`, `slam`, `3on3` and `sportsball`; and every revenue figure here is review-derived, carrying the method's ±2× band.

## Validation inputs

| Metric | Value |
| --- | --- |
| Revenue goal (gross) | $10,000 |
| Planned price | $5 |
| Reviews→units multiplier | × 30 |
| Keywords | arcade basketball, basketball, street basketball, NBA Jam, 2v2 sports, local multiplayer sports, arcade sports, pixel sports game |
| Collected at | 2026-12-05T03:00:37.921Z |
| GDD hash | `7adb21045f54` |

## Method and limits

- Units come from the Boxleiter method: `units = reviews × 30`. The multiplier varies by genre, price band and release year — treat it as an argument, not a measurement.
- Gross revenue is `units × price × 0.75` (lifetime average discount); roughly 55% of it reaches the developer after the store cut, taxes and refunds.
- A review-based estimate carries an error of about ±2×. Read the P25–P75 range, never a single number.
- Wishlist data is not public: no number here is measured from wishlists.
- Sources: Steam storefront (price, dates, tags), Steam reviews (counts and positive share), SteamSpy where available (owner bands, weighted tags).

### Context benchmarks

- Median lifetime gross revenue of an indie title on Steam sits around US$ 5,000–15,000.
- Titles with 100+ reviews and a "Very Positive" rating typically land in the US$ 75,000–300,000+ band.
- Median wishlist conversion in the first month after release is about 27 %.

<!-- Benchmarks: public Steam revenue studies (Boxleiter/Vin St. John reviews-to-sales work), VG Insights and Gamalytic indie revenue distributions, and published wishlist-conversion reports. Order-of-magnitude references, not measurements of this project. -->
