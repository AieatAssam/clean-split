# Interface: research and specification

Checked 23 December 2026. "Seen": screenshot viewed (store shots give no version). "Text": written sources only. Elite, Everspace, Shipbreaker, No Man's Sky, Starfield, Homeworld and Astroneer complaints come from search extracts, not full pages.

## 1. What other games do

| Game | Does well | Players complain | We take |
|---|---|---|---|
| X4 (seen; [9.00 changes](https://www.egosoft.com/news/archive/2026June_en.php) text) | Ship builder: large 3D ship, pictures left, cost right | [Too many menus to dig through](https://steamcommunity.com/app/392160/discussions/0/676200042392005731/?ctp=3) | The builder layout, not the tables |
| Elite Dangerous (seen) | Readouts sit on the cockpit; map bar shows the route | Odyssey: [more clicks, details spread over panels](https://forums.frontier.co.uk/threads/odyssey-optimisation-performance-and-ui-galaxy-system-map-feedback.578093/page-11) | Common jobs in two presses |
| EVE Online ([new HUD, work in progress](https://www.eveonline.com/news/view/evolution-not-revolution), seen) | Groups by function; ring gauges. Its tutorial [adds the interface in stages](https://www.eveonline.com/article/qycmvx) | [Active and offline look alike](https://forums.eveonline.com/t/new-ui-feedback/523250); Photon [padding](https://forums.eveonline.com/t/make-compact-mode-compact/381022) | State by shape as well as colour; staged tutorial |
| Star Citizen mining ([Alpha 3.8.1](https://starcitizen.tools/Guide:Mining), seen) | Charge bar with green and red zones | Eight panels, gauge far from the rock. [Text small, cluttered](https://robertsspaceindustries.com/spectrum/community/SC/forum/3/thread/10-from-the-community-feedback-mining-ui) (extract) | The window, drawn on the rock |
| Hardspace: Shipbreaker (seen) | Cut data beside the cut; bold job board with rendered ship | [Hub navigation](https://www.nme.com/reviews/game-reviews/hardspace-shipbreaker-review-3236613) | Closest tone. Flat colour, big subject |
| Everspace 2 (seen) | Ship fills the shop; prompts on a bottom bar | [Icons lost at screen edges](https://gog.com/forum/everspace_2/feedback_some_suggestions_after_50h_ingame) | Fixed prompt bar |
| No Man's Sky, Starfield, Homeworld 3 (text) | Homeworld added HUD scale after feedback | [Slow cursor](https://twinfinite.net/features/6-no-mans-sky-improvements/), [tiny text](https://gamesradar.com/starfield-is-taking-heat-from-accessibility-advocates-for-its-abysmally-small-ui-text), [clutter](https://gamespot.com/articles/homeworld-3-devs-reveal-what-is-being-changed-thanks-to-player-feedback/1100-6522223/) | No virtual cursor; text size setting; HUD that fades |
| ΔV: Rings of Saturn (seen) | Working instruments, live hold contents | [Unexplained marks; wheel moved trade sliders](https://steamcommunity.com/app/846030/discussions/0/2252307485558318370) | Label every mark once |
| Satisfactory, Dyson Sphere Program (seen) | Icon grid with large preview; numbered category strip | DSP: [tiny text](https://steamcommunity.com/app/1366540/discussions/0/3111392579698974192) | Bottom build strip |
| Factorio on controller (text) | [Hold a shoulder for a radial; stick jumps between widgets](https://cf-www.factorio.com/blog/post/fff-370) | - | Both |
| Astroneer, Dead Space, Subnautica (seen) | Gauges on suit and machines | [Pop-ups lack a way out](https://gamedeveloper.com/business/an-analysis-of-astroneer-s-ui-system) | Physical signs add to the HUD |
| Civilization VI, Resident Evil 4 on iPhone (text) | Civ: [controls moved to the corners](https://www.macworld.com/article/3310235/gaming/civilization-vi-iphone-review.html) | Civ: detail too small. RE4: [on-screen pad covers the game](https://www.taptap.io/post/6691058) | Show only buttons that work now |

Not verified: the current Star Citizen HUD, Elite's mining gauges, any touch HUD image, Outer Wilds. No video was watched.

## 2. What is wrong now, worst first

1. **The strain bar is about 850 px from the cut.**
2. **Market, workshop, charter and chart are tables on black.**
3. **One grey box** serves as button, row, tab and panel.
4. **Orange means selected, missing, valuable and warning.**
5. **Menus work only with a mouse.** Prompts name keys even on a controller.
6. **Text is 14 to 17 px, much of it dark grey.** On a phone that is about 6 pt.
7. **Panels cover things.** The ship panel hides the ship; Gunnel's log hides chart rows.
8. **Everything shows at once.** 19 of the 25 goods listed are empty.
9. **Nothing moves or responds** except a hover tint.

## 3. Visual system

Painted hardware: flat plates, no blur or glow.

### Colour

| Name | Hex | Linear RGB | Only use |
|---|---|---|---|
| Ink | #0E0F0F | .004 .005 .005 | Backing behind HUD marks; text on enamel or orange |
| Plate | #1A1B1A | .010 .011 .010 | Panels, opaque (92% over 3D) |
| Raised | #262725 | .019 .020 .019 | Rows, buttons |
| Rule | #4A4B47 | .068 .070 .063 | Lines, empty gauges |
| Dim | #A6A399 | .381 .366 .319 | Secondary text (6.8:1 on Plate) |
| Enamel | #EDE9DF | .847 .815 .738 | Main text; fill of the selected item, with Ink text |
| Orange | #E8742C | .807 .175 .025 | Primary action, one a screen; cutter heat |
| Gold | #E3B23C | .768 .445 .045 | Caution, shortage |
| Green | #8FC7A0 | .275 .571 .352 | Strain window, safe margin |
| Red | #F0503C | .871 .080 .045 | Danger |
| Sky | #9DC3E0 | .337 .546 .745 | Home and route markers |

Enamel text on orange is only 2.5:1, so use Ink (6.4:1). On sunlit rock, green reaches 1.8:1 and red 1.0:1, so **every mark over the world sits on Ink at 90%**. No state relies on colour alone: shortage adds a cross, caution a triangle, rarity one to five squares.

### Type

Add **Barlow Condensed Medium** (SIL OFL, same family) for numbers and column heads. Draw digits in fixed cells as wide as "0", so counters do not jitter.

| Role | Mac and iPad, px at 1080 | Phone, pt | TV, px |
|---|---|---|---|
| Hero number | 64 Condensed | 34 | 84 |
| Screen title | 40 Medium | 24 | 52 |
| Heading | 28 Medium | 18 | 38 |
| Body, buttons | 22 | 16 | 30 |
| Label (smallest) | 20 | 13 | 28 |

Sentence case. Line height 1.4. Offer 100, 125, 150 and 200%. [Xbox minimums](https://docs.xbox.com/build/game-principles/accessibility/xag-deep-dives/xag-101-text-display) are 18 px on PC and 26 px on TV; [Apple's](https://developer.apple.com/design/human-interface-guidelines/designing-for-games) are 11 pt minimum and 17 pt default. Xbox asks for more on phones, near 29 pt, so the 200% setting matters.

### Shape, space, movement

- **Grid** 8 px. Margins 64 by 48, on TV 96 by 54. Panel padding 24. Rows 56, buttons 64 high.
- **Lines** 2 px dividers, 3 px icons, 4 px focus. World marks add 2 px of Ink each side.
- **Corners** square, with one 12 px cut at top right on panels and the primary button.
- **Panels** one per screen, up to 40% of the width. Rows are split by lines, not boxes.
- **Focus** 4 px Enamel outline, 4 px outside. **Selected** Enamel fill. **Disabled** Dim text plus the reason.
- **Icons** 32 px box, 3 px strokes, square ends, side view of the real object: ingot, hopper, tank.
- **Timing** press 60 ms, focus 90, panel 180 in and 120 out, camera 500, number count 400. Ease out; no bounce. Reduced motion: cuts.
- **Sound** focus: soft switch, -24 dB. Confirm: relay. Refused: dull knock. Sale: ore dropping into steel. Panel: latch.

## 4. Screens

Coordinates are x, y, w, h on 1920 by 1080. L64 is x = 64, R64 is x = width - 64, C is centred. **3D fills every screen; menus are camera positions in the real yard.**

### Rules for every device

- **Phone** gets its own layout in points on 852 by 393. Safe box: x 59 to 793, y 12 to 372. Never scale the desktop canvas: it shrinks to 36%. Panels become a right-hand sheet 340 wide. Buttons 48 or more; repeated actions 60 to 88, given here as centre x, y (diameter).
- **iPad** uses the 1080-high canvas at its true width (about 1440 to 1550). Targets 64 px or more. Panels stay 560 wide.
- **Controller** moves focus by stick or D-pad. A confirms, B backs out, LB and RB change place, Y is the screen's second action, Menu pauses.
- **Prompts** show glyphs for the last device used.
- **Places** in order: Yard, Market, Workshop, Charter, Awning, Chart.

### Flight

```
[speed 5 m/s]                                   [target, km]
                    small reticle
              ship and rock, clear centre
[margin 62%]
[hold ▮▮▯ 4.8/12 t]    [glyph + one instruction]
```

Margin: hero number at L64, 888, with a 280 by 8 bar; gold triangle below 25%, red below 10%. Hold below. Speed at L64, 48. Hull appears only below 100% or for 4 s after a hit. Prompt centred at y 984. No panels. All but margin dims to 50% after 6 s without change. **3D:** the hold fills with real ore; a gauge on the tank shows propellant.

*Phone:* margin and hold top left; floating stick wherever the left thumb lands (x 59 to 380); drag anywhere right to look; a 48 by 96 up/down rocker at 765, 110; Sound at 632, 322 (60), context button at 735, 205 (60). *Controller:* D-pad Left cycles through supplies in stock. A uses the highlighted item. The selector closes after four seconds or on leaving flight. View opens the chart.

The cargo gauge shows **Boiling** above 50 kg of combined ice in flight. The triangle turns gold above 25% cutter heat. The foam timer stays visible after the last canister is spent.

### Cutting

- **Triangle + Cryo.** Use coolant from 45% strain. At 90% tool heat or higher it only cools the tool. Cryo reduces remaining hardness by 35%. A clean split with a relief charge or a clean Heron slab draws up to 20% more from the vein.
- **Ring + Resonant.** Fire a sounding round after two knocks. A level Auk block or clean paired beam cut brings an extra piece’s weight off the same face. Deaf rocks leave the round in stock.
- A new primer replaces the previous one. A slip keeps it on that seam. A burst or clean split clears it.

The dial replaces the rock panel. It centres on the cut point, not the reticle, at least 220 px from the sides, y 320 to 740.

```
          ╭──▒▒███▒▒──╮        ▒ possible window (hatched)
        ╱    ╲│╱       ╲       █ likely window (solid)
       │    cut glow    ┃      ┃ burst stop
        ╲              ╱
          ╰  ▂heat▂  ╯
           Sounded ■■■□□
```

- Sweep 270°, clockwise from lower left: angle = -135° + 270° × strain, measured from straight up. x = cx + r sin a; y = cy - r cos a.
- Backing: full circle, Ink 90%, radius 132, 56 wide (104 to 160). On grey rock red then reaches about 3.7:1. Nothing inside it but the glow.
- Scale: Enamel 45% ticks each 0.1, radius 142 to 150, 2 px.
- **Possible window:** `est ± (err + half × 0.5)`, green strokes every 3°, radius 120 to 144. Enamel end brackets, 3 px.
- **Likely window:** `est ± max(0.012, half × 0.55)`, solid green, radius 123 to 141. **Draw it only when `err ≤ 0.45 × half`**; before that it can lie outside the true window. That takes 3 soundings on rubble, 4 on monolith.
- Relief charge widens the possible window by 0.06 each side.
- **Never draw `lo` or `hi` during a cut**; they are hidden. After release show them as white brackets for 900 ms beside the needle, so the player learns.
- Past the possible window: two red arcs, 3 px, radius 126 and 138, to a 6 px radial stop at 0.985, where the rock bursts by itself.
- Strain: Enamel arc, radius 132, 6 wide, drawn over the window; needle radius 104 to 156, 5 px.
- Off the mark (`focus` below 1): needle becomes an outline, and a line runs from beam to cut point.
- Strain gauge upgrade: Dim tick at the last release, radius 152 to 160.
- Cutter heat: bottom gap, 145° to 215°, radius 132, 8 wide, orange. Above 80%: red, triangle, and the radiators glow.
- Text: soundings as five squares at cy + 180. Rock name, ore and tonnes left right-aligned at R64, 48 for 5 s after a sounding.

**Timing.** By the constants in `Data.h` a true window spans 30 to 54° and lasts 1.1 to 2.3 s of beam. Needle lag under 30 ms. A sounding tightens the window in 350 ms.

**Input and rules change, to be decided.** Today the player holds one button and presses another to split. Make lifting the fire button let go. `Let()` does nothing below `lo` and keeps the strain, so a player can tap through the window until it splits, today as well. Proposed rule:

- Lift below the possible window: a free, silent pause. Metal-rich rock needs this: it overheats at about 13 s and reaches its window centre at about 16 s.
- Lift inside it but under `lo`: the rock slips, strain halves, dull knock.
- Set `c.last` only on a split or a slip, not on a pause.
- Keep the two-button method as a setting, under the same rule.

**Sound and touch feedback.** Hull-borne, low-passed at 2.5 kHz. Tone 90 to 360 Hz with strain; cracks 2 to 14 a second. A click entering the possible window, double ticks in the likely one if drawn, rattle beyond. Haptics match. Clean split: 80 ms silence, then one deep knock.

**3D:** cracks spread from the cut as strain climbs.

*Phone:* dial at 59% (radius 78 pt), its centre kept within x 170 to 500, y 135 to 235. Prompt at top centre, y 12. Fire button 88 at 725, 300; hold to cut, slide the same thumb to aim, lift to let go. *Controller:* RB as now; vibration follows the cracks.

### Docked home

Camera on the ship. Bottom left: "Yard 3" and up to three lines of news. Bottom right: Launch (orange, R384, 952, 320, 64). Places run along the top, L64, 48. Cash hero number top right, lien below. **3D:** cargo is lifted off; damage and fitted tools show on the ship. *Phone:* Places become a 64 pt left rail. *Controller:* A launches.

### Market

Camera at the ore stacks, left 60%. Panel R704, 136, 640, 824. Goods in store, with All as a second tab: icon, name, tonnes, price, trend arrow. Choosing one moves the camera to its pile and opens amount steps (1, 5, 20, all) and Sell. "Sell common ore" is the primary button. The crew split sits in the footer. **3D:** the sold pile leaves by crane. *Phone:* swipe between piles, sheet right. *Controller:* left and right change amount.

### Workshop and tech

Camera in the bay on the part itself, built when owned and a chalk outline on the floor when not. Left list of five branches, 280 wide. Bottom track, L360, 760, to R64, 200: unlocks as linked nodes, 160 by 96. Right panel R544, 136, 480, 600: what it lets you do, then three needs (money, part, knowledge) as have/need lines. Fit is primary. *Phone:* track scrolls sideways. *Controller:* D-pad follows the links.

### Charter and contracts

Camera out to the thing being built: beacons, dock, mirror. Unbuilt parts are survey stakes and lamps. Panel right 560: the charter as one sheet with three have/need lines and one Deliver button for all that is in store. Contracts below: goods, days left, pay, Hand over. *Phone:* two sheet tabs. *Controller:* A delivers the focused line.

**Awning** keeps its own place: camera at the sail berth, Section 19 in the sky, the same right panel.

### Chart

A tilted 3D field, not a dial: real rock shapes in true positions, yard at the centre, thin rings on the plane, a drop line for each rock. Sounded rocks show rarity squares. Selecting one shows that rock turning at R544, 136, 480, 360, over grade, tonnes, distance and **margin after the trip**. Route line in Sky, gold where margin falls below 25%. Fly there is primary. The list is a second view (Y). *Phone:* pinch and drag. *Controller:* stick picks the nearest rock in that direction.

### Building the yard

Bottom strip C, 904, 1200, 128: categories (Move, Refine, Make, Power, Defend), then icon tiles 112 square with price. Placing shows the real machine; allowed cells get Enamel corners, blocked cells red crosses and the reason. Power and heat change shows before paying. Selected machine: panel right 480. Alerts are an icon over the machine, text only on focus. *Phone:* tap a tile, drag the machine with an offset above the finger, tick or cross at the right edge. *Controller:* cursor snaps to cells, X turns, hold LT for the build radial.

### Tutorial

One instruction at a time, at the prompt position, ending when the action is done. HUD pieces appear when first needed: speed, reticle, dial, hold, margin, chart. For the first three cracks only, "Let go" appears as the needle enters the likely window; the tutorial asks for enough soundings to draw it. Gunnel's words are subtitles at C, 96, 900 wide, never over a panel.

### Pause and title

Title: ship on the pad, live. Name L96, 160, 88 px; Continue, New, Options, Quit at 64 px spacing. Pause: same list over the view darkened 60%, with a drawing of the device in use. Options also hold the volume on Mac and iPad; a phone uses its own buttons. Speech has a volume of its own, subtitles can be turned off, and Picture sets how many of the screen's pixels are drawn: Faster is three quarters of the made width and height, Sharper is a quarter more. Options start with text size, hold or toggle, vibration, colours and HUD fade. Call a tow lives here; controllers cannot reach it today. *Phone:* Pause at top right, 44.

### Build note

`FMark` holds boxes, text, two-point lines and clips. The dial needs an arc or polyline mark, and the cut corner a filled polygon (`MakeCustomVerts`).

## 5. Ten changes, most effect first

1. Put the strain dial on the cut.
2. Put the live yard behind every menu.
3. Hold to cut, lift to let go, with sound and vibration.
4. Give each colour one job; make selection white enamel.
5. Raise the smallest text to 20 px and use fixed-width digits.
6. Remove HUD boxes; show margin as the one large number.
7. Add focus movement and correct button glyphs.
8. Build a separate phone layout.
9. Replace the market and workshop tables with picture, choice and one action.
10. Make the chart a 3D field with real rocks and margin after the trip.
