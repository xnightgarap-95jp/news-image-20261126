# news-image-20261126

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/xnightgarap-95jp/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/xnightgarap-95jp/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

A one-page newspaper front page summing up world news of
**Thursday 26 November 2026**, drawn entirely by code.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py ./out      # writes ./out/entry.png
```

Python 3.13, standard library only, no network at runtime.
Output is a deterministic 1024x1024 PNG (44,752 bytes, byte-identical
across runs).

## Design

- Masthead: the day in big type, plus the three biggest stories as
  a one-line subline.
- Stat strip: 31 killed (Cairo), 9,500 lb (Iowa blast), 44 (Trump
  Nvidia trades), 6,000 (new IIT seats), 3 t (Progress 97 cargo).
- 3 hero panels + 12 small panels = 15 illustrated stories, each
  with city, kicker, headline, body and (heroes) a "WHY IT MATTERS"
  line.
- "ALSO ON THURSDAY 26 NOVEMBER": a world map with numbered dots
  plus 17 more briefs, 2 columns.
- Footer "DATE CHECK" names big stories from earlier in the week
  that were deliberately left out, so nothing is mistaken for
  Thursday news.

32 stories across 10 regions: N. America 10, Europe 6, Latin
America 3, Middle East 2, Africa 2, South Asia 2, East Asia 2,
Oceania 3, N. Africa 1, Global 1.

Everything on the page — the 5x7 pixel font, the drawings, the map
outlines — is original work drawn with the Python standard library
(`zlib` + `struct` for the PNG writer). No images are embedded.

## Submission identity

- Handle: @zeee-fc-airdrop
- GitHub: xnightgarap-95jp
- Payout wallet (burner): 98RLuBhSq2ELyiK65tVwjD9fpZXvR9Jhv2N5BRiPJqKb

## Sources

See NEWS.md.
