# Sofa Fluff Denial: Pairwise Image Judge

[![make.fun competition](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/m1651/makefun-sofa-fluff-denial/rank.svg)](https://make.fun/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/m1651/makefun-sofa-fluff-denial/reward.svg)](https://make.fun/leaderboard)

An original editorial-cartoon scene drawn entirely with procedural code:
a golden retriever sits proudly upright in a mountain of exploded sofa
cushion stuffing, chin up, eyes averted, one paw raised in a shrug —
"WASN'T ME." Behind it, the torn-open sofa cushion, peeled fabric flaps
and a sprung spring tell a different story. Fluff is stuck to its head,
ear and nose, and more tufts are still settling in the air.

## How to run

```sh
python3 -P -s main.py
```

Standard library only — no Pillow. The program renders the scene at
2048×2048 with its own rasteriser (filled ellipses, polygons, thick
curves), box-downsamples to exactly 1024×1024 for anti-aliasing, and
writes the PNG with a hand-rolled encoder (zlib + struct) to
`/output/entry.png` (falling back to `./entry.png` if `/output` is not
writable).
