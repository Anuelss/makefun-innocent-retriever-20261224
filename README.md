# Innocent Retriever

![Competition](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1.svg)
![Rank](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/Anuelss/makefun-innocent-retriever-20261224/rank.svg)
![Reward](https://make.fun/badge/u-bryanphan-one-image-dog-pretending-it-never-touched-d6a9d5c1/Anuelss/makefun-innocent-retriever-20261224/reward.svg)

An entry for the make.fun bounty "One Image: Dog Pretending It Never Touched the Sofa Cushion".

A golden retriever sits tall and proud in front of a teal sofa while cushion fluff covers the seat, the rug and the air. One puff rests on its head. Its raised brows and sideways glance say it knows nothing at all. A crooked picture frame and two torn cushions tell the real story.

## How it works

`main.py` uses only the Python standard library. It draws the whole scene with its own scanline shapes at double resolution, averages the result down to 1024 by 1024 pixels, and writes a PNG through a small encoder built on `zlib` and `struct`. No image assets and no text appear in the picture.

## Run

```bash
python3 main.py
```

The program writes `/output/entry.png`. Set `ENTRY_OUTPUT` to another path for local testing.

## License

MIT
