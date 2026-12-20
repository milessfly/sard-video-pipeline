# Style Notes — be_kind_for_no_reason (measured, sheet A)

Reference: 720x1280 @24fps, 24s (sheet A covers t=0..23s), silent (music only).

## Layout constants (pixel-measured)
| العنصر | القيمة |
|---|---|
| canvas | 720x1280, black #000000 |
| title | x=360, y=443, ~52px, italic, cream #f5f2ea, letter-spacing ~1 |
| panel | y=490..940 (720x450), full width, dark inner frame |
| camera | push-in per scene: scale 1.00 → 1.05 eased, centered on panel |
| transitions | gentle fades between scenes |
| fps | 24 |

## Palette (k-measured)
- ink / coats: #1d1d1f, #26262a, #141416 (hat)
- skin: #eab68a
- warm props: umbrella #8a5a34 / #a5713f, glow #ffd98a → #e89b46
- cream/white: #f2e6cf, #f7f4ec
- red accents: #c03a34 (scarf, keepsake ball)
- street: pave #c8bda9 / #b3a68f, curb #a3947c, walls #dcc9a4, brick #a5654f
- water: #b7d4de / #9fc0cd
- sky: #efe7d4, taxi #f2b722, awning green #4a7a5c

## Character design (library.py)
- gentleman: hat (brim+top, band), long coat (trapezoid hem), red scarf knot,
  collar V, buttons, dot eye, smile arc, nose bump, optional coffee cup with
  steam, closed/open/none umbrella, walk cycle (±26° legs swing, hip bob),
  kneel pose, reach arm (dx,dy), back view
- lady: cream dress, red shawl, hair bun, dot eye, small bag, scare jitter,
  walk cycle
- man (generic): configurable coat/pants/skin/hair/tie/bag/hat/suspenders
- dog: wagging tail (sin), sit pose, leash (quadratic sag)
- kid: small, arms_up, jump, swim band

## Scene compositions (scenes_pack.py, sheet A order)
s1 rain manhole rescue · s2 fountain keepsake (kids playing) ·
s3 taxi tie fix · s4 map + umbrella gift · s5 laundry catch (wind gust) ·
s6 dog pack spin (rotating leashes) · s7 cafe sunset (open door glow,
string lights, chalkboard)

## Extension guide
1. New style pack = library.py-style primitives + compositions dict
   {"<pack>/sN": fn(tl)->svg}
2. New camera = add branch in procedural_2d.camera_transform
3. New motion-graphics type = _mg_* in svg_motion.py + Manim TEMPLATE branch
