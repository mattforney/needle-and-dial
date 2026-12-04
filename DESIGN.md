---
name: Needle & Dial
description: A 1950s walnut table radio, lit in a dark room, whose stations play the Internet Archive.
colors:
  night: "#0e0a08"
  night2: "#18110d"
  room-glow: "#2b1c12"
  ink: "#f3e9d8"
  muted: "#b7a68c"
  faint: "#958774"
  walnut: "#4b2c17"
  walnut-d: "#26150a"
  walnut-l: "#734628"
  brass: "#d2aa60"
  brass-d: "#8a6630"
  glass: "#f7e5b8"
  glass-hot: "#ffd27a"
  glass-rim: "#d9b878"
  dial-off: "#2a241c"
  dial-off-d: "#1d1913"
  needle: "#e2412b"
  cap: "#2a1c10"
  eye: "#4cf28f"
  line: "#3a2a1f"
  bezel-gap: "#1a120a"
  panel: "#2d1d10"
  panel-d: "#1d1209"
  screen: "#18120c"
  screen-d: "#0f0b07"
  track: "#2e231a"
  button: "#3a2615"
  kbd: "#2c2016"
  cloth: "#3b2e22"
  cloth-d: "#2b2017"
  cloth-l: "#4a3a2c"
  cloth-lo: "#2a2018"
  badge: "#4f3519"
  badge-ink: "#f3d38a"
  dome-hi: "#f2d9a0"
  dome: "#b98d43"
  dome-lo: "#5d4018"
  knurl: "#a47c3a"
  knurl-d: "#7a5a28"
  pointer: "#2a1a08"
  face-hi: "#dcb468"
  face-lo: "#b8893d"
  engrave-ink: "#22160a"
  lamp-hi: "#d93a22"
  lamp: "#b52c16"
  lamp-lo: "#8c1d0b"
  lamp-ink: "#ffffff"
  inlay: "#ead8b4"
  trouble: "#ff9b7a"
  key: "#fbf0d6"
  key-lo: "#d8c39a"
  key-on: "#ffe7a6"
  key-on-lo: "#e9c574"
  key-skirt: "#8c7350"
  key-skirt-d: "#76603f"
  key-ink: "#2c1d0e"
  key-ink2: "#5a4428"
  paper: "#efe6d1"
  paper-ink: "#2a2018"
  paper-ink2: "#5d4e38"
  paper-ink3: "#6b5b42"
  paper-rule: "#cbbd9c"
  paper-line: "#8c7a5a"
  paper-tint: "#e3d6b8"
  paper-hi: "#f7f0e0"
  card: "#ece0c2"
  card-hover: "#e4d5b2"
  card-on: "#e0cc9c"
  mark: "#9c2a16"
  frame: "#8a6a3f"
  kraft: "#d4bf95"
  kraft-ink: "#2e2214"
  kraft-ink2: "#5a4428"
  kraft-rule: "#b69f74"
typography:
  nameplate:
    fontFamily: "Limelight, Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "clamp(20px, 3.4vw, 34px)"
    fontWeight: 400
  headline:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "clamp(24px, 3vw, 32px)"
    fontWeight: 500
    lineHeight: 1.05
  title:
    fontFamily: "Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "clamp(22px, 2.8vw, 30px)"
    fontWeight: 600
    lineHeight: 1.12
  call:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "22px"
    fontWeight: 600
  clock:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "20px"
    fontWeight: 400
  list-call:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "18px"
    fontWeight: 600
  body:
    fontFamily: "Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.5
  note:
    fontFamily: "Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.3
  small:
    fontFamily: "Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "15px"
    fontWeight: 400
  dial:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "14px"
    fontWeight: 400
  label:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "13px"
    fontWeight: 400
  caption:
    fontFamily: "Oswald, 'Oswald Fallback', 'Arial Narrow', sans-serif"
    fontSize: "12px"
    fontWeight: 600
  print:
    fontFamily: "Newsreader, 'Newsreader Fallback', Georgia, serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.3
rounded:
  cabinet: "26px"
  panel: "12px"
  key: "8px 8px 12px 12px"
  seek: "10px"
  tab: "6px"
  tag: "4px"
  bar: "3px"
  pointer: "2px"
  pill: "999px"
  round: "50%"
spacing:
  hair: "4px"
  tight: "8px"
  panel: "12px"
  card: "14px"
  cabinet: "clamp(12px, 2vw, 22px)"
  section: "34px"
components:
  power-button:
    backgroundColor: "{colors.face-hi}"
    textColor: "{colors.engrave-ink}"
    rounded: "{rounded.round}"
    size: "70px"
    typography: "{typography.dial}"
  power-button-on:
    backgroundColor: "{colors.lamp}"
    textColor: "{colors.lamp-ink}"
  knob:
    backgroundColor: "{colors.dome}"
    rounded: "{rounded.round}"
    size: "70px"
  preset-key:
    backgroundColor: "{colors.key}"
    textColor: "{colors.key-ink}"
    rounded: "{rounded.key}"
    height: "54px"
    padding: "6px 4px"
  preset-key-pressed:
    backgroundColor: "{colors.key-on}"
  switch:
    textColor: "{colors.muted}"
    rounded: "{rounded.pill}"
    height: "44px"
    padding: "8px 12px"
  switch-on:
    backgroundColor: "{colors.brass}"
    textColor: "{colors.engrave-ink}"
  program-card:
    backgroundColor: "{colors.screen}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
    padding: "14px 16px"
  station-row:
    backgroundColor: "{colors.card}"
    textColor: "{colors.paper-ink}"
    padding: "10px 8px"
  station-row-current:
    backgroundColor: "{colors.card-on}"
    textColor: "{colors.mark}"
  log-paper:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.paper-ink}"
    rounded: "{rounded.panel}"
    padding: "14px 18px 18px"
    typography: "{typography.print}"
  log-day:
    textColor: "{colors.paper-ink}"
    rounded: "{rounded.tab}"
    height: "44px"
    padding: "4px 10px"
  log-day-on:
    backgroundColor: "{colors.paper-ink}"
    textColor: "{colors.paper}"
---

# Design System: Needle & Dial

## Overview

**Creative North Star: "A Radio Left On in a Dark Room"**

The page is one object: a 1950s walnut table radio with a slide-rule dial, seen from the front at night. Its light comes from where a real receiver's light comes from. The dial glass glows amber once the tubes warm up, the red needle rides over printed numerals, the magic eye closes its green fan on a strong signal, and the pilot lamp in the power button turns red. Everything else is material and stays unlit: walnut veneer with grain and shading, brass trim rings, bakelite knobs, ivory push-button keys, grille cloth behind a nameplate.

The page is dark because of where it is used (a radio left on in a dark room, a phone in a pocket with the screen locked), and the darkness is warm: a brown-black room under a soft falloff of lamplight. Below the cabinet the world turns to paper. The Radio Log is a newspaper radio column on cream newsprint, with a double rule under its masthead, small-capital hour heads and a serif text face.

Density follows the object. The cabinet is crowded with controls, but each one is a physical thing with one job (a knob turns, a key presses, a switch slides, the dial drags), its label is a short engraving, and the program card speaks in the station's voice. The one confirmed rejection so far: generic dark app cards below the radio, where the spell used to break (the 28 Nov critique; Matt chose to extend the world under the cabinet).

**Key Characteristics:**
- Walnut, brass, amber glass, signal red and phosphor green on a warm near-black.
- Light only from things that are lit in a real radio; off means dim.
- Condensed gothic printing on the radio and serif reading text, a newspaper's pairing.
- State shown physically: keys travel, switches fill with brass, the needle sweeps.
- Radio first and widest; printed matter below it.

## Colors

Wood, brass and lit glass on a dark warm room, with two signal colors used only where a radio lights up.

### Primary
- **Filament Amber** (glass-hot): the lit color. Call letters on the program card and in station rows, the hot center of the dial glass, the hover color of links, the focus ring, the end of the progress fill. It means lit, on, here.
- **Dial Glass** (glass): the body of the lit dial, behind the scales.

### Secondary
- **Polished Brass** (brass): the trim rings around the grille and the dial, the filled segment of a switch, link text on the dark page, the ring around the current station's row, the start of the progress fill.
- **Tarnished Brass** (brass-d): the quieter ring around inner panels (tuning eye, program card, controls), switch outlines and empty preset outlines.

### Tertiary
- **Signal Red** (needle): the needle and the lit power lamp, and a darker red for station dots on the lit active band. Nothing else.
- **Magic-Eye Green** (eye): the tuning eye's phosphor and the kicker line on the program card that says what kind of thing is on.

### Neutral
- **Unlit Room** (night): the page background, under a radial falloff that warms to #2b1c12 at the top.
- **Shelf Shadow** (night2): the background of station rows.
- **Lamplit Ivory** (ink): reading text on the dark page.
- **Dusk Tan** (muted): secondary text: engraved labels, program lines, notes, the clock.
- **Ash** (faint): the least important text: the footer, rights notes and the card's next-program line. It is the quietest text color that still reads at 4.5:1 on the lamplit top of the page; nothing on the dark page goes quieter.
- **Walnut**, **Walnut Shadow** (walnut-d) and **Walnut Highlight** (walnut-l): the cabinet's veneer, always used together as a gradient lit from the middle, with fine grain over it.
- **Cabinet Seam** (line): hairline outlines on dark rows.
- **Newsprint** (paper), **Press Ink** (paper-ink), **Second Ink** (paper-ink2) and **Column Rule** (paper-rule): the Radio Log's sheet, its type, its quieter type (times, lengths, ended programs) and its rules.
- **Card Stock** (card) and **Printed Frame** (frame): the station guide card under On the dial, a shade dimmer than newsprint, with a fine brown rule printed 6px inside its edge. The station the radio is on is marked in red ink (#9c2a16) on a deeper tint (#e0cc9c).
- **Kraft** (kraft), **Kraft Ink** (kraft-ink) and **Kraft Second Ink** (kraft-ink2): the label on the back of the set, which carries How it works, the credits and the fine print.
- **Ivory Key** (key) and **Key Lettering** (key-ink): the preset key caps and what is printed on them. A key with no station saved looks the same, lettered lighter (#5a4428), like a blank station tab.
- **Static Coral** (trouble): the technical-difficulties line on the program card.

### Materials
The cabinet's parts each have their own small family of tokens, named for what they are, so a change to a part changes it everywhere it appears: the grille cloth (cloth, cloth-d, cloth-l, cloth-lo), the nameplate (badge, badge-ink), the dial glass unlit (dial-off, dial-off-d) and lit at its rim (glass-rim), bezels and inner panels (bezel-gap, panel, panel-d), the program card's dark glass (screen, screen-d) and its progress track (track), bakelite domes for the knobs and the power button (dome-hi, dome, dome-lo), the knobs' knurled rings and pointers (knurl, knurl-d, pointer), the power button's brass face and its legend (face-hi, face-lo, engrave-ink), its lit lamp (lamp-hi, lamp, lamp-lo, lamp-ink), the needle's cap and the station flag (cap), the preset keys' caps, pressed caps, front faces and lettering (key, key-lo, key-on, key-on-lo, key-skirt, key-skirt-d, key-ink, key-ink2), the engraving in the walnut (inlay), dark buttons and keyboard keys (button, kbd), and the lamplit top of the room (room-glow). Printed matter has its own: newsprint's inks, rules and tints (paper-ink2, paper-ink3, paper-line, paper-tint, paper-hi), the station guide's hover and marked rows and red ink (card-hover, card-on, mark), and the kraft label's rules (kraft-rule). Only black and white at partial opacity, used for shade and highlight inside these materials, stay as raw values.

### Focus
Every stop shows a 2px ring 2px outside it, in Filament Amber on the dark page and the cabinet, in press ink on paper and kraft, and inside the pill on the switches; each stands out at least 3:1 from what is behind it (measured by tools/gate_c.js).

### Named Rules
**The Lit-Things Rule.** Only what is lit in a real receiver glows: the dial glass while the power is on, the needle, the pilot lamp, the magic eye, and the amber call letters. Wood, brass, bakelite and paper never glow.

**The Readable-Quiet Rule.** Quiet text is quiet by color, never by opacity, and never below 4.5:1 on what is actually behind it (measured against the rendered pixels, not the nearest flat color): the footer's Ash, a key's blank tab, an ended program in the Radio Log.

**The Off-Is-Dim Rule.** With the power off the dial glass is dark, its printing a grey-brown, the eye at 15 percent and the station dots grey. Power on lights all of them together over 0.8 s, the way a radio warms up.

## Typography

**Nameplate Font:** Limelight, used once
**Printing Font:** Oswald (a reworking of Alternate Gothic), with an Arial Narrow fallback sized to it
**Reading Font:** Newsreader, with a Georgia fallback sized to it

All three are served from beside the page (fonts/, SIL Open Font License); nothing loads from a font service. Newsreader is a variable font with an optical-size axis, so its 13px notes are sturdier and its 30px titles finer than one master would draw them.

**Character:** a newspaper's pairing of a condensed American gothic and a text serif. The gothic is everything printed on the radio, screened onto the dial glass or engraved under the knobs, and the heads and call letters of printed matter. The serif is everything read: the program on the card, the notes, the Radio Log, How it works. Because Newsreader's x-height is small (0.43 em against Inter's 0.55), reading sizes run a step larger than a sans would need.

### Hierarchy
- **Nameplate** (Limelight 400, clamp(20px, 3.4vw, 34px)): the grille badge only.
- **Headline** (Oswald 500, clamp(24px, 3vw, 32px), 1.05, balanced): section heads: On the dial, Radio Log, How it works.
- **Title** (Newsreader 600, clamp(22px, 2.8vw, 30px), 1.12, balanced, two lines at most): the program on the card.
- **Call** (Oswald 600: 22px on the card, 20px on phones; 18px in station rows; 16px on preset keys, 15px on phones; 14px in the Radio Log): call letters, wherever they appear.
- **Body** (Newsreader 400, 17px, 1.5): How it works and other reading on the dark page.
- **Note** (Newsreader 400, 16px): the card's program line, notes under headlines, station-row programs, Radio Log listings.
- **Small** (Newsreader 400, 15px): the card's format line and links, the hint, the footer; 14px for the card's next-program line.
- **Dial** (Oswald 400, 14px; 12px on dials under 560px): the dial's numerals and band letters (drawn in SVG), progress times, the kicker, switch lettering, the POWER legend.
- **Label** (Oswald 400, 13px, Dusk Tan; 12px on phones): engravings under controls, the small labels over station-row slots.
- **Caption** (Oswald 600, 12px): the station flag; a preset key's frequency.
- **Print** (Newsreader 400, 16px, 1.3; hour heads in Oswald 500 14px capitals tracked 0.06em; call letters in Oswald 600): the Radio Log.

### Named Rules
**The Printed-On-The-Radio Rule.** Anything printed on the receiver (dial numerals, band letters, call letters, control engravings, the clock) is Oswald, and so are the heads and call letters of printed matter. Reading text is never Oswald.

**The Two-Voices Rule.** The page speaks in two voices, gothic and serif, plus the nameplate. A third family needs a role neither can play.

**The One-Nameplate Rule.** Limelight appears once, on the grille nameplate. It is never a heading.

**The Straggler Rule.** Paragraphs and list items wrap with `text-wrap: pretty` and headings and titles with `balance`, so no line ends on a lone word ("Archive.", "checked.") where a wider column could avoid it.

## Layout

One column, at most 1180px wide, with clamp(14px, 3vw, 32px) above and max(4vw, 14px) at the sides. A one-line header carries the tagline and the clock on a shared baseline; the cabinet follows at full width.

Inside the cabinet: the grille (54 to 96px tall), the dial (140 to 150px), then the face row, which is the tuning eye (120px wide), the program card and the controls (a three-by-two grid of Power, Tuning, Volume, Band, Tone and Seek), then six preset keys in a six-column grid. Gaps between panels run clamp(12px, 2vw, 22px); inside panels, 8 to 14px.

The program card has one fixed height in every state (252px; 230px on phones), so nothing below or beside it moves when the radio turns on, warms up, finds static, tunes a station or reports trouble. Inside it, the program title is held to two lines and the other lines to one; the progress bar and links sit at the bottom. A recording under a Creative Commons license adds a line under the program line: the credit, which gives way first on a narrow card, and the license's name, linked to the license (audit C3). On a phone it takes the format line's place, so the card keeps its height.

At 860px and below the eye narrows to 96px and the controls drop to a full-width row of three columns under the card. At 600px and below the radio is laid out for the phone and fits the first screen at 360 by 740: the tagline takes the full width (the phone's status bar keeps the time, so the clock goes), the grille slims to 42px and the dial to 92px, its scales closing in on the centre line (short enough that on an iPhone the keys clear Safari's floating bottom bar), the tuning eye becomes a 32px lamp beside the call letters on the card, and the control panel tightens to two rows: Power and the two knobs (52px, 48px under 340px) with the knobs' names beside them rather than under, then Band, Tone and Seek, whose switches say what they are and go unlabeled (their groups keep their names for screen readers). Each row spreads from edge to edge on its own, so the outer controls sit flush with the panel's edges, Power over the band switch and Volume over Seek, and both rows share a left and a right edge. Under about 420px the five switch segments and two seek buttons can't all be 44px wide in one row, so they narrow together with the panel, to no less than 30px, and stay 44px tall; none ever overlaps another. The six presets sit at the bottom, under the thumb, in two rows of three keys about 100px wide.

Below the cabinet, in order: a one-line hint (its keyboard half hidden on touch screens), then three pieces of printed matter lying on the dark table, each a different stock so they never blur together. On the dial is a **station guide card** (a row per station: call column, now, next, later; three columns at 860px, one at 600px). The **Radio Log** is a newspaper sheet with day tabs and a station picker over 300px newspaper columns with column rules. **How it works** is the **label on the back of the set**, kraft paper in two columns (the explanation and the jingle credits; the rights, station by station), and the page footer is that label's fine print, under the same printed frame. Section heads for the guide and the Radio Log sit on the dark page above their paper; the label carries its own title. Sections are 34 to 38px apart.

**The Radio-First Rule.** The cabinet comes first and runs the full width. Nothing sits beside it, and only the one-line header sits above it.

## Elevation & Depth

Depth is built the way the object is built: the cabinet stands on a long soft shadow, and every panel is set into it behind a bezel (a brass ring, a dark gap, then shade falling from the top edge). Knobs and the power button are bakelite domes lit from the upper left, casting a shadow below. Preset keys show their front face, a 5px band under the cap drawn as part of the key, which shrinks to 1px as the key goes down. The only light sources are the lit things in the Lit-Things Rule.

### Shadow Vocabulary
- **Cabinet stand** (`box-shadow: 0 30px 60px rgba(0,0,0,.6), inset 0 2px 0 rgba(255,255,255,.12), inset 0 -6px 14px rgba(0,0,0,.45)`): the cabinet alone.
- **Glass bezel** (`box-shadow: inset 0 0 0 3px var(--brass), inset 0 0 0 6px #1a120a, inset 0 10px 22px rgba(0,0,0,.7)`): the grille and the dial.
- **Panel bezel** (`box-shadow: inset 0 0 0 2px var(--brass-d)`, plus `inset 0 6px 16px rgba(0,0,0,.6)` on the program card): the tuning eye, card and controls.
- **Dome cast** (`box-shadow: 0 6px 12px rgba(0,0,0,.55), inset 0 -3px 6px rgba(0,0,0,.4)`): knobs and the power button.
- **Key** (`box-shadow: 0 8px 12px rgba(0,0,0,.4)`, pressed `0 3px 6px rgba(0,0,0,.4)`): preset keys. Their front face is not a shadow but a part: a key-shaped layer under the cap in key-skirt colors, showing 5px below it, 1px when pressed.
- **Needle** (`box-shadow: 2px 1px 3px rgba(40,16,8,.35)`): the needle's shadow on the glass. It is painted, not lit.
- **Lamp** (`box-shadow: 0 0 12px rgba(226,65,43,.45)` on the lit power face): emitted light, not depth, and the one glow on the page apart from the lit glass and the eye.

**The Travel Rule.** A pressed control moves. Keys drop 4px and lose their skirt; the power dome's face sinks under shade from the top. Hover never lifts anything.

## Shapes

Rounded rectangles nest concentrically: the cabinet at 26px, panels inside it at 12px. Key caps are 8px at the top and 12px at the bottom, the rolled front edge of a push-button. Seek buttons are 10px, paper controls 6px (printed matter is sharper than the cabinet), switches and the nameplate are pills, and knobs and the power button are circles. On the cabinet, edges are drawn as inset rings rather than borders; on paper they are real 1px rules, with a 3px double rule under the Radio Log's masthead.

## Components

### Buttons
Tactile and literal: every button on the cabinet is a part of the radio.
- **Power:** a bakelite dome, 70px (52px on phones, 48px on the smallest), POWER engraved in Oswald 14px (12px on phones) on its brass face. Off, a slow amber ring pulses around it every 2.2 s to invite the first press. On, its face becomes a red lamp (#d93a22 at the centre to #8c1d0b at the rim, deep enough for the white legend at 4.6:1) with a soft red glow. Pressing sinks the face.
- **Seek:** two dark 44px square buttons (a little narrower on the smallest phones) with a tarnished-brass hairline, carrying ◀◀ and ▶▶. Hover turns the hairline to polished brass; a press moves the button 1px down with shade from the top.
- **Preset keys:** six ivory keys in a row, 54px tall: the call letters (Oswald 16px) over the station's name and frequency ("Prairie · 1070") on any key at least 100px wide, or the frequency alone on narrower keys (a container query on each key). On phones they sit in two rows of three, about 100px wide and 46px tall: the call letters and frequency ("KRIE 1070", Oswald 15px and 13px) over the station's name (12px; only The Taper’s Section is cut short, and only below 360px). The station being played stays pressed: 4px lower, with a warmer amber cap. Holding a key saves the dial's frequency to it (0.9 s on a touch screen, so a resting thumb doesn't; 0.65 s with a mouse): the key sinks as the hold runs, springs back if let go early, and shows a brief ring of light when it saves. A key with nothing saved reads "Empty", with "· hold to save" where it fits, lettered lighter. Under the row, an engraving in the walnut (Oswald 500, 12px capitals, tracked 0.08em, #ead8b4) says how they work: "Press to tune · Hold to save this station"; it is also the key group's description for screen readers. When a hold saves over a key that held another station, the engraving says so for 10 s with an Undo in Filament Amber ("Saved KRCT to key 2 · Undo"; Ctrl+Z or Cmd+Z works too), then returns.

### Switches
- **Style:** pill-shaped segmented switches (AM / FM / SW for Band, Hi-Fi / Vintage for Tone) with a tarnished-brass outline and Dusk Tan Oswald 14px lettering, 44px tall and at least 44px wide (on phones under about 420px, narrower: see the phone layout).
- **State:** the chosen segment fills with polished brass and dark lettering; hover lifts an unchosen segment's lettering to ivory. Focus rings sit inside the pill (which clips anything outside it): amber on the dark segments, engraving ink on the brass one.

### Cards / Containers
- **Corner Style:** 12px panels inside the 26px cabinet.
- **Background:** the program card is a near-black gradient (#18120c to #0f0b07); station rows use Shelf Shadow; the Radio Log uses Newsprint.
- **Shadow Strategy:** panel bezels on the cabinet; see Elevation & Depth.
- **Border:** inset rings (tarnished brass on the cabinet, Cabinet Seam on rows, Column Rule on paper).
- **Internal Padding:** 14 by 16px on the program card, 12 by 14px on rows, 14 to 18px on the paper.

### Inputs / Fields
- **Knobs:** Tuning and Volume, 70px brass domes with a knurled ring and a dark pointer (52px on phones, named beside rather than under). They turn by vertical or horizontal drag, wheel or arrow keys; the tuning knob makes three full turns across a band.
- **Radio Log station picker:** a native select on paper: 1px rule outline, 6px corners, a lighter paper fill.

### Navigation
- **Radio Log day tabs:** outlined paper buttons, 44px tall, the day over its date in small type; the chosen day inverts to Press Ink on Newsprint. Today opens at what is on now: the hours already over fold behind a "Show earlier today" button, and after about forty listings the rest of the day folds behind "Show later today", so a morning visit isn't a 700-stop list. Another day opens the same way at 7 PM ("Show earlier tomorrow (12 AM to 6 PM)", "Show later on Monday (10 PM to 11 PM)"); a day short enough to print whole (one talk station's, 60 listings or fewer) isn't folded. Both folds are the same outlined paper button, and Today's move on as the hours pass (never while focus is inside the log).

### The Dial (signature)
Lit glass behind a brass bezel with two printed scales, AM above and FM below a centre rule. The active band prints darker; station positions are dots, labelled with call letters where the dial is wider than 560px. A red needle with a dark cap rides over both scales. Drag anywhere on the glass; arrow keys nudge it (Shift for ten steps); on release it settles onto a strong nearby station, and seeks and presets sweep it over 0.5 to 1.6 s.

On a dial too narrow to print call letters (under 560px), a **station flag** rides the needle while a station is tuned: a dark tab the color of the needle's cap with the call letters in Filament Amber (Oswald 600, 12px), on the right of the needle, or its left near the end of the scale. A finger tunes by sliding sideways or tapping; a swipe up or down that starts on the glass scrolls the page.

### The Tuning Eye (signature)
A drawn magic-eye tube: a green fan around a dark cap that closes as the signal strengthens, with a dark wedge for what is missing. Dim at 15 percent with the power off. On phones it is a 32px lamp beside the call letters on the program card.

### The Program Card
The radio's one modern liberty, kept in the radio's light: call letters in Filament Amber, the frequency and station name in ivory, the format in tan, a green kicker, the program title, a line about it, a progress bar from brass to amber with the elapsed and total time, and small links (the Archive item, and Report on GitHub, named for where it goes because sending a report needs a GitHub account, which How it works also says) with the next program's time (on phones there's no room for it beside the links; the station guide has it). The links are 22px lines with 44px hit areas. Trouble is said on the card in Static Coral, in the station's plain voice and never as an error code: a recording that won't load ("…wouldn't load, so here's something else until 9:30 PM"), a phone or browser pausing the radio, and the whole Internet Archive out of reach ("The Internet Archive isn't answering, so nothing can play; the radio keeps trying"), told apart from one bad file and cleared by the next recording that loads.

### The Station Guide
On the dial, printed as the card that came with the set: card stock with a printed frame, an "AM band" and an "FM band" head in Oswald capitals over a 2px rule, and a row per station divided by hairline rules. Each row is one button: the call letters (Oswald 600, 18px) and frequency, the station's name and format in the serif, then what is on now and the next two programs, each under a small Oswald time. Hover tints the row; the station the radio is on gets a deeper tint and red call letters. Rows update their text in place every 15 s, so focus stays where it is.

### The Back Label
How it works, set on kraft paper as the label inside a radio's back: the title in Oswald, two paragraphs, the jingle credits (one line per station: the recording under its ID) and the rights, station by station, as ruled lists with call letters in Oswald. The page footer continues it as fine print below a hairline, inside one printed frame drawn round both.

### The Radio Log
A newspaper radio column: a sheet of newsprint with day tabs and the station picker over a double rule, then hour sections in 300px columns with column rules, each hour under a small-capital head. Each listing is a time, call letters (Oswald, dotted underline; pressing tunes the radio, and the button fills the listing's height, 44px or more) and the program title (a link to its Archive item) with its length. The program on now sits on a darker paper tint and says "On now"; programs that have ended keep full ink in the secondary press ink (#5d4e38) and say "Ended". Focus rings on paper are press ink, not amber.

## Do's and Don'ts

### Do:
- **Do** keep light physical: only the dial glass, needle, pilot lamp, magic eye and amber call letters glow (the Lit-Things Rule).
- **Do** print everything on the receiver in Oswald, set everything read in Newsreader, and keep Limelight to the nameplate.
- **Do** show state with travel and light: keys drop 4px, switches fill with brass, the needle sweeps, the dial lights over 0.8 s.
- **Do** keep the cabinet first and full width, with bezels and panels nested at 26px and 12px.
- **Do** carry the radio's materials, or printed matter, onto everything below the cabinet: each piece a different stock (card, newsprint, kraft) in ink, never lit.

### Don't:
- **Don't** put generic dark app cards below the radio; that is where the 28 Nov critique found the spell breaking.
- **Don't** add glows, halos or light to wood, brass, bakelite or paper.
- **Don't** use Limelight for headings or anywhere but the nameplate.
- **Don't** let hover lift or move a control; pressing moves it.
- **Do** put a push button's name on its face (Power, the preset keys, the switch segments, the seek arrows) and a knob's or a switch group's name on the panel beside or below it: a knob's face turns, and a group's name covers both its choices. Power keeps POWER on its face; it is also the pilot lamp, and it answers the card's first instruction, "Press power".
- **Do** keep hover tints to devices that can hover (`@media (hover: hover)`): on a touch screen a tap leaves `:hover` stuck, and a row or a title stays tinted after the finger has gone.
- **Don't** write a raw color into the stylesheet: name it as a token for its material first (only black and white at partial opacity, for shade, are exempt).
- **Don't** draw depth with a zero-blur offset shadow; draw the part that would be seen (a key's front face) or a soft shadow with an offset.
