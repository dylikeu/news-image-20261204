# THE WORLD IN ONE DAY — World News, 4 December 2026

[![make.fun · news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/dylikeu/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/dylikeu/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261204)

Entry for the make.fun bounty **news-image-20261204** — "Sum up 4 December's world news in one image" ($100 pot, 50 paid places, deadline 6 December 2026 00:00 UTC). A one-page timeline river of the day, built from 44 verified stories across 14 regions and 19 fields — every story happened or was first reported on Friday 4 December 2026.

## The image

- **Masthead** — "THE WORLD IN ONE DAY", Friday 4 December 2026, marked AUDITED: 44 stories · 14 regions · 19 fields · 13 scenes, with the three leads named underneath (Bitcoin closes $45,500, −13.9% · US sheds 6,000 jobs · India reserves 33% of seats).
- **Numbers strip** — six big figures in a dark horizontal band under the masthead, each tied to a card on the page: $45,500 Bitcoin close, −6,000 November payrolls, 2,800 Gaza shelters hit, 33% of India's seats for women, 175 to win the Melbourne Test, 500 troops for the Gaza force.
- **Timeline river** — the day in UTC (05:00 → 21:00) runs across the page as a river with 12 timed stops; the three biggest stories are islands moored to it in time order: Gaza floods 07:56, the US jobs report 13:30, the Bitcoin crash 18:00. Each island carries a data-visual scene (a candlestick for Bitcoin, a bar chart for the jobs print, tents in floodwater for Gaza), a headline, a deck, its source and a status tag.
- **Ten more pictured cards** below the river, each with its own drawn scene (a hemicycle of 177–65 votes for India, a globe with a warm band for El Niño, a seismograph for the LA quake, a maple leaf and a falling arrow for Canada, an elephant for Botswana), headline, deck, source and status tag.
- **31 more stories** in an ALSO list, each with its source code and a status letter (O OFFICIAL · C CONFIRMED · R REPORTED · F CLAIM).
- **World map** — 13 numbered pins for the pictured stories, every pin verified on land by a point-in-polygon check, clustered pins offset with leader lines so none overlap.
- **Date check** — what was deliberately left out (the Kyiv mall strike, Huang testimony and Tesla meeting were 3 December; the California storm was 1 December) and what had not happened yet (SMAT final 6 Dec, FOMC decision 9 Dec).

Every story prints its source and a status tag on the card. The two numbers the day turned on are the actuals, not the previews: the November jobs report printed −6,000 payrolls (BLS, 13:30 UTC) against +90,000 expected, and Bitcoin's full-day candle closed at $45,500, −13.9% on the day with a $42,000 low (Binance). See `SOURCES.md` for the full list with sources and date notes.

## The other version

The workspace holds the fallback for this bounty: a light-paper newspaper front page of the same 44 stories (`v1-newspaper/`), scored 96/100 on the same rubric. The river tested stronger — the timeline is the differentiator against a field of newspapers — so the river is the entry.

## Files

- `news.png` — the rendered 1024×1024 page (Timeline River v2)
- `render.py` — the renderer (PIL; scenes, map and layout drawn in code; text-fit, strip-traceability, pin-on-land and source audits built in)
- `main.py` — copies `news.png` to `/output/entry.png` (the rules explicitly bless this simplest form)
- `SOURCES.md` — all 44 stories with sources and date verification

## Build

```sh
python3 render.py        # writes news.png + news-audit.json (deterministic)
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```
