# The Mug Jumped First (Paw Still Dripping)

[![Competition](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![Rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/didinska21/guiltycat-0012/rank.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![Reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/didinska21/guiltycat-0012/reward.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

A 1024x1024 picture of a dramatically guilty orange cat sitting bolt
upright on the kitchen table beside a freshly toppled red coffee mug,
working very hard to look like he had nothing to do with it. His ears
are flat, his eyes are slid as far from the crime as they will go, and
one front paw is still raised mid-shove, soaked and dripping coffee
over the spreading spill — while his own shadow on the plain wall
behind him re-enacts the paw shove, coffee and all. His official
statement, lettered underneath: "the mug jumped first."

`main.py` renders the picture to `/output/entry.png` with 100% stdlib
Python: a hand-written rasterizer (rotated ellipses, scanline polygons,
thick paths, 2x supersampling with box downsample), a hand-drawn
stroke font for the caption, and a hand-written PNG encoder using only
`zlib` and `struct`. No Pillow, no network, no external assets, fully
deterministic — the same bytes come out on every run.
