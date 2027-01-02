# Scene plan: 30 seconds, 6 shots, sunrise, clear, light wind from the west

Output: 1280x720, 40 fps, 1200 frames (30 s), no dialogue. Status: approved (the request's
1700 frames would be 42.5 s, so 30 s was kept).

Build and render (from `skills/cartoon-world/`, after `tools/setup.sh`):
```bash
P="../../.venv/bin/python tools/blender.py scripts/kurukshetra.py --"
$P --model horse -o horse.png            # any model alone
$P --check                               # floating / crossing parts
$P --still 1 2 3 4 5 6 -o 'shot{n}.png'
$P --frames frames_preview --preview     # 426x240, every 4th frame
$P --frames frames_final                 # 1280x720; skips frames already there
ffmpeg -framerate 40 -i frames_final/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 kurukshetra.mp4
```

## Shots
| # | time | frames | action | camera | mood |
|---|---|---|---|---|---|
| 1 | 0-5s | 1-200 | Two armies face each other, banners and dust move, birds cross; the chariot waits behind the Pandava line | drone, high from the south, slowly descending | huge, tense |
| 2 | 5-11s | 201-440 | Krishna drives from (-20,0) toward the open ground; wheels turn, horses trot | low tracking beside the wheels and hooves | motion, dust |
| 3 | 11-17s | 441-680 | The chariot slows and stops at (0,0); horses settle; Arjuna stands with Gandiva | 180 degree orbit on the south side | arrival |
| 4 | 17-21s | 681-840 | Arjuna looks at the Kaurava army, then slowly lowers the bow | close-up of Arjuna, slight push in | doubt |
| 5 | 21-25s | 841-1000 | Krishna, reins in hand, turns his head back to Arjuna | close-up of Krishna | calm |
| 6 | 25-30s | 1001-1200 | Arjuna sits down, bow and arrows put aside; the chariot is small between the armies | rising pull-out | stillness |

## Objects
| object | count | size (m) |
|---|---|---|
| Krishna, Arjuna | 1 each | 1.8 tall |
| white horses | 4 | 1.6 at shoulder |
| chariot with two wheels, canopy, ape banner | 1 | 3.0 long, 2.0 wide |
| Gandiva bow, quiver with arrows | 1 each | bow 1.7 |
| soldiers (copies, low detail) | about 150 per army | 1.75 |
| elephants, other chariots (background) | 4 and 6 | 3.0 / 2.5 |
| banners, birds, hills, dust | as needed | |

## Map (x = east, y = north, metres)
```
 Pandava army        open ground          Kaurava army
 x = -30 to -45          x = 0            x = +30 to +45
 faces east     chariot: (-20,0) -> (0,0)  faces west
                horses lead, facing east
 sun rises in the east; cameras stay south of the chariot, so the Pandavas stay screen-left
```
