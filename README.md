[![make.fun · u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/InfoScout-X/loaf-robot/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/InfoScout-X/loaf-robot/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

- Competition: Loaf Achieved: A Flour-Dusted Robot's First Sourdough
- Slug: `u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7`
- Prize: $2
- Deadline: 2026-12-17 08:01 (Beijing time, UTC+8)
- Entry: `main.py` (Python 3, standard library only) writes one
  1024x1024 PNG to `/output/entry.png`.

## The image

A tiny kitchen robot stands on a stool in a warm kitchen, apron and
chef hat dusted with flour, one glowing eye squinting with pride as it
hoists a board overhead. The sourdough on it is gloriously lopsided,
sagging and drooping over the board's edge. A spilled flour sack,
mixing bowl and rolling pin complete the scene.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

No dependencies, no network, no input files: a supersampled rasteriser
and a hand-rolled PNG encoder, all in `main.py` (the grader image has
no Pillow). Two runs write byte-identical output.
