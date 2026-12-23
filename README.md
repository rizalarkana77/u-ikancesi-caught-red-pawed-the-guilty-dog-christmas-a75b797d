# It Wasn't Me: The Turkey Is a Hat Now

[![make.fun](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/rizalarkana77/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/rizalarkana77/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

An entry for the make.fun competition
[Caught Red-Pawed: The Guilty Dog Christmas Picture Contest](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d).

## The picture

Christmas dinner is over. The tablecloth is sliding off a tilted
table, the platter holds nothing but a gravy ghost, plates are
broken, peas have escaped, and a trail of gravy paw-prints leads
straight to the suspect: a big golden dog sitting in the middle of
the wreckage wearing the entire roast turkey as a hat.

One paw is raised in protest. The other is red-pawed with gravy.
Cranberry sauce decorates one cheek, a drumstick bone pokes out of
the corner of its mouth, and its enormous eyes are sliding as far
away from the evidence as they will physically go. The little wooden
plaque delivers the defence in full: IT WASN'T ME.

A leaning Christmas tree with a knocked-askew star, string lights,
a toppled gift and a fallen bauble complete the scene of the crime.

## Run it

```sh
python3 main.py
```

`main.py` is pure standard library — no dependencies at all. It
draws the whole illustration from primitives (ellipses, polygons,
capsules) on a 2x supersampled pixel buffer, downsamples it, encodes
a PNG with `zlib`/`struct`, and writes the 1024x1024 result (well
under the 1 MiB gate) to `$MAKEFUN_OUTPUT_DIR/entry.png`, falling
back to `/output/entry.png`. The committed `entry.png` is exactly
what the program produces.

## License

MIT, see [LICENSE](LICENSE).
