# PM-SALE - working notes

Single-file app: everything lives in `index.html` (HTML + CSS + JS). Deployed by pushing to `main` (GitHub Pages). Firebase project `pm-sale-d9f3d` (its own, since the split below), collections `pm_*`.

## Rules of the road
- **Version**: bump `APP_VERSION` on every push. Not structural -> last digit; structural (new page/collection/data field) -> middle digit, last reset to 0.
- **Preview before every push**: show the user an example of the result and wait for their explicit OK before pushing, every time. Screen change -> before/after screenshots (desktop and phone) using
  mock/sample data, never real customer data; print change -> a sample PDF; anything not visible -> a short before/after of the behaviour or text. A request to push given before the preview was shown does not count as the OK.
- **Firestore rules** live in the Console, not in this repo. `firestore.rules` here IS the full, directly-pasteable file now (paste the whole thing, Publish) - PM-SALE used to share Firebase project `bu-abb`
  with the sibling BU-ABB app (one physical ruleset, PM-SALE's own rules living as a marker-delimited block merged into BU-ABB's working copy at `Web/firestore.rules`), until split out onto its own
  project (`pm-sale-d9f3d`, `FIREBASE_CONFIG` in `index.html`) specifically so rules changes never need reconciling with another app's file again. A brand-new project needs a one-time
  `pm_config/bootstrap` doc created by hand in the Console BEFORE the very first sign-in (any field/value - the rule only checks it exists), so that person becomes admin instead of stuck "pending" with
  no admin able to approve them - delete it again right after. Client queries and rules change together (a non-admin's listeners use `.where('createdBy','==',uid)`; `pm_files` queries add `ownerId`).
  Always tell the user to publish the rules after changing them, and re-test with throw-away `pmtest.*@example.com` accounts.
- Reply in Thai, short. Decide instead of asking when a sensible default exists; confirm before destructive actions on real data.
- Patch `index.html` with small Python scripts that assert exact match counts; avoid bash heredocs with mixed quotes (write files with the editor tools). After a big edit run `python tests/static_test.py` (a bad replace once left `class="tab-panel"...` visible on the dashboard).

## Agent workflow
The agents live in `.claude/agents/`. A very small change (a few lines) or a question needs no agent.

| Agent | Owns |
|---|---|
| `ui-designer` | layout, styling, components |
| `database` | collections, fields, queries, listeners, `firestore.rules` |
| `developer` | application logic in `index.html`, bug fixes |
| `doc-editor` | Word files, PDFs, print layout |
| `code-reviewer` | read-only: logic bugs and regressions |
| `security-reviewer` | read-only: rules, auth, XSS, uploads |
| `ux-reviewer` | read-only: usability, design consistency, accessibility |
| `web-tester` | runs and writes `tests/` |
| `performance` | load, render and Firestore read cost |
| `release` | version, commit, push |

Order (skip a step that does not apply): `ui-designer` (new screen) / `database` (data change) -> `developer` -> `code-reviewer`, plus `security-reviewer` when
rules, auth, uploads or rendering of user input change, plus `ux-reviewer` when a screen changes -> `web-tester` -> `release`.
- Only one agent edits `index.html` at a time. Reviewers may run in parallel.
- Findings go back to the agent that owns that part, at most 3 rounds; then report what is stuck.
- `release` runs only when the user asks to push or deploy AND has approved the preview (see "Preview before every push" above).

## Design system: Neumorphism (Soft UI)
The whole app UI (not the printed PDF documents - see below) runs on a Neumorphism/Soft UI design system: every surface is "molded"
from one base colour (`--paper`/`--card`, both the same value - per the system's own anti-pattern rule "never a separate white/card
colour"), and shadows do all the work borders used to do. All the physics lives in `:root` as reusable tokens: `--shadow-ext`/
`-hover`/`-sm` (raised/"extruded" - the resting state for buttons, cards, panels, popovers) and `--shadow-inset`/`-deep`/`-sm`
(pressed/"carved" - wells for inputs, icon circles, the Gantt's scroll frame, and the `:active`/`.active` state of anything that
reads as "currently pressed or selected"). The shadow colour itself is two more tokens, `--sh-hi`/`--sh-lo` (RGB triples, not full
colours, so `rgba(var(--sh-lo),0.6)` composes cleanly) - dark mode only needs to override those two plus the base paper/ink colours,
and every `--shadow-*` token recomputes automatically since CSS custom properties resolve at use time, not at definition time.
`--line` is a soft translucent tint of `--ink-soft` - kept only for things that still want a plain divider (table row separators,
the Gantt's grid lines, a couple of `border-bottom` dividers in popovers) rather than a full shadow treatment, since those already
relied on `var(--line)` throughout the file and recolour themselves for free. `--paper-dim` is NOT identical to `--paper` (a
deliberate deviation from "same colour" for anything that must stay opaque against scrolled content behind it - the Gantt's sticky
frozen columns/header row, the sidebar strip, `.docno` chips) - it's a few percent darker, still visibly "the same material," but
solid enough that position:sticky cells don't let scrolled-past content show through a translucent fill.

**Palette history**: this started as a cool-grey palette (`#E0E5EC`/`#3D4852`/violet accent) taken from a Neumorphism moodboard.
The user later shared a separate warm-editorial design brief for the ปฏิทิน (Calendar) page (ivory canvas, terracotta accent,
sage/dusty-blue/amber categories) and then asked for that SAME warm palette across the whole app, with the Neumorphism shadow
system staying everywhere including the calendar - so the tokens were repainted warm rather than literally reusing the
calendar's own near-white `#faf7f2` - a base that light leaves too little headroom between its highlight and shadow tints for
the dual-shadow effect to read clearly, so it was deepened slightly while keeping the same warm hue. That first warm pass
(`--paper:#EFE7D9`) still read as "too orange/cream, hard on the eyes" once it covered the whole app rather than just one
page, so `--paper`/`--paper-dim`/`--card` were lightened and desaturated a second time to `#F6F2E9`/`#ECE4D3` - and the shadow
tone (`--sh-lo`) lightened and desaturated to match (`190,177,157`), since a paler base needs a softer shadow to stay
proportional. `--accent`/`--sun`/`--ok`/`--danger`/`--ink`/`--ink-soft` (`#C4623D`/`#CF9749`/`#7A8A6F`/`#AE4438`/
`#1A1714`/`#8B8178`) are unchanged - only the base surface moved, not the ink or accent colours. Dark mode follows the same
logic with a warm-espresso base (`#241C15`) instead of the earlier cool-slate one, and wasn't part of the "too orange" report
so its own tone is untouched.
**Current base (third repaint, asked for by the user)**: light = near-white neutral grey (`--paper:#F4F5F6`, `--paper-dim:#E8EAEC`, `--ink-soft:#666B71`, `--sh-lo:172,177,184`), dark = near-black `#0B0B0C` with
white `--ink`. The cream/espresso values above are history; the accent, sun and ok hues stayed. On black only the `--sh-hi` glow shapes a surface, `--line` has to be a translucent white, and
`--ok-ink`/`--danger`/`--cal-*-ink` need their own lighter dark-mode values - give any new `*-ink` token one too.

**Checkboxes inside `.field`** (the photo-set pickers, `#prjPhotoEquip`/`#prjPhotoInstall`) must be excluded from the generic
`.field input{...}` text-input styling (`.field input:not([type="checkbox"]):not([type="radio"])`) - that rule's `width:100%`
+ `box-shadow:var(--shadow-inset)` turned every checkbox caught by it into a full-width rounded "well" with the tiny checkbox
lost inside it, reported directly from a screenshot. `.field input[type="checkbox"], .field input[type="radio"]` get their own
minimal reset instead (`width:16px; box-shadow:none; accent-color:var(--accent)`). Checked the rest of the app for the same
`.field`-wraps-a-checkbox trap; every other checkbox in the app lives outside a `.field` (`.cal-cat-row`, the column-picker
lists, `.trash-cb`, the Gantt's `.g-chk-input`, the disabled สถานะงาน cells) with its own dedicated, already-correct rule.

**Scrollbars** are restyled globally (`*{ scrollbar-width:thin; scrollbar-color:... }` for Firefox, `::-webkit-scrollbar*` for
Chromium) to a thin warm-toned thumb instead of the browser's flat default, which clashed with the rest of the palette on
every scrollable region at once (`.content`, `.cal-root`'s own scroll box, `.table-scroll`, the Gantt's `.plan-scroll` frame,
modals, popovers) - one global rule rather than restyling each scroll container individually.

**Fonts**: `Chillax` (Latin letters + numbers) paired with `RSU` (Thai) - both local font files under `fonts/` (the user's own,
loaded via `@font-face`, not a font pairing Claude picked), replacing the Google-Fonts pairs used earlier in the session. Every
font-family list puts Chillax first (`'Chillax','RSU',sans-serif`) - it has no Thai glyphs at all, so Thai text (nearly everything
in this app) falls straight through to RSU per-codepoint, while Chillax wins for the Latin/numeric text it does cover (doc numbers,
part codes, English labels). `Noto Sans Thai`/`Sarabun` are still loaded from Google Fonts, but ONLY as the printed handover
document's own fallback fonts (see "Printing" below) - the on-screen app no longer uses either. `.btn` (primary actions) takes the
system's `rounded-2xl` (16px) spec literally and is filled solid `--accent`; small inline pills that were already fully round
before this (`.icon-btn`, `.badge`, `.filter-control`, `.page-btn`, `.subtab-item`) kept their `rounded-full` shape, read as the
system's own "Inner Elements: 12px or rounded-full" token rather than the primary-button token. Status colours (`--sun`/`--ok`/
`--danger`/`--gray` and their `-soft` tints, `.badge.*`) keep their original semantic meaning (pending/active/ended/warning/danger)
- since every badge/status rule already reads from these variables rather than hard-coded hex, repainting the tokens re-skinned
all of them with no per-rule edits needed at all.

**Deliberately left outside this system**:
- **The printed handover document / Action Plan PDF** (`@media print`, every `.pr-*`/`.ho-*` rule) - untouched, including its own
  font-family list. It's a formal business document measured against `docs/handover-template.docx` (TH Sarabun New, navy/gold),
  not a screen surface, and Chromium's print engine doesn't render soft box-shadows the same way anyway.
- **Dense data tables** (`td`/`th`, list rows) - rows stay flat with a thin `var(--line)` divider inside one outer `--shadow-ext`/
  `--shadow-inset` panel/frame, rather than every row or cell getting its own dual shadow - real neumorphism examples nest a "flat"
  content region inside one raised/carved container rather than stacking shadows per row, and doing the latter here (hundreds of
  `<td>`s) would be both visually heavy and a real paint-cost concern.
- **The Gantt's per-task bar colours** (`PLAN_COLORS`) and the PDF viewer's own page canvas (`.pdf-page` stays literal white) -
  categorical/functional colours unrelated to the neutral chrome; recolouring a chart palette or making a rendered document page
  look tinted would hurt legibility for no visual-identity benefit.
- **Dark mode's exact shadow values** are this session's own extension, not part of any source spec (both palette briefs only ever
  gave a light version) - a lighter warm tint standing in for the "light source" shadow and near-black for the "falls away" shadow,
  following the same dual-shadow physics as light mode.

## Login: always lands on แดชบอร์ด
`auth.onAuthStateChanged()`'s successful-sign-in branch calls `showTab('dashboard')` directly rather than
`showTab(currentTab)` - a direct request ("ทุกครั้งที่ Login ให้ไปหน้าแดชบอร์ด...เป็นลำดับแรกเสมอ") after noticing a
fresh sign-in could land back on whatever tab a PRIOR session had open. `currentTab` is a plain module-level variable
(`let currentTab = 'dashboard'`) that `showTab()` updates on every navigation but `showSignedOutUI()` never resets on
sign-out - on a genuine full page reload this never mattered (the variable's own initializer already puts it back at
`'dashboard'` before anything runs), but signing out and back into a DIFFERENT (or the same) account inside the same
already-open browser tab - no reload in between - left `currentTab` holding whatever page was open when the previous
session ended, and the old `showTab(currentTab)` call would silently reopen it instead of the overview page every
future login is supposed to start from.

## Dashboard: donut gauge + monthly bar chart + segmented toggle
Reworked to echo a reference "UI Widgets" neumorphism moodboard the user shared, using the app's own real data rather than
copying the reference's own decorative widgets one-for-one (a heating-control icon, a heart/favourite toggle, a sign-up form etc.
have no PM-SALE equivalent, so weren't added). Three concrete pieces came out of it:
- **Status donut** (`renderStatusDonutArcs()`, `#dashDonutSvg`) replaces the old flat "สัดส่วนสถานะ" linear split-bar with a
  radial gauge - three stacked `<circle>` elements sharing one center/radius, each given a `stroke-dasharray`/`stroke-dashoffset`
  slice sized to its share of the total and rotated together via `transform="rotate(-90 60 60)"` so the first segment starts at
  12 o'clock, sitting over a plain `--paper-dim` track circle. The total count sits in the middle (`#dashDonutTotal`,
  absolutely-positioned over the SVG) - this is a genuine extension of the existing 3-way pending/active/ended split, not an
  invented metric, since a single-value gauge (like the reference's own "Peak Demand 88") doesn't fit data that's already a
  3-way breakdown. The legend beside it (`#dashSplitLegend`) is unchanged in content, just laid out in a column next to the
  gauge instead of below a bar.
- **Monthly bar chart** (`monthlyStartCounts()`, `#dashBars`) is the reference's weekly bar-chart widget, adapted to data this
  app actually has: PM-SALE jobs carry no day-of-week meaning of their own, so the 6 bars are the last 6 months by `startDate`
  count instead, with the current month highlighted in `--accent` (`.dash-bar-col.current`) the same way the reference
  highlights one weekday. Bar height is `count / max(counts) * 90px`, floored at 8px so an empty month still shows a visible nub.
- **Segmented toggle**: `.subtabs` (already shared by the dashboard's ซื้อขาย/โครงการ switch and the audit log's sub-tabs) changed
  from a row of separately-raised pills to a proper segmented control - the track itself is now one shallow inset groove
  (`box-shadow:var(--shadow-inset-sm)` on `.subtabs`) and the active option pops up out of it (`--shadow-ext-sm` on
  `.subtab-item.active`), matching the reference's ACCOUNT/CLIENT switcher and the same raised-vs-pressed language used
  everywhere else in the Neumorphism system above. Both existing call sites (`#dashJobBar`'s two buttons, now wrapped in a
  `.subtabs` div; the audit page, already wrapped) picked this up with no JS changes.

## แผนดำเนินงานโครงการ list: per-project topic tracker
Each card on the Action Plan LIST page (`renderPlanList()`, `#planCards` - not the Gantt chart you get after clicking
into one project) shows a compact vertical step tracker of that project's own plan topics (`planTrackHtml()`), replacing
what used to be a single "N หัวข้อ · ดำเนินการแล้ว X/Y" text line with nothing else - added after a screenshot-driven
UI-component brief (a shadcn-style "order/process tracker": done rows checked with a green connector, one live row with
a pulsing marker, pending rows muted), adapted to this app's own Neumorphism tokens rather than the brief's literal
light-mode palette, and confirmed with the user to apply to the LIST page's cards specifically, not the per-project
Gantt detail view. The project's own start–end date range line that used to sit under the customer line was dropped
entirely ("ส่วนเวลา เอาออก") - a tracker row shows only its state and title, not a date. Rows are the project's `plan[]`
topics **in their own existing order** ("ลำดับ อ้างอิงจากหัวข้อใหญ่ของโครงการ") - never re-sorted by date or urgency -
and each topic's state is one of `done` (checked wherever it falls, even if a later topic finished first out of order),
the single `live` row (the FIRST not-yet-done topic walking the list in order - there is always at most one), or
`pending` (every not-done topic after that one, muted). A topic that is itself `late`/`soon` (via the existing
`topicState()`) gets a small badge next to its title using the same `badge expired`/`badge soon` classes the old
summary line's late/soon counts used to show, so that signal wasn't lost, just moved onto the specific row it applies
to instead of a page-level count. Below each topic's title, its own sub-items (`t.subs[]`, หัวข้อย่อย) are listed as one
muted line joined by " · " ("ส่วนข้อความด้านล่างหัวข้อใหญ่ ให้แสดงหัวข้อย่อยของโครงการ") - plain descriptive text, not a
second level of tickable rows, since editing still happens in the full Gantt after clicking into the project. The
connector below a row's own marker (`.plan-track-marker-col::after`) is colored per that SAME row's state (green if it's
done, muted otherwise) rather than needing to know its neighbour's state, so a topic can be inserted or removed from
`plan[]` without any row needing to recompute another row's connector color - each row really does own its own
connector, per the original component brief's own implementation note.

## แผนดำเนินงานโครงการ list: per-project progress widget (segmented ring) on each card
`renderPlanCardProgress(p, sm)` (called from `renderPlanList()`, rendered inside each `.plan-card` right above the
existing `planTrackHtml(pr)` topic tracker) adapts a "Premium Progress Widget UI" reference image the user shared,
translated from its own violet palette into this app's warm Neumorphism tokens. **This first shipped on the
per-project DETAIL page** (`renderPlanDetail()`, a full-size panel between `.plan-head` and the Gantt table) **and was
moved here instead right after**, per a direct correction pointing at a screenshot of the LIST page ("เอามาแทนหน้านี้
ส่วนที่แก้ไป เอากลับมาเป็นแบบเดิม" - put it here instead, put back what I edited the way it was) - a card view
showing several projects side by side is where a compact per-project ring actually earns its place, one per card, and
`renderPlanDetail()`/`#planMeta` reverted to exactly their pre-widget content (the plain-text "ดำเนินการแล้ว X/Y
ขั้นตอน (Z%)" line plus late/soon badges, no widget on the detail page at all any more). It originally paired a
circular % ring with a "Weekly Activity" Mon-Sun bar chart, like the reference image; a screenshot later circled that
bar row directly and asked for it to go entirely, AND for the ring itself to stop being one smooth percentage arc and
instead "have a count matching the number of main topics" with each slice identifiable as "หัวข้อที่ 1", "หัวข้อที่ 2"
etc - both changes are reflected below, there is no bar chart on this card any more:
- **`planTopicsRingSvg(topics)`** draws a SEGMENTED ring - one slice per หัวข้อใหญ่ (topic), not one arc for the
  overall percentage - using the same cumulative `stroke-dasharray`/`stroke-dashoffset`/`rotate(-90)` technique
  `renderStatusDonutArcs()` already uses for the dashboard's 3-way donut (see "Dashboard" above), just one equal-width
  slice per topic instead of one slice per status group, sized down (`R=22`, `viewBox 0 0 58 58`) the same way the
  ring's own earlier single-arc version was. Each slice is shortened by a small gap (`Math.min(4, seg*0.3)`) rather
  than drawn against a full background track circle underneath - a pending topic's slice is literally the same muted
  `var(--paper-dim)` a plain track would have used, so with no full track circle behind it, the GAPS (showing the
  card's own background through) are what make the ring visibly read as N divisions, not the color. A done topic's
  slice is `var(--ok)`; the single "live" topic (the first not-yet-done one in plan order - the exact same walk
  `planTrackHtml()` already does for the tracker right below this widget, reused here rather than re-derived
  differently so the ring's colors can never disagree with that tracker's own markers) is `var(--accent)`.
- **Each slice carries BOTH a native SVG `<title>` (mouse hover) and `tabindex="0" role="img" aria-label="..."`**
  (keyboard/screen-reader) - the same two-channel tooltip pattern a ux-reviewer health-check pass already added to
  the old weekly bars for the same reason (without SOME accessible text, a purely-visual slice/bar carries no
  information at all on a touchscreen) - carried over to the ring's own slices now that the bars are gone. The label
  text is `"หัวข้อที่ N: <topic title> (<เสร็จแล้ว|กำลังดำเนินการ|รอดำเนินการ>)"`.
- **The center `%` number stays the overall leaf-based percentage** (`sm.progress`, from `planSummary()`) rather than
  switching to a topic-count-based number itself - deliberately left as a holistic figure independent of however many
  slices the ring happens to be divided into (a topic WITH its own sub-items still counts as just one ring slice, but
  contributes multiple leaves to this percentage), rather than forcing the two numbers to always agree.
- **The two stat lines below the ring are unchanged**: `currentLang`-aware (`currentLang === 'en' ? ... : ...`, the
  same composite-string pattern `renderPager()` already uses) rather than hardcoded Thai, and worded to match
  `renderPlanDetail()`'s own `#planMeta` phrasing for the identical number ("ดำเนินการแล้ว X/Y ขั้นตอน") so the same
  metric never reads as two different numbers across the list and detail pages.
- **The widget still renders nothing at all** for a project with no plan topics yet, guarded by the same `sm.steps`
  check `renderPlanList()` already uses to decide between the topic tracker and the "ยังไม่มีแผนดำเนินการ" empty
  state - nothing real to show a ring (segmented or otherwise) for yet.
- `planWeeklyActivity()` (the helper that fed the old bar row) and the `.plan-card-weekly-bars`/`-bar-col`/`-bar` CSS
  classes were deleted outright as dead code along with the row itself - nothing else in the app used them. The
  reference image's own small upward-trend sparkline was never built at all (a prior decision, still true) - this app
  has no historical "% complete over time" series to chart honestly, and a card has no room for a third stat line
  anyway.

## ปฏิทิน (Calendar)
A top-level page (its own permanent rail icon, next to แดชบอร์ด - not folded into a group, same reasoning as dashboard/Action
Plan). It shipped first as a deliberately separate "warm editorial" design system, then was folded into the shared Neumorphism
tokens above once the user asked for one consistent look everywhere - `.cal-root` (`= #tab-calendar`) now just reuses
`var(--paper)`/`var(--card)`/`var(--shadow-*)`/etc like every other page, plus two hue-only tokens for its own two categories
that don't already have a shared semantic colour (`--cal-blue` for โครงการ, `--cal-plum` for นัดหมาย - sale/plan/delivery reuse
`--accent`/`--ok`/`--sun` directly). `.cal-root{ margin:-32px -36px; }` still cancels out `.content`'s own padding so the page
reads as a full-bleed canvas; `.cal-topbar{ position:sticky; top:0; background:var(--paper); }` **must stay fully opaque** -
it briefly shipped with a translucent `rgba(...,0.92)` + `backdrop-filter:blur()` background (copied from the original design
brief) which let scrolled-away content underneath show through as a blurred, overlapping mess once the page had enough rows
to scroll - a real regression caught from a screenshot, not something a computed-style test would have flagged.

**`.cal-root` scrolls itself** (`height:calc(100% + 64px)` - the `+64px` exactly cancels `.content`'s own 32px top+bottom
padding so the box still coincides with `.content`'s edges rather than overflowing it; `+40px` in the `max-width:760px`
version, matching `.content`'s smaller 20px mobile padding; `overflow-y:auto` on `.cal-root` itself) instead of relying on
the shared `.content` scroll container the rest of the app uses. `position:sticky` needs an unambiguous nearest *scrolling*
ancestor to stick against, and depending on it also being `.content`'s job for every other tab made that ambiguous enough
that the sticky topbar worked in some viewports/checks (`scrollTop` assigned via JS) but not for the user's own real
mouse-wheel scroll in an actual browser - giving the calendar its own dedicated scroll box removed the ambiguity outright.
Verify a scroll-locked header like this with a real `page.mouse.wheel()` in a test, not just a JS-assigned `scrollTop` -
they can disagree on which element sticky treats as the scrolling ancestor.

All event categories except นัดหมาย are derived, read-only, from records the app already has (`buildCalendarEvents()`):
- **ซื้อขาย** - a sale's own `startDate` ("สั่งซื้อ").
- **โครงการ** - a project's `startDate` ("เซ็นสัญญา") and `endDate` ("สิ้นสุดสัญญา").
- **แผนดำเนินการ** - every Action Plan leaf step's own due date, via the existing `planLeaves(p.plan)` helper (same one the
  Gantt chart uses), titled with the step's own name.
- **ส่งงาน/ประกัน** - each entry in a project's `deliveries[]` (by its own `date`) and the computed warranty expiry
  (`projectWarranty(p).expiry`) share one bucket, since both read as "something falls due" for the same audience.

- **เคสบริการ** (`caseCalendarEvents()`, own hue `--cal-teal`) - every case on its `openDate`, and while still open also on its SLA due date (live from `caseDue()`, so it moves with the holidays). An overdue
  case sits on **today** in red (`.late`) until closed; more than two overdue collapse into one line that opens the filtered case list, so they never crowd out the day's other records. Everyone sees
  every case (user's decision). Alerts go first in `buildCalendarEvents()` because a month cell shows three chips. `calNavBadge` on the rail shows the same number as `caseNavBadge`. Clicking opens `openCaseView(id)`.

Clicking one of the first four calls `openProjectView(id)` - hands off to that job's own read-only view modal, same as clicking a
row on the ซื้อขาย/โครงการ list. Because none of these dates carry a time-of-day (`startDate`/`endDate`/etc. are plain
`YYYY-MM-DD` strings), the original reference design's hourly time-grid, current-time line, and side-by-side
overlapping-time-slot split were all left out - there's no time component to position them against - and every event instead
renders as a whole-day chip (`calChip()`) inside whichever view is active: **เดือน (month, default)** - a traditional 6-row
grid, up to 3 chips per cell plus a "+N เพิ่มเติม" overflow count; **สัปดาห์ (week)** - 7 day columns, each stacking that
day's chips vertically; **วัน (day)** - a single large-format agenda list for one day. The topbar's month/year title uses
`MONTH_TH_FULL` (full Thai month names) rather than the abbreviated `MONTH_TH` used everywhere else in the app (`fmtDate()`
etc.), since this page's own header was specifically asked to spell the month out in full.

**Jumping to an arbitrary date**: the calendar mark (`#calJumpBtn`, top-left) opens a native `<input type="month" id="calJumpDate">`
(`showPicker()`, sized to 1x1px and hidden - it's a real form control, just not one meant to be seen directly) rather than a
persistent mini-month grid in the sidebar - the sidebar's own mini-calendar was removed and "ปฏิทินของฉัน" moved up to take
its place, per the user's own call that a small always-visible grid wasn't worth the space next to a one-click native picker
that already handles jumping years back or forward faster than paging a mini-grid month by month. `type="month"` (not `date`,
the original choice) was asked for specifically so the picker itself only ever offers month+year, no day - its `value` is
`"YYYY-MM"`, so `calGoToDate()` gets `+'-01'` appended (jump to the 1st of that month) and `renderCalendar()` fills the
control back from `calRefDate` via `.slice(0,7)` rather than the full `calYMD()` string.

**นัดหมาย (appointment) is the one real thing this page lets you create.** Unlike the others, it
has an actual time-of-day and its own Firestore collection, `pm_appointments` (`title`, `date`, `time`, `customerId`/
`customerName`, `mode:'visit'|'online'`, `location` (mode `visit`) or `link`/`meetingId`/`passcode` (mode `online`),
`createdBy`/`createdAt`) - scoped and rule-gated exactly like `pm_customers` (own-`createdBy` read/write for a non-admin, admin
sees everything; see `firestore.rules` - **publish it before this feature works for a non-admin**). It has no soft-delete: an
appointment is a personal scheduling note, not business data, so "ลบ" in `#appointmentModal` calls `.delete()` for real rather
than routing through Trash. "+ รายการใหม่" opens that same modal directly (`openAppointmentModal(null, calYMD(calRefDate))`,
pre-filling the date/time inputs to whatever day is currently focused) - there's no dropdown to also create a sale/project from
here any more, since the page's purpose was reframed specifically around booking appointments, not general record creation.
The mode toggle (`#apptModeSwitch`) reuses the shared `.subtabs`/`.subtab-item` segmented-control classes directly; picking
"เข้าพบลูกค้า" shows only the location field, "ออนไลน์" shows link/meeting-ID/passcode instead (`setApptMode()` toggles both the
active class and each field group's `display`). Editing reopens the same modal pre-filled (`editingAppointmentId` set) rather
than a separate view-then-edit step like the ซื้อขาย/โครงการ pattern - a single-owner scheduling note doesn't carry the same
multi-editor risk that pattern exists to guard against. Its time is two plain `<select>`s (`#apptHour` 00-23, `#apptMinute`
00-59, joined as `"HH:MM"`) rather than `<input type="time">` - a native time input's displayed format (12h AM/PM vs 24h)
follows the browser/OS locale rather than anything the page controls, and the user specifically wants 24-hour shown
regardless of whoever's machine is looking at it.

"ปฏิทินของฉัน" category checklist (`calActiveCats`, a real filter - unticking a category hides it from the grid and the
up-next list) and "ถัดไป" mini-agenda (next 6 upcoming events, ignoring the search box but respecting the category filter)
are driven off the same single `calRefDate`/`calActiveCats`/`calSearchTerm` state and `buildCalendarEvents()` call - there's
no separate data path per widget. `calYMD()`/`calParseYMD()` format and parse `YYYY-MM-DD` using local date components
(never `toISOString()`, which converts through UTC and can roll the date back a day
depending on the browser's timezone offset).

## Language: English overlay
A toggle in the rail menu (`#langToggleBtn`, next to the dark-mode toggle - same `localStorage` persistence pattern,
`pm-sale-lang`) switches the whole on-screen app between Thai (the real, permanent content of every hardcoded string in
the HTML and every `render*()` function) and English. **The underlying content never becomes English** - rewriting every
one of the hundreds of Thai strings across a 5000+ line single file to route through a translation-key helper would be a
far larger, far riskier refactor (every future patch would touch a key AND a dictionary entry instead of just a string),
so English mode works as a dictionary-driven overlay instead: `I18N_EN` maps an exact Thai phrase to its English
translation, and `translatePage()` walks the live DOM (text nodes, plus `placeholder`/`title`/`aria-label` attributes)
swapping any EXACT match. The original Thai is stashed on the node itself (`node.__pmTh`) the first time it's touched, so
switching back to Thai is a plain restore from that stash, not a second dictionary or a page reload. Matching is
exact-string, never substring, specifically so a customer's or project's own typed name is only ever at risk of being
mistranslated if it happens to be byte-for-byte identical to a UI phrase like "บันทึก" - the same trade-off any
dictionary-overlay i18n approach accepts when it doesn't fully separate template from data (this is what "ยกเว้นข้อมูลที่
กรอกเอง" - except self-entered data - meant in practice: never touch dynamic data by construction, not by detection).

Because nearly everything in this app re-renders via fresh `innerHTML` throughout normal use, the SAME debounced
`MutationObserver` that already drives `applyAria()` (`document.body`, `childList`+`subtree`) also re-runs
`translatePage()` on whatever just changed, whenever `currentLang === 'en'` - this is what makes newly-created Thai
nodes (a freshly re-rendered table, a modal that just opened) get caught the moment they appear, with no need to hook
every individual `render*()` call site by hand.

`applyLanguage()` itself also calls `renderActiveTab()` (guarded by `if (currentUserUid)`, so it's a no-op at the
pre-login `applyLanguage(savedLang)` call that restores the saved language on page load) right after `translatePage()`.
This was added after a real report that toggling the language left some things showing the old language until the
person switched tabs and back - the pieces below that pick their own Thai/English string directly off `currentLang`
(rather than a fixed string translatePage() can match) only regenerate that string when their OWN render function
next runs, which otherwise wouldn't happen until something else (a filter change, a Firestore snapshot, navigating
away and back) re-rendered that specific tab. Re-rendering the currently-open tab on every toggle is what makes the
switch feel instant instead of lagging one navigation behind.

**Two kinds of string need a different fix, not the dictionary:**
- **Composite strings** that mix a translatable word with dynamic data in the same text node - `renderPager()`'s
  "5 รายการต่อหน้า · 1–10 จากทั้งหมด 23 รายการ" line, for instance - can never exactly match a dictionary key once the
  numbers are filled in. `renderPager()` picks its own words directly off `currentLang === 'en' ? ... : ...` instead of
  relying on the overlay; any other composite string added later should follow the same pattern rather than trying to
  force it through `I18N_EN`.
- **Thai month names inside `fmtDate()`-style output** ("24 ก.ย. 2569") hit the same problem constantly (dates appear
  everywhere), so they get their own substring pass, `translateMonths()` / `MONTH_SUBSTR_EN`, applied after the
  whole-node dictionary check - safe as a substring replace specifically because Thai month abbreviations/names are
  long, punctuation-bearing, unlikely tokens. Buddhist-era year numbers are left as-is in both languages - that's a
  calendar-system choice, not a language one, outside this feature's scope. Single-CHARACTER Thai tokens (the
  ปฏิทิน's own day-of-week headers, "จ"/"อ"/"พ"...) are deliberately NOT in the dictionary or given a substring pass -
  a bare one-character match is too collision-prone (a user's avatar-initial letter could coincidentally BE one of
  them) - `CAL_DOW`/the month-grid's day row pick `CAL_DOW_EN`/an English array directly off `currentLang` instead,
  the same targeted pattern as the pager.

**Search-box placeholders and the `<p class="panel-note">` explanatory paragraphs are now covered too** - both were
flagged directly as an incomplete-translation report ("ตรงช่องค้นหา กับคำอธิบายจะเป็นภาษาไทยอยู่"), reversing the
"known gap" this section used to describe. All 10 page-specific search placeholders (ซื้อขาย/โครงการ/แผนดำเนินการ/
equipment/warehouse/serviceWarehouse/catalog/customers/users/audit - the calendar's own `#calSearchInput` already had
one) and every static panel-note across the app were added to `I18N_EN`, extracted programmatically from the live HTML
(a small Python script, not hand-retyped) specifically so the Thai dictionary KEY is guaranteed byte-identical to what
`translatePage()` will actually look up - a hand-typed multi-clause Thai string is exactly the kind of key that silently
fails to match on a single mistyped character, with no error, just a paragraph that stays Thai. A panel-note wrapping
part of its text in `<b>` (the ซื้อขาย/โครงการ list notes' own `<b>ซื้อขาย</b>`/`<b>โครงการ</b>` lead-in, and the item-status
lock note's `<b>ล็อคของ</b>`/`<b>ทันที</b>`) splits into MULTIPLE sibling text nodes at each tag boundary, each needing
its own dictionary entry - and since Thai has no inter-word spaces but English does, a fragment translation needs an
explicit trailing/leading space of its own at that boundary (`'immediately '`, `'...to '`) or the reassembled English
reads as one run-on word ("warehouseimmediately") - trimmed only for the dictionary LOOKUP, not for what actually gets
written back into the node's rendered text. The two `photosEquipHint`/`photosInstallHint` panel-notes are NOT static -
`addProjectPhotos()`'s caller sets their `textContent` from a template string mixing static wording with a live
`fmtBytes()` byte count and a `sale ? 'ซื้อขาย' : 'โครงการ'` branch - a composite string can never exactly match a
dictionary key once the number is filled in (the same limitation `renderPager()` already worked around), so it was
made `currentLang`-aware directly instead, picking its own English or Thai template string rather than going through
`I18N_EN` at all. The printed
handover/Action Plan PDFs (`#printArea`) are explicitly excluded from `translatePage()` and always print in Thai
regardless of the on-screen language, since the document must keep matching `docs/handover-template.docx` exactly (see
"Printing"). The two `"แผนดำเนินการ (Action Plan)"` labels found during this work (a nav tooltip and a page title) had
their redundant English half removed, since a real language toggle makes a permanently-bilingual label just show the
same name twice depending on which language is active.

## Data model (short)
`pm_projects` (`jobType` sale | project; items[] link to `pm_warehouse` (goods, `kind:'good'`) or `pm_serviceWarehouse` (services, `kind:'service'`, `svcId` instead of
`whId` - see "Service warehouse" below); plan[] for projects; `docNo`, `contractNo`, `poNo`; project installments: `installmentTotal`, `installmentNo` (last delivered,
printed as "3/4"), `deliveries[]` written by the "ส่งงาน" dialog; the โครงการ list's own "งวดงาน" column/filter reads `currentInstallmentStage()` - the next undelivered
installment, or the last one once everything is in - not `installmentNo` directly; `closedAt`/`closedBy`, ซื้อขาย only - see "ปิดงาน" below), `pm_customers`, `pm_companies`,
`pm_warehouse` (quantity, serials[], `historyCount` - a withdrawal/return entry itself now lives one-per-document in a `history` SUBcollection instead of an inline
array, see "Health-check pass, round 2" below; an item saved before that change may still carry a FROZEN inline `history[]` too, capped at 500), `pm_serviceWarehouse`
(same shape minus quantity/serials/history - services aren't stocked), `pm_counters` (SO/PJ + yyyymmdd -> n; the admin session raises them via `syncDocCounters()`),
`pm_catalogs` + `pm_catalogChunks`, `pm_files` (attachments, base64 <=650 KB each stored in a sibling `blob/content` subcollection doc rather than inline on the metadata
doc itself - see "Health-check pass, round 2" below - an OLD row saved before that change still carries it inline - 8 per project; a `role:'closing'` one is the ปิดงาน
signed document instead, exactly one per job, not one of the 8), `pm_photos` (handover photos, base64 <=900 KB
each - see "Handover photos" below), `pm_users` (`status` approved|pending|rejected; no status = approved; `thaiFirstName`/
`thaiLastName`/`engFirstName`/`engLastName`/`phone`/`position`/`avatarBase64` - see "ผู้ใช้งาน" below),
`pm_pendingRoles` (invites, same extra fields as `pm_users` above - copied over onto the real profile at first sign-in),
`pm_auditLog`/`pm_errorLog` (immutable), `pm_appointments` (ปฏิทิน's own นัดหมาย records - see
"ปฏิทิน (Calendar)" below; no soft delete, a real `.delete()`), `pm_travelExpenses` (ค่าเดินทาง - a personal log for every
approved user, own-`createdBy` scoped like `pm_customers`, its one photo per trip inline on the same document rather than
a separate collection - see "ค่าเดินทาง" below), `pm_cases` + `pm_settings` (see "เคสบริการ" below). Soft delete = `deletedAt`; the Trash tab (admin) restores / purges.

## Menus
ซื้อขาย (`tab-sales`, `#salesBody`) and โครงการ (`tab-projects`, `#projectsBody`) are separate menus over the same `pm_projects` collection; `renderJobs(kind)` draws both. There is no job-type select/filter/column any more: `openProjectForm(id, kind)` sets the hidden `#prjJobType` from the menu.
The Dashboard switch, the Warranty page and the Customer pop-up still mix both kinds.

## Sidebar groups
Most of the rail's pages are folded into 4 group buttons (`.nav-item[data-group]`) instead of each having its own permanent icon: hovering one with a mouse (tap/Enter on touch and keyboard) opens
`#navGroupPopover`, a `position:fixed` flyout (fixed rather than the plain-`absolute` `.rail-menu-popover` gear popover, because these buttons sit inside
the scrollable `#railNavScroll` and a plain-absolute popover would get clipped the same way `.nav-tooltip` did before - see the "Sidebar: icon rail" note
in the sibling BU-ABB app's CLAUDE.md for the original bug this mirrors) listing that group's real pages, built fresh on each open by
`renderGroupPopover()` from `NAV_GROUPS`/`NAV_ICONS`/`NAV_LABELS`. Groups (names picked freely, per explicit user permission - content was specified,
labels were not): **ซื้อขาย/โครงการ** (sales, projects, actionplan), **คลังและอุปกรณ์** (warehouse, serviceWarehouse, catalog, equipment), **ลูกค้าและบริษัท** (customers, companies),
and **ตั้งค่า** (users, audit, trash - see below). `dashboard`, `calendar`, `cases` and `travel` are the permanent top-level buttons. A group
button's own badge (`group1NavBadge`/`group2NavBadge`/`settingsNavBadge`) is a live aggregate of whatever alert numbers its members would have shown individually
(`navAlertCache`, filled by `updateNavBadge()`); the same numbers are baked directly into each flyout item's markup when the popover renders,
rather than kept as their own persistent DOM elements - a badge span that only exists while its parent innerHTML happens to be freshly rebuilt
would be a fragile thing for `setNavBadge()` to keep reaching for on every render tick, so the group button is the one truly-persistent badge.
Trash's `loadTrash()` (a one-time fetch, not a live listener) used to be wired to a click listener on trash's own permanent nav button; since
that button no longer exists, `showTab()` itself now calls `loadTrash()` when `tab === 'trash'`, which also makes it more robust to any future
`showTab('trash')` call from elsewhere in the code. Tests reach a grouped tab through the `goto_tab(page, tab)` helper in `harness.py` (opens
the right group first via `NAV_GROUP_OF`, then clicks the flyout item) rather than clicking `.nav-item[data-tab=...]` directly - use it for any
new test that navigates to sales/projects/actionplan/warehouse/serviceWarehouse/catalog/equipment/customers/companies/users/audit/trash, and keep `NAV_GROUP_OF`
in sync with `NAV_GROUPS` if a tab ever changes group.

**Hover opens the flyout** (direct request, replacing click-to-open). `pointerenter`/`pointerleave` act only when `pointerType === 'mouse'`; touch and keyboard still toggle by tap/Enter. Leaving
closes after 250ms so the mouse can cross the 12px gap to the flyout; switching from one open group to another waits 120ms so a diagonal move does not change groups. A mouse click never closes
the flyout, since the hover has just opened it. A group's own tooltip is hidden because the flyout covers the same spot and shows the name. The gear menu (`#railMenuBtn`) still opens by click.

**`users` is back inside ตั้งค่า and `actionplan` moved into ซื้อขาย/โครงการ** (both direct requests). ผู้ใช้งาน is every approved user's own profile page, so the ตั้งค่า button is now shown to
everyone and `renderGroupPopover()` drops the `ADMIN_ONLY_TABS` items (audit/trash) for a non-admin, who sees only ผู้ใช้งาน there. Do not hide the whole group for a non-admin again: that would
lock them out of their own profile. `settingsNavBadge` carries the pending-approval count (admin only). `group1NavBadge` sums contracts ending soon + plan steps due soon/late and turns red when
a step is late; the แผนดำเนินการ item in the flyout shows its own share (`navAlertCache.actionplan`/`actionplanLate`). `travel` stays a permanent top-level button.

## ค่าเดินทาง (Travel expenses - a personal log for every approved user)
A permanent top-level page (its own rail icon - see "Sidebar groups" above for why it isn't inside a group) for logging
trips made to visit a customer or work off-site, printable as a monthly PDF claim sheet, with its own photo evidence per
trip. Built from a fairly detailed user spec (an old reference document, plus an exact column list) rather than an open
design brief, so most of the choices below are direct translations of that spec, not judgment calls. **It shipped admin-only
at first** (the app's one admin using it for their own personal travel log) **and was later opened up to every approved
user**, each keeping their own separate log - see "Access: personal, not shared" below for exactly what changed and why.
- **`pm_travelExpenses`** is a flat collection of individual trip documents (`date`, `fromLocation`, `toLocation`,
  `customerName`, `task`, `distanceKm`, `rate` (always `TRAVEL_RATE_PER_KM = 6`), `tollFee`, `parkingFee`, `otherFee`,
  `total`, `roundTrip` + `returnTollFee`/`returnParkingFee`/`returnOtherFee` (see below), `photoData`/`photoType` (see
  below), a synthetic `name` for the generic Trash/audit machinery, `createdBy`/`createdAt`, soft-deleted via
  `deletedAt` like everything else) - **not** one document per
  month holding an array. The month/year picker above
  the table (`#travelMonthFilter` + `#travelYearFilter`) is a FILTER over this flat list (and the source of the print
  header), the same way every other list page in the app filters a flat collection - introducing a second "one doc
  holds an editable array" shape (like `plan[]`) purely for this page would have been a new pattern for no real
  benefit. **เดือน and ปี are two independent `<select>`s**, not one combined dropdown - the original version baked
  "the current year" into every month option's own label and had no year control at all ("ล็อคปีปัจจุบันไว้เสมอ"), so
  there was no way to look at a past or future year's trips; a direct correction ("แยกเดือนกับปีออกจากกัน") split them
  apart. `fillTravelYearFilter()` defaults to the current year but stays open-ended going FORWARD (`TRAVEL_MIN_YEAR`
  to `curYear+1`, PLUS any year that genuinely has a trip in it even past that ceiling, so future migrated data is
  never stranded unreachable) - the FLOOR is a hard-locked constant, `TRAVEL_MIN_YEAR = 2026` (2569 พ.ศ.), not
  "curYear minus a few" ("เริ่มนับตั้งแต่ปี 2569 เป็นต้นไป ต่ำกว่านี้จะไม่มีข้อมูล" - real trips never predate that
  year, so counting backward from today would just offer a wall of always-empty options that only grows every year).
  `fillTravelMonthFilter()`'s own options are now plain month names with no year baked in (that
  combined label only ever made sense back when there was nothing else to distinguish one August from another).
  Both `renderTravel()` and `printTravel()` read `$('travelYearFilter').value` directly now instead of always
  assuming `new Date().getFullYear()`.
- **สถานที่เริ่มต้น/สถานที่ปลายทาง share one addable-select pool** (`travelFromSel`/`travelToSel`, both built with the
  existing `makeAddableSelect()` factory the warehouse pages use, both reading `used()` from `data.travel.flatMap(t =>
  [t.fromLocation, t.toLocation])` - i.e. either field, from any trip) - picking a place in either dropdown makes it
  available in BOTH from then on, per the user's own "ข้อ 3 และ 4 สามารถใช้ข้อมูลชุดเดียวกัน". **ชื่อลูกค้า** and
  **รายการปฏิบัติงาน** each get their own separate addable-select pool instead - grouped with the same "Dropdown
  แบบเพิ่มเองได้" instruction in the request, but conceptually distinct data, so each reads only its own field across
  `data.travel`. None of these four pools touch the real `pm_customers` collection - a trip's "customer" is free text
  here, since travel isn't always tied to a formal registered customer record.
- **ค่าระยะทาง (rate) and รวม (total) are never user-editable**, exactly as asked ("ข้อ 8 และ 12 ไม่สามารถกรอกเองได้ แต่
  แสดงข้อมูล") - `#travelRate` is a permanently `disabled` input always showing `6`, and `#travelTotal` is a disabled
  input recomputed live on every distance/toll/parking/other keystroke (`updateTravelTotal()`, formula `(distanceKm ×
  6) + tollFee + parkingFee + otherFee`) as well as recomputed again server-side-equivalent inside the form's own
  submit handler - so a row's stored `total` can never drift from its own numbers regardless of what the disabled
  field happened to display at save time.
- **The list's own last row is a live total** (`travelSums()`) summing every numeric column (distance, toll, parking,
  other, total) across the CURRENTLY FILTERED month - "บรรทัดสุดท้ายจะเป็นผลรวมของทุกคอลัมน์ที่เป็นตัวเลข" - computed
  over the full filtered set, not just the current page, so paging never changes what the total row shows.
- **The on-screen list sorts newest-date-first** ("เรียงจากมากไปน้อย...วันที่ 31-1") - `renderTravel()` builds its own
  `displayRows` by reversing a COPY of `travelRowsForMonth()`'s ascending result (`[...rows].sort((a,b) =>
  (b.date||'').localeCompare(a.date||''))`) rather than changing `travelRowsForMonth()` itself, since that function is
  also what `printTravel()` calls directly for its own fresh slice - the request was explicit that this is screen-only
  ("เฉพาะแสดงรายการเท่านั้นไม่เกี่ยวกับ PDF"), so print keeps reading chronologically oldest-to-newest, matching a
  normal claim sheet. ลำดับ numbers are recomputed off `displayRows`' own index, so they naturally follow the reversed
  visual order too - there's no separate "keep the original numbering" rule to preserve.
- **Printing** (`printTravel()`) follows the user's own three rules literally: no company letterhead at all (`letterheadHtml()`
  is never called - the print body is just the locked header line plus the table), **A4 landscape** (`setPrintPage('@page{
  size:A4 landscape; ...}')`, matching how `printActionPlan()` already does landscape for a similarly wide table), and the
  first line is the locked, non-editable format `` `ค่าเดินทางประจำเดือน${travelMonthLabel(month,year)} ของ${TRAVEL_OWNER_NAME}` ``
  (`travelMonthLabel()` returns `"{เดือนแบบเต็ม} ปี{ปี พ.ศ.}"`, e.g. `"สิงหาคม ปี2569"`, glued directly onto "เดือน" with
  no space - this exact spacing, including the "ปี" glued straight onto the year digits with no space of its own, was
  reverse-engineered from the real reference spreadsheet's own locked header cell rather than guessed; an earlier version
  had a stray space in both places, wrong on both counts) via the existing `.pr-title`/`.pr-items` print CSS classes -
  both already existed in the shared `@media print` block but were unused by any other page until this feature.
  **`.pr-items`' own table text is 10pt**, not the `#printArea` document-wide default of 16pt - asked directly
  ("ลดขนาดฟอนต์ในตารางให้เหลือ 12 อยากให้จบใน 1 หน้ากระดาษ", then shrunk further with a direct follow-up "ลดลงเหลือ 10")
  so a normal month's worth of trips has a real chance of fitting on the ONE page before the photo appendix starts;
  `.pr-items` is exclusively used by `printTravel()` (no other printed page references that class), so shrinking it
  doesn't touch any other document. **Column widths are an
  explicit `<colgroup>`** (`table-layout:fixed` otherwise splits all 12 columns evenly) - the numeric/money columns
  (ระยะทาง/ค่า-กม./ทางด่วน/ที่จอดรถ/อื่นๆ/รวม) narrowed to 5-6% each, สถานที่เริ่มต้น/สถานที่ปลายทาง widened to 15%
  each so a normal place name has a real chance of staying on one line - a direct request ("ความกว้างของคอลัมน์ตัวเลข
  ปรับให้แคบกว่านี้ ส่วน...สถานที่ก็กว้างกว่านี้"). Freeing up that width only works alongside **unit-bearing headers
  wrapping onto their own second line** (`ระยะทาง<br>(กม.)` etc, centered like every other `.pr-items th`) instead of
  one long single-line label that would otherwise force the column wider again. **The date column uses its own format,
  `travelPrintDate()`** - `"01/09/2569"` (zero-padded DD/MM/ปี พ.ศ.), not `fmtDate()`'s abbreviated-Thai-month style
  used everywhere else in the app - asked for on this one printed sheet specifically; it splits the stored `YYYY-MM-DD`
  string directly rather than going through `Date`/`toISOString()`, the same reasoning `calYMD()`/`calParseYMD()`
  already document for why a plain date-only string shouldn't round-trip through UTC. Print always reads a FRESH month
  slice off `data.travel` directly (`travelRowsForMonth()`), deliberately ignoring whatever is currently typed into
  the search box, so a stray search term can never silently truncate a financial report - refuses with a toast if the
  selected month has no trips at all. **A requester/approver signature line (`.pr-travel-sign`) sits right below the
  table** - exactly 2 boxes, "( ผู้ขอเบิก )"/"( ผู้อนุมัติ )", pushed to the page's own right edge
  (`justify-content:flex-end`, not the spread-across-the-page `.pr-sign` pattern the handover document already uses)
  with an explicit `gap` between them so they don't sit flush together - a direct request specifying exactly this:
  right-aligned, two boxes with some breathing room, nothing else. Each box is only 2 visual lines, per that same
  request ("มี 2 บรรทัดพอ") - the blank space above a box (from `.pr-travel-sign`'s own `margin-top`) plus its
  `border-top` IS the line to sign above, and the label sits below that border on the second line; this reuses the
  exact same border-top-as-signature-line convention `.pr-sign` already established elsewhere in this file, just
  right-aligned and narrower (50mm) instead of centered and spread across the full page width.
  **A photo appendix follows the table**, a 2x2 GRID of exactly FOUR trips per page (`.pr-travel-photo-page`/
  `.pr-travel-photo-cell`, `page-break-before:always` on every page so the appendix never shares a page with the table
  or with the wrong group of trips; a page with fewer than 4 photos just leaves the remaining grid cell(s) blank) -
  a direct request ("เปลี่ยนรูปแบบเป็น 4 รายการแทน") that replaced an earlier 2-per-page "book-style" left/right-half
  spread, which itself had replaced an even earlier `.pr-photo-grid` 2-per-ROW (not per-PAGE) layout - three iterations
  before landing on the current shape. `.pr-travel-photo-page{ height:184mm }`'s own fixed height is computed directly
  from `printTravel()`'s own `@page{ size:A4 landscape; margin:12mm }` rule (210mm page height minus 12mm top+bottom),
  so each page's grid genuinely fills the whole printable page rather than an arbitrary guessed height. Each grid cell
  is still a CARD laid out like the user's own reference file `ตัวอย่างรูปภาพค่าเดินทาง.docx` (found, after an
  exhaustive search of a "Web folder" that turned out not to be where it actually was, sitting directly in the
  PM-SALE project folder itself): reading that docx's own two example tables with `python-docx` showed each trip as
  a labeled info card - a 2-column `# ลำดับ`/`วันที่`/`สถานที่เริ่มต้น`/`สถานที่ปลายทาง` table (label cell | value
  cell, `.pr-travel-photo-info`, now 9pt/tighter padding than the 2-per-page version since a quarter-page cell is
  smaller than a half-page one) followed by a `รูปภาพ`-labeled (`.pr-travel-photo-label`) row for the photo itself,
  with the image itself given `flex:1` so it grows to fill whatever height the info table above it leaves in the
  cell - NOT a bare photo with a one-line caption underneath, which is what an even earlier pass had built (reusing
  `buildPhotosPrintHtml()`'s plain caption pattern) before a direct report that the print output still didn't reflect
  that reference file at all. The sibling `ตัวอย่างค่าเดินทาง.xlsx`'s own "รูปภาพ" sheet (a 2-column grid of
  "รูปภาพลำดับที่ N" caption placeholders) is a different, coarser artifact - almost certainly just the spreadsheet
  author's own way of noting which photo covers which trip numbers, not a layout spec - so it's the docx's card
  structure that print actually follows, not the xlsx sheet's plain captions.
- **Both `.pr-travel-photo-page`'s track lists use `minmax(0,1fr)`, never a plain `1fr`** - a real report from an
  actual attached photo (a tall, portrait-orientation phone screenshot) overflowing its cell and breaking the whole
  page's layout, tracked down to the exact same "grid track min-content trap" this file already documents for the
  calendar month grid: a plain `1fr` row's minimum height defaults to its tallest content's own unconstrained size, so
  one oddly-shaped photo could force that whole grid row taller than the fixed 184mm page, pushing later cells off
  the page and visually breaking the 2x2 layout. `minmax(0,1fr)` removes that content-based floor so the row is
  genuinely capped at its share of 184mm regardless of what's inside it. `.pr-travel-photo-cell` itself adds
  `overflow:hidden` and its `img` uses `flex:1 1 0` (an explicit zero flex-basis, not `auto`) plus `max-width/height:
  100%` as a second layer of the same fix - together these guarantee the photo is always scaled DOWN to fit its cell
  (`object-fit:contain` still keeps its aspect ratio) rather than ever being allowed to expand the cell to fit itself.
- **Photos: exactly ONE per trip, stored inline on the trip's own document** (`photoData` base64 under the same
  900,000-character cap as `pm_photos`, `photoType`) rather than a separate collection or gallery page - a real
  correction after the first version allowed unlimited photos per trip via their own `pm_travelPhotos` collection and a
  dedicated gallery tab, neither of which matched "แนบได้แค่ 1 รูปสำหรับ 1 รายการเท่านั้น โดยอ้างอิงจากรายการหลัก". A
  small modal (`#travelPhotoModal`, opened by `openTravelPhotoModal(id)` off the row's own "รูปภาพ" button - the button
  itself shows a "✓" once a photo exists) is the only place a photo is added, viewed or removed; there's no separate
  "which trip" selection step since the modal is always opened FROM that specific row already ("ต้องเลือกสถานที่ก่อน"
  is satisfied by construction, not by an extra step). The "+ แนบรูปภาพ" control hides itself once a photo exists - to
  replace one, delete it first, matching the "exactly one" constraint rather than silently overwriting. Purging a trip
  from Trash needs no special-case cleanup any more (unlike `pm_files`/the old `pm_travelPhotos`) since the photo lives
  on the same document being deleted. **The ADD form itself also has an inline photo picker** (`#travelNewPhotoField`,
  create-time only - hidden while editing an existing trip, same rule as "ไป-กลับ" below) added after a direct request
  ("หน้าเพิ่มรายการค่าเดินทาง เพิ่มปุ่มรูปภาพให้หน่อย") so a photo can be attached WHILE creating a brand-new trip
  instead of having to save first and only then reach the separate `#travelPhotoModal` from the row's own button. Since
  a new trip has no id yet to `update()` against, the picked photo is held in memory (`travelNewPhotoData`/`Type`,
  reset by `openTravelForm()` on every open) and folded straight into the CREATE payload on submit
  (`doc.photoData`/`photoType`, only when `!editingTravelId` and a photo was actually picked) rather than written
  separately - an existing trip's photo still goes exclusively through the original modal, so there are two entry
  points for the SAME two fields (`photoData`/`photoType`) but only one is ever active for a given trip at a time
  (create-time inline picker vs. post-save modal), never both.
- **"ไป-กลับ" (round trip) is ONE document with a `roundTrip: true` flag, rendered as TWO table rows, not two documents.**
  The first version created a full second record for the return leg; a direct correction said that didn't match what
  was wanted ("ไม่ต้องนำเป็นรายการเพิ่ม...ถือว่าเป็นรายการย่อยแทน" - don't make it an extra list item, treat it as a
  sub-item instead). A SECOND correction then reversed an over-literal reading of "sub-item": the "กลับ" row is not a
  blank placeholder - per the real reference spreadsheet's own filled example of this exact scenario, a return leg has
  real numbers of its own. `travelLegRow(t, num, isReturn)` builds either row from the SAME document: the "ไป" row
  (`isReturn: false`) is the record in full with a real ลำดับ number and the "รูปภาพ"/"ลบ" row-actions; the "กลับ" row
  right under it (`isReturn: true`) has its ลำดับ left blank and `fromLocation`/`toLocation` swapped, but ระยะทาง and
  ค่า/กม. are MIRRORED from the "ไป" leg (`t.distanceKm`/`TRAVEL_RATE_PER_KM` again - a return trip covers the same
  distance at the same locked rate, per the user's own "ไป ระบุไว้ 20 กลับก็ต้อง 20", so these are never re-entered),
  while ทางด่วน/ที่จอดรถ/อื่นๆ are its OWN independently-entered values (`returnTollFee`/`returnParkingFee`/
  `returnOtherFee`, only ever set at creation alongside `roundTrip` itself, via three fields shown/hidden together with
  the checkbox - `#travelReturnFeesField`) and รวม is computed from those (`travelReturnTotal(t)`, the same formula
  `travelRowTotal()` uses for the "ไป" leg). Only ลูกค้า/รายการปฏิบัติงาน stay blank on the "กลับ" row - a return leg
  doesn't carry its own customer/task. No row-actions appear on the "กลับ" row (there's no second record for them to
  act on). Both `renderTravel()` and `printTravel()` share this same two-row expansion. A new **"ไป/กลับ" column right
  after ลำดับ** shows which row is which ("สถานะ ไป และ กลับ ต่อจาก ลำดับด้วย") - on-screen only; print deliberately
  does NOT add this as its own column ("ไม่ต้องเพิ่มคอลัมน์ใน PDF"), relying on the same blank-ลำดับ-plus-swapped-locations
  convention to read as a return leg without growing the printed table's column count. **`travelSums()` (the list's own
  total row, and print's grand total) sums BOTH legs of a round trip** - distance counted twice (once per leg, matching
  how the reference spreadsheet's own grand-total row sums each physical row rather than each document), tolls/parking/
  other summed from each leg's own value, and `travelReturnTotal(t)` added alongside the stored `total` - a return
  correction from an earlier version that (incorrectly) left the "กลับ" row uncounted, since at the time it was
  genuinely blank. `roundTrip` (and the three return-leg fee fields) is only ever set at CREATION
  (`$('travelRoundTrip').checked`, read only when `!editingTravelId`) - the checkbox and its fee fields stay hidden
  while editing an existing trip, so there's no way to retroactively add, remove or reprice the return leg from an
  edit; these keys are simply left out of an edit's `update()` payload, so Firestore's merge semantics leave whatever
  value the document already had untouched.
- **Access: personal, not shared.** A direct request ("หน้าเดินทาง แก้ไขเป็น ผู้ใช้งานเห็นได้") turned this from an
  admin-only page into a personal log every approved user keeps for themselves - not a shared team ledger. Three things
  changed together, since they're one feature:
  - **`firestore.rules`' `pm_travelExpenses` block** went from `allow read, write: if pmIsAdmin();` to the exact same
    own-`createdBy` shape `pm_customers` already uses (`allow read: if pmIsAdmin() || (pmIsApproved() &&
    resource.data.createdBy == request.auth.uid); allow create: if pmIsApproved() && request.resource.data.createdBy
    == request.auth.uid; allow update: if pmIsAdmin() || (own createdBy, createdBy unchanged); allow delete: if
    pmIsAdmin();` - a real delete stays admin-only since the app only ever soft-deletes via an update, matching every
    other soft-deleted collection). No `hasOnly()` restricts the document's keys, so `roundTrip`/`photoData`/`photoType`
    /`returnTollFee` etc. still need no rule change of their own beyond this block.
  - **`attachRealtimeListeners()`'s own travel subscription** moved OUT of the `if (isAdmin)` bonus-subscription block
    into the main list, using `watch('travel', db.collection(COL.travel).where('createdBy','==',currentUserUid),
    mapDocs)` - note this is `currentUserUid` directly, NOT the generic `scoped()` helper the file already uses for
    `pm_customers`/`pm_appointments` (which only filters for a NON-admin, letting admin see everyone's). Travel filters
    to "my own" for EVERY role, admin included - rules still grant admin a wider read (matching every other collection's
    own admin override, useful if a "view someone else's log" feature is ever built on top of it later), but nothing in
    the client queries for that today, so an admin's own travel page only ever shows their own trips, exactly like
    anyone else's.
  - **`ADMIN_ONLY_TABS`/`NAV_GROUPS`** - `travel` (and `users`, same change, same reasoning) came out of both; `travel` got its
    own permanent top-level rail icon; `users` has since gone back into ตั้งค่า (see "Sidebar groups" above).
  - **The claim header/print's owner name is no longer a hardcoded constant** (`TRAVEL_OWNER_NAME` was deleted outright) -
    it now reads `currentUserFullNameTH()`, which looks up the CURRENTLY signed-in user's own `pm_users` profile and
    prefers their `thaiFirstName`/`thaiLastName` (added specifically for this - see "ผู้ใช้งาน" below), falling back to
    the older freeform `name` field, then the account email, so an existing profile that hasn't filled in the new Thai
    name fields yet never shows "undefined undefined". Since travel is now personal-per-viewer, "whoever is looking at
    this page" and "whose trips these are" are always the same person, so there's no ambiguity about whose name belongs
    in the header the way there would be if the list ever mixed multiple people's trips together.
- **Everything else about the page is deliberately unremarkable**: registering `travel` in `COL`/`data`/`ENTITY_LABEL`/
  `NAV_ICONS`/`NAV_LABELS`/`TITLES`/`PAGER_UI`/`filterGroups()`/`renderActiveTab()`'s dispatch map is the same short
  checklist every other list page in this app already follows (see "Service warehouse" above for the same pattern
  applied to a different page) - the generic Trash/restore/purge/audit-log machinery needed zero travel-specific code
  beyond that registration, exactly like `serviceWarehouse` needed none either. The one new piece was a synthetic
  `name` field on every trip doc (`"{fmtDate} {from} → {to}"`) purely so that generic machinery - which reads `x.name`
  for its confirm dialogs, audit entries and Trash listing - had something sensible to show, since a trip has no
  natural single "name" field of its own the way a project or customer does.
- **A permission-denied save now says so directly** ("ยังไม่ได้เผยแพร่กฎ Firestore ของ pm_travelExpenses ที่ Firebase
  Console") instead of a generic "บันทึกไม่สำเร็จ" - added after a real "บันทึกไม่ได้" report that traced back to
  exactly that (the rules block above is a reference copy in this repo; it does nothing until pasted into the Console
  and published) - matching the same pattern used for a photo upload's own failure mode, so the toast itself points at
  the fix instead of leaving it to guesswork.

## ผู้ใช้งาน (Users): self-service profile + a proper add-user modal
Like ค่าเดินทาง above, this page turned from admin-only into something every approved user can open, per the same
request - see them both under `ADMIN_ONLY_TABS`/`NAV_GROUPS` in "Sidebar groups". `renderUsers()` now branches on
`currentUserRole`, in the same table rather than two separate pages (a non-admin's row set is just filtered down to
one):
- **Admin's view is unchanged**: every user + pending invite, the role `<select>`, อนุมัติ/ไม่อนุมัติ/ลบ, avatar-click-
  to-replace - all exactly as before, plus a new "แก้ไข" button per row (see the shared edit modal below).
- **A non-admin sees ONLY their own row** (`rows.filter(u => u.id === currentUserUid)` when `!isAdmin`) - never anyone
  else's, per "แต่แก้ไขสิทธิ์ไม่ได้" (can edit personal info, but never permissions). The role cell renders as a plain
  read-only `<span class="badge">`, not a `<select>` at all - not merely a *disabled* one, since a disabled control still
  renders its own selected `<option>` in the DOM and disabled-ness is a client-side-only guard anyway; the real
  enforcement was already sitting in `firestore.rules`' `pm_users` update rule (`!(...).affectedKeys().hasAny(['role',
  'status']))`) for any non-admin, self-or-otherwise - this change just makes the UI stop *offering* something the
  rules would refuse. อนุมัติ/ไม่อนุมัติ/ลบ are similarly just absent, not disabled. The panel's own admin-facing chrome
  (`+ เพิ่มผู้ใช้งาน`, the search box, เคลียร์, the "เพิ่มคนไว้ล่วงหน้า..." note) is hidden too - toggled once per
  login inside `resolveUserRole()`'s existing `isAdmin` setup block, since a lone row has nothing to search or clear. `#usersPanelTitle` itself swaps between
  "ผู้ใช้งานทั้งหมด" (admin) and "ข้อมูลของฉัน" (non-admin), recomputed fresh on every `renderUsers()` call.
- **Two new Thai/English name fields, `thaiFirstName`/`thaiLastName`/`engFirstName`/`engLastName`**, sit alongside the
  older freeform `name` field rather than replacing it - too much of the app already reads `u.name`/`p.name` (audit
  log entries, dropdown labels, Trash listings) to retarget every call site. Instead, `userFullNameTH(u)` is the one
  new shared helper (prefers `thaiFirstName`+`thaiLastName`, falls back to `u.name`) that every display site should go
  through now - it already backs `renderUsers()`'s own name column, `getUserDisplayName()` (used everywhere for audit
  entries), and ค่าเดินทาง's own claim header. Saving either name pair also recomputes `name` itself
  (`` `${thaiFirstName} ${thaiLastName}`.trim() `` in both the edit-form and add-user submit handlers) so anything that
  still reads the plain field directly stays in sync rather than silently going stale.
- **"แก้ไข" opens `#userEditModal`** - just the 4 name fields, nothing else (no role, no status, no email - editing
  those isn't offered here at all, by construction rather than by disabling anything). `openUserEditModal(id)` refuses
  outright (`id !== currentUserUid && currentUserRole !== 'admin'`) as defense-in-depth, though the UI never actually
  offers this button for anyone else's row to a non-admin anyway. Works unchanged for admin editing ANY user's name
  fields too, plain `db.collection(COL.users).doc(id).update({...})` - needs no rules change since a non-admin's own
  update rule already allows any field except role/status, and admin's update rule has no field restriction at all.
- **Add-user is now a popup modal (`#userAddModal`), not the old inline collapsible panel** ("เปลี่ยนหน้าต่างเด้งขึ้นมา
  แทน") - same `db.collection(COL.pending).doc(email).set(doc)` write as before (still an INVITE, not a real account:
  this is a pure-client Firebase app with no Admin SDK, so an actual sign-in-capable account can only ever be created
  by that person signing in themselves - seeing "ADD USER" capture a full profile up front doesn't change that
  constraint, it just means all of it now waits on `pm_pendingRoles` until they do), extended with the fields below.
  Firestore's `pm_users` `create` rule's own `hasOnly()` list was widened to match, since `resolveUserRole()` now
  copies these same fields onto the real `pm_users` doc it creates the first time an invited person actually logs in
  (see below) - the earlier list (`['email','name','role','status']`) would have silently rejected that write once
  the extra keys were added:
  - **ชื่อ/นามสกุล (ไทย และอังกฤษ)** - 4 plain text inputs, feeding `thaiFirstName`/`thaiLastName`/`engFirstName`/`engLastName`.
  - **เบอร์โทรศัพท์** - free typing auto-formats to `xxx-xxx-xxxx` on every keystroke (`formatPhoneInput()`, a new,
    from-scratch helper - checked the rest of the file first and found no existing masked-input pattern to reuse).
    Simplest reliable approach: strip to digits, cap at 10, and rebuild the whole displayed value with dashes
    re-inserted after position 3 and 6 - lets the browser's own cursor/selection/backspace behavior keep working
    normally rather than trying to manage cursor position by hand.
  - **อีเมล is built from two pieces**, not one field: a plain local-part `<input>` plus an addable-select for the
    domain (`addUsrEmailDomainSel`, `makeAddableSelect()`, seeded with `gmail.com` and reading `used()` off every
    existing user/pending email's own domain half) - "ต่อให้ @ และถัดไปในช่องนี้...ให้เป็น Dropdown ให้เลือก โดยเพิ่มเองได้".
    The submit handler joins them (`` `${localPart}@${domain}`.toLowerCase() ``) into the SAME single email string the
    rest of the app already expects (still the `pm_pendingRoles` doc's own id, matching the collection's existing
    "doc id = lowercased email" shape - no change there).
  - **ตำแหน่ง** - another `makeAddableSelect()` (`addUsrPositionSel`), reading its own pool from every existing
    user/pending doc's `position` field, same "+" pattern as warehouse's ยี่ห้อ/ประเภท.
  - **ปุ่มเพิ่มรูปภาพ** - a single optional photo, held in memory (`addUsrPhotoData`) exactly like ค่าเดินทาง's own
    `travelNewPhotoData` holds a photo before its record has an id yet (same reasoning: the invited person has no uid
    to `update()` against until they actually sign in), resized via the same `resizeImageToDataUrl(file, 128,
    'image/jpeg', 0.85)` call the existing per-account avatar upload (`pickAvatar()`) already uses, stored as
    `avatarBase64` on the pending doc under that same field name so `resolveUserRole()` can copy it straight across
    with no renaming.
  - **สิทธิ์การใช้งาน** (the pre-existing role `<select>`) is kept, unchanged in behavior, just relocated into the new
    modal alongside everything else.
  `resolveUserRole()`'s own invite-branch now copies `thaiFirstName`/`thaiLastName`/`engFirstName`/`engLastName`/
  `phone`/`position`/`avatarBase64` off the pending doc onto the brand-new `pm_users` doc it creates (only the keys
  that were actually set - an invite created before this feature existed, or one where a field was left blank, won't
  write `undefined` values), so all of this profile data is already sitting on the account the very first time that
  person signs in, without them having to fill anything in themselves.

## Handover photos: print to PDF
`#photosPrintBtn` (next to the back button, in the same `.plan-head` row style as Action Plan's own print button) calls `printPhotos()`, which follows
the exact same `letterheadHtml(co)` + `.pr-info` system already used by `printActionPlan()` - same fonts/margins/print-only CSS, so it looks like the same
document family rather than a bolted-on export (there is no generic `.pr-title` heading above the info table any more - it was dropped since the header's
own info table already says ชื่องาน/ชื่อโครงการ, and a page-wide title added nothing per-photo captions didn't already say better). The header's fields are
all pulled from the record itself, never typed by hand: เลขที่เอกสาร, ชื่องาน/ชื่อโครงการ, หน่วยงาน/ลูกค้า, เลขที่สัญญา (only if set - a sale rarely has one),
and จำนวนรูปภาพ (count actually being printed) - ประเภทงาน and วันที่พิมพ์ used to be in this list too but were dropped as not useful on the printed sheet.
Below that, each visible set (per `photoSetsFor()` - a
sale only prints the set(s) it chose, a project always offers both) gets its own heading and a 2-column `.pr-photo-grid` of images
(`buildPhotosPrintHtml()`, `.pr-photo-*` CSS added to the shared `@media print` block). Each photo's caption is `equipCaption(p)` - "ยี่ห้อ ชื่ออุปกรณ์ — SN
xxx" from whichever equipment line it was tagged with (see "Handover photos" below) - falling back to the photo's own filename only if it was never tagged
(older photos, or one left as "ไม่ระบุอุปกรณ์"). Refuses with a toast if there are no photos at all to print.

## โครงการ/ซื้อขาย lists: "สถานะงาน" status columns + column picker
Read-only, never-clickable `<input type="checkbox" disabled>` columns under one grouped `<thead>` header ("สถานะงาน") show whether real data behind each
one has actually been saved - there is no way to tick them by hand, only by really saving that data. `computeColumnLabels()` (near `labelCardCells`) walks
the 2-row `<thead>` grid so the mobile card view still labels each cell correctly. Both lists have their own picker, independent localStorage key, and
independent column set - they are NOT the same list of toggles:
- **โครงการ** (`#projectsTable`): 3 sub-columns ("แผนการดำเนินงาน" / "รูปภาพอุปกรณ์" / "รูปภาพงานติดตั้ง") reading `(p.plan||[]).length>0` and
  `p.photoCounts.equipment`/`.install > 0`. `#projectsColumnsBtn` opens `#projectColumnsModal`, backed by `PROJECT_COLUMNS` / `projectColumnPrefs`
  (localStorage `pm-sale-project-columns`).
- **ซื้อขาย** (`#salesTable`): only 2 sub-columns ("รูปภาพอุปกรณ์" / "รูปภาพงานติดตั้ง" - a sale has no plan, so no first column). Backed by its own
  `SALES_COLUMNS` / `salesColumnPrefs` (localStorage `pm-sale-sales-columns`), opened by `#salesColumnsBtn`.
- Both column-picker triggers live the same way now (moved off a toolbar text button, to match): the rightmost `<th>` of their own table header,
  a small `⚙` icon button (`#projectsColumnsBtn` / `#salesColumnsBtn`) rather than a labelled button in the filter-bar - โครงการ's used to be the
  odd one out with a "คอลัมน์" text button in the filter-bar, moved here so both lists behave identically.
- A sale only ever offers whichever photo set(s) it chose on its own create form (`photoSetsFor(rec)`), so for a sale row, a set that was never chosen
  renders as a **blank `<td>`, not an unchecked checkbox** (`photoChk()` inside `renderJobs`) - the column has nothing to say about a set that record
  never had in the first place. A โครงการ always has both sets, so this never actually blanks out for a project.

In both lists, "สร้างโดย" defaults OFF (hidden even for admin) and every other column defaults ON.

## Handover photos
`pm_photos` holds one document per photo (`projectId`, `ownerId` = the parent job's `createdBy`, `set: 'equipment'|'install'`, base64 `data`, `size`, `type`,
`equipBrand`/`equipName`/`equipSerial` (see below), `createdBy`, `createdAt`), scoped/rule-gated exactly like `pm_files` (see `firestore.rules`; the create
rule has no `hasOnly()` on keys, so these extra fields needed no rules change). `photoCounts.equipment`/`photoCounts.install` on the parent `pm_projects`
doc is kept in sync via `firebase.firestore.FieldValue.increment(±1)` on every add/delete - that field is what the status-column checkboxes above read, so
the โครงการ/ซื้อขาย list never has to load actual photos just to know whether any exist. `openPhotosPage(id)` -> `showTab('photos')` renders `#tab-photos`:
a header (job type + `docNo` + customer) and up to two sections ("ชุดที่ 1: รูปภาพอุปกรณ์" / "ชุดที่ 2: รูปภาพงานติดตั้ง"), each a
`resizeImageToDataUrl(file, 1280, 'image/jpeg', 0.72)` upload + thumbnail grid + delete. A โครงการ always shows both sections; a ซื้อขาย only shows whichever
set(s) were picked on its own create form (`doc.photoSets`, sale-only field, checkboxes default both-checked, hidden entirely for a project since a project
always gets both). Saving a **brand-new** record (`isNew` only - never on an edit) routes onward: a new project -> `openActionPlan(ref.id)` (Action Plan gained
a "รูปภาพ →" button, `#planPhotosBtn`, to reach the photo page from there - this is the "2-page" flow: Action Plan first, then photos); a new sale ->
straight to `openPhotosPage(ref.id)`. Every job row also has its own "รูปภาพ" button regardless of job type. **Any test that clicks a real create-form save
button for the first time needs the `db.runTransaction` shim** (see `docno_and_history_test.py`'s `TX_SHIM`) since `commitProject()` always saves through a
transaction and the mock doesn't implement one; the mock's `FieldValue` also had to gain `increment()` (dotted-path aware, e.g. `photoCounts.equipment`)
alongside its existing `delete()` for this feature - a real gap in the persisted mock, now fixed there permanently rather than worked around per-test.

Each of the two panels (equipment/install) carries its own `<select>` (`#photosEquipItemSel` / `#photosInstallItemSel`, next to its "+ เพิ่มรูปภาพ" button,
filled by `fillPhotoItemSelect()` from `equipmentOptionsFor(rec)`) listing every serial on the job's own **goods** `items[]` lines (one option per `rid`+serial,
or one per item with no serials at all - a `kind:'service'` line is filtered out here, since a service isn't something you photograph) - this is how a photo
gets tagged with which real piece of equipment it shows, rather than typed free-text. **Picking one is mandatory**: `fillPhotoItemSelect()` disables the select
(and `renderPhotos()` disables the "+ เพิ่มรูปภาพ" button, with the hint text explaining why) when the job has no goods items to pick from at all, and both the
button's own click handler and `addProjectPhotos()` itself refuse (toast "กรุณาเลือกอุปกรณ์ก่อนแนบรูป") if nothing is picked - this was tightened after photos kept
getting attached with the wrong equipment info (or none). Whatever is selected when "+ เพิ่มรูปภาพ" is used applies to every file picked in that one action
(`equipFromSelection()` inside `addProjectPhotos()`); there is **no edit-after-the-fact UI** - a wrong pick means deleting the photo and re-attaching it, chosen
deliberately so this needed no `pm_photos` rules change (the `allow update: if false` on `pm_photos` stays exactly as-is). `equipCaption(p)` turns those three
fields into the one line used both under each thumbnail in the grid ("ไม่ระบุอุปกรณ์" if left blank - only reachable now on photos attached before this became
mandatory) and as the photo's caption in the printed PDF (see above).

## Service warehouse
`pm_serviceWarehouse` (`part`, `brand` = ซัพพลายเออร์, `type` = ประเภทงาน, `name` = ชื่อบริการ, `note`, `createdBy`/`createdAt`) is a second, parallel "warehouse" for
services rather than stocked goods - same field names as `pm_warehouse` on purpose (just relabelled in the UI) so every generic place that already reads
`w.part`/`w.brand`/`w.name`/`w.type` needed no change, and the same rule shape, `deleteEntity()`/Trash handling (both are driven entirely by `ENTITY_LABEL`/`COL`,
so adding `serviceWarehouse` to those two maps was enough - no Trash-specific code exists per collection), and `makeAddableSelect()` pattern (`svcBrandSel`/`svcTypeSel`)
apply unchanged. It has no quantity/serials/history at all - a service isn't something you count into or out of stock. Its own page (`tab-serviceWarehouse`, in the
คลังและอุปกรณ์ group, right after โกดังสินค้า) is a near-identical copy of the warehouse page minus the quantity/serial UI and the quantity sort dropdown.

On the ซื้อขาย/โครงการ form, "รายละเอียดของงาน" is now two separate tables under their own "สินค้า"/"บริการ" headings, each with its own add button
(`#prjAddItemBtn` "+ เพิ่มสินค้า" / `#prjAddServiceBtn` "+ เพิ่มบริการ") and its own tbody (`#prjItemsBody` / `#prjServicesBody`) - a deliberate choice over one
merged table with a per-row toggle, so the two kinds of line are never confused while picking. Both tables read from and write into the **same flat
`editingItems` array** (`renderItemRows()` filters it into `goods`/`services` by `it.kind`, keeping each row's real index into that flat array for its onchange
handlers, since a row's position within its own table is not its index in `editingItems`); `removeItemRow()` doesn't care which table a row came from. A goods
row keeps its existing shape (`kind:'good'`, `whId`, `serials[]`); a service row reuses `brand`/`name`/`type`/`part`/`qty`/`status` for the same generic
display/PDF/Excel code paths but carries `svcId` instead of `whId` and never a `serials[]` - `stockEffects()`/`commitProject()` only ever key off `whId`, so a
service line is automatically invisible to the warehouse stock-deduction transaction with no code change there at all. `pickItemService()` mirrors `pickItemWh()`
one-for-one, reading from `data.serviceWarehouse` instead of `data.warehouse`. `toItemRow()` carries `kind`/`svcId` through and had one existing bug fixed while
this was added: it used to blank out `type` for any line with no `whId` (meant for old freeform/unlinked goods lines), which would have wrongly blanked a
service line's ประเภทงาน too since a service never has a `whId` either - the condition is now `(it.whId || service)`.

## Item status: removed - neither a goods nor a service line has a status any more
A **goods** line used to carry its own "รอดำเนินการ"/"เลือกแล้ว" status, and for a while (one session's worth of history, now reverted)
flipping that status to "เลือกแล้ว" on an already-saved job hit `pm_warehouse` immediately, live, before "บันทึกรายการ" was ever
clicked - a real screenshot report called this column out directly ("ลบสถานะ ในภาพออก") with the actual principle wanted: pick the
product, quantity and serials, click confirm, and the warehouse is deducted right then - **no status indicator needed at all**. So
the whole status concept was removed for goods, not just hidden:
- The "สถานะ" `<th>`/`<td>` is gone from the goods table entirely (`renderItemRows()`).
- `buildItemsFromEditing()` now writes `status:'done'` **unconditionally** for every goods line (never `'pending'` any more). Every
  consumer that reads `item.status === 'done'` elsewhere (the โครงการ/ซื้อขาย list's "สถานะงาน" done-count, the warranty page export,
  the dashboard) needed no change at all: a goods-only job now simply always reads as fully done the moment it's saved.
- **The services table originally kept its own real pending/done status** (a service's status tracks whether the WORK is done, not
  stock, so it was left out of scope the first time around) **but was later brought in line with goods too**, per a direct request
  ("ส่วนบริการ อยากให้แก้ไข ให้เหมือนสินค้า ตรง สถานะ" - make the services section match the goods one on status): the services
  table's own "สถานะ" `<th>`/`<td>` (a `<select>` of รอดำเนินการ/ดำเนินการแล้ว) is gone the same way, `blankServiceItem()` now
  seeds `status:'done'` instead of `'pending'`, and `buildItemsFromEditing()` writes `status:'done'` unconditionally for a service
  line too - there is no longer any item line, goods or service, that can be `'pending'`. `setItemStatus()` (the select's own
  onchange handler) was deleted outright as dead code. The row-locking that used to gate a service row's svcId-select/qty behind
  `it.status === 'done'` (`const locked = ...`) was dropped at the same time, for the same reason `pickedElsewhere()` already
  dropped its own goods-side lock when goods status was removed - every row is equally "not yet committed" until the whole form is
  saved, goods or service alike. One real side effect: a job's "กำลังดำเนินการ" (partial-done) status, driven by `item.status==='done'`
  counts, is now effectively unreachable through items alone (every line of either kind reads as done the instant it exists) -
  this mirrors exactly what already happened to a goods-only job, just extended to a mixed or services-only one too, not a new
  trade-off invented for this change. The stale `.panel-note` at the bottom of the form (still describing an even older "เลือกแล้ว
  เพื่อล็อคของ...ตัดจำนวนและรหัสอุปกรณ์ออกจากโกดังทันที" live-lock flow that no longer exists for either table) was rewritten to
  describe what the form actually does today - deducts/returns stock for a goods line through the whole-form save, a service line
  never touches stock at all - and its old, now-orphaned `I18N_EN` dictionary fragments (split across the note's old `<b>` tags)
  were replaced with one entry for the new, plain (no-`<b>`) text.
- `stockEffects()` no longer gates on status (every goods line - `r.whId` set - counts, since it's always 'done'); the ENTIRE
  "live lock" mechanism built around that status (`lockOrUnlockItem()`, `applyLiveItemChangeTx()`, `warehouseHistoryBase()`, and
  the special live give-back branch inside `removeItemRow()`) was deleted outright rather than kept as now-unreachable dead code.
  What's left is the one mechanism that already existed underneath it: the whole-form "บันทึกรายการ" submit computes
  `stockEffects(editingOrigItems, items)` and, if anything changed, confirms it ("การบันทึกนี้จะเปลี่ยนจำนวนในโกดัง...") before
  writing - this now runs unconditionally for a goods line with a warehouse item picked, whether it's a brand-new job's first
  save or an edit to an already-saved one. Adding a line deducts, removing one gives it back, changing its quantity or which
  warehouse item it points to nets out to the right adjustment - all through this one diff, at this one moment, exactly what
  "กดยืนยันแล้ว จะต้องตัดรายการสินค้าของโกดังสินค้าได้เลย" asked for.
- A side effect worth knowing: the goods row itself is now **never locked/read-only** in the form - `pickedElsewhere()` (which
  keeps two rows in the same open form from picking the same serial) also dropped its old `status !== 'done'` condition, since
  every row is equally "not yet committed" until the form is actually saved. This trades away the earlier protection against two
  people editing *different* jobs grabbing the same physical unit between saves - a deliberate, disclosed trade for removing the
  status step, not an oversight.
- A legacy row already saved with `status:'pending'` from before this change (never actually deducted) will read as `'done'`
  the next time that job is opened, edited in ANY way and saved - `stockEffects()` will then see it appear for the first time in
  the "after" snapshot and deduct it, since "pending" no longer exists as a concept. That's the intended behavior going
  forward (nothing stays in limbo any more), just worth knowing if an old record's stock looks untouched until its next edit.

## ซื้อขาย: ปิดงาน
`closeJobButton(p)` - ซื้อขาย row-actions only, never on โครงการ - reads "ปิดงาน" until `p.closedAt` is set (then "ปิดงานแล้ว", permanently disabled) and
is otherwise disabled with an explanatory `title` until the job has at least one saved photo (`p.photoCounts.equipment`/`.install > 0`). Clicking it
opens `#closeJobModal`: an editable date (`#closeJobDate`, defaults to today, backdatable - a job can be closed for a date in the past) and a required
single-file upload, the signed handover document. That file is its own `pm_files` row with `role:'closing'` rather than one of the general 8 "ไฟล์แนบ" -
`loadProjectFiles()` filters `role === 'closing'` out of that list/count entirely, and there is always at most one per job (re-closing deletes the
previous one first, since `pm_files` rows can't be updated in place - `allow update: if false`). Saving writes that file plus `closedAt`/`closedBy` on
the project doc; no new Firestore rules were needed for either write (`pm_files` create has no `hasOnly()` on keys, and the `pm_projects` update rule
has no field restriction). `projectStatus()`/`statusLabelFor()` treat a closed sale as `'ended'` unconditionally (regardless of its item lines' own
done/pending state) with the label overridden to "ปิดงานแล้ว" instead of the normal "ดำเนินการแล้ว" for that status - this is what actually shows the
closed state in the ซื้อขาย list's own "สถานะ" column, not a separate badge element. Once closed, "ลบ" is disabled too (with the same explanatory
`title`) so a closed sale can never be soft-deleted - `deleteEntity()` itself also refuses (`type === 'projects' && x.closedAt`), matching the button's
own disabled state, in case delete is ever triggered another way. A disabled `.icon-btn` (this button while ineligible, "ลบ" once closed, or any other
row-action button disabled elsewhere) now actually looks disabled - `.icon-btn:disabled` (greyed text/background, `cursor:not-allowed`) was missing
entirely before this, so a disabled row-action button looked completely identical to a clickable one.

## โครงการ/ซื้อขาย lists: click-a-row to view, edit-in-place
Clicking anywhere on a job row (`tr.job-row`, everywhere except inside its own `.row-actions` - guarded by `event.target.closest('.row-actions')`
in the row's own `onclick`, since the action buttons that remain must still work on their own) opens `#projectModal` in a new **read-only "view"
mode** (`openProjectView(id, kind)` -> `openProjectForm()` then `setProjectViewMode(true)`) instead of jumping straight to the editable form - the
same fields the edit form shows, just disabled. This replaced three of the row's own buttons (รูปภาพ/แก้ไข/พิมพ์ PDF), which now live inside the
modal itself, top-right next to the title (`#prjViewActions`), so a row only keeps the buttons that don't fit that pattern: ซื้อขาย keeps
`closeJobButton(p)` (ปิดงาน) + ลบ; โครงการ keeps แผนงาน, ส่งงาน (if it has installments) + ลบ.

`setProjectViewMode(on)` toggles a single `<fieldset id="prjFormFieldset">` (wrapping everything in `#projectForm` except the footer's
ยกเลิก/บันทึกรายการ) disabled or not - this disables every input/select/button inside in one shot (item-row selects, +เพิ่มสินค้า/+เพิ่มบริการ, the
file-attach button, per-row remove buttons) with no separate per-field wiring, rather than a CSS-only look that would still let clicks through.
It also shows/hides `#prjViewActions`, hides/shows the "บันทึกรายการ" submit button, and swaps "ยกเลิก" for "ปิด" and the title between
"รายละเอียด..." and "แก้ไข.../เพิ่ม...". Clicking **แก้ไข** inside the view (`#prjViewEditBtn`) just calls `setProjectViewMode(false)` on the *same*
already-open modal - editing happens in place, so there's never a second modal stacked on top of the first. Clicking **รูปภาพ**
(`#prjViewPhotosBtn`) closes this modal and calls `openPhotosPage(id, {fromView:true})`; **พิมพ์ PDF** (`#prjViewPrintBtn`) calls `printProject()`
directly without closing anything. The `{fromView:true}` flag (`photosBackToView`) is what makes the photo page's own "← กลับ" button reopen the
same read-only view modal instead of dropping back onto the bare list - without it, going รายการ -> รูปภาพ -> กลับ used to land on the plain
ซื้อขาย/โครงการ list, forcing the row to be clicked all over again to get back to where you were. The other two callers of `openPhotosPage()`
(a brand-new sale's save routing straight there, and Action Plan's "รูปภาพ →") pass no `opts`, so "กลับ" still behaves exactly as before for them
- only a รูปภาพ click that came from inside the view modal gets this shortcut back into it. `openProjectForm()` itself always resets to `setProjectViewMode(false)` before opening, so every OTHER existing entry
point into the same modal (the dashboard's job click, Action Plan's own "แก้ไข", the warranty page's/serial page's/company page's links into a
project) is untouched and still opens straight into the normal editable form - only a row click on the ซื้อขาย/โครงการ list itself goes through
`openProjectView()` first. `setProjectViewMode()` recomputes the title from scratch on every call (`on ? 'รายละเอียด'+jobWord : (p?'แก้ไข':'เพิ่ม')+jobWord`)
rather than only setting it inside `if(on)` - the first version only ever set the "รายละเอียด..." title and never put "แก้ไข..." back once `#prjViewEditBtn`
switched view mode back off, since nothing else re-ran `openProjectForm()`'s own title line on that path. No test had asserted the title text after that
specific transition, so it shipped once before being caught.

## โกดังบริการ: click-a-row to view, edit-in-place
Same pattern as the ซื้อขาย/โครงการ lists above, applied to `#serviceWarehouseModal`: clicking a row (`onclick` on the `<tr>`, guarded by
`event.target.closest('.row-actions')` the same way) opens the existing add/edit modal in a read-only view first (`openServiceWarehouseView(id)` ->
`openServiceWarehouseForm()` then `setServiceViewMode(true)`), with a single **แก้ไข** button (`#svcViewEditBtn`, next to the title - there's no
รูปภาพ/พิมพ์ PDF equivalent here) switching the same modal into the normal editable form in place. `setServiceViewMode(on)` disables
`<fieldset id="svcFormFieldset">` (wrapping the whole form-grid, including the addable-select "+" buttons for ซัพพลายเออร์/ประเภทงาน), hides the
"บันทึก" button, and swaps "ยกเลิก"/"ปิด" and the title the same way the project modal does - recomputing the title on every call rather than only
under `if(on)`, having already caught that mistake once on the project modal above. The row's own separate "แก้ไข" button was removed (`ลบ` is all
that's left in `.row-actions`) since the view modal now provides one - โกดังบริการ has no serials/quantity/history the way โกดังสินค้า's own
`openSerialModal()` shows, so reusing the just-built view-mode pattern (disable the existing form) made more sense here than adding a second,
service-specific read-only viewer. โกดังสินค้า's row-level "แก้ไข" (`openWarehouseForm()` called directly off the row) was later dropped too, for
the same reason: its row click already opens `#serialModal`, which has always had its own `#serialEditBtn` - `.row-actions` there now holds only
"ลบ" (admin), matching โกดังบริการ.

## Catalog: หมวดสินค้า
`#catCategory` in the upload/edit form is an addable-select (`catCategorySel`, same `makeAddableSelect()` "+" pattern as โกดังสินค้า's ยี่ห้อ/ประเภท) rather
than the plain text+`<datalist>` input it used to be - adding a new category is now an explicit, visible action instead of only discoverable by typing past
the suggestions. `ยี่ห้อ` (`#catBrand`) on the same form was left as its original text+datalist input (not asked for, so not touched) - the two fields are
intentionally inconsistent with each other for now. Suggested/existing values still come from the same two sources as before (`data.catalogs.map(c =>
c.category)` and `data.warehouse.map(w => w.type)`), just read by `used()` inside the addable-select instead of building a `<datalist>`.

## เคสบริการ (service cases)
A top-level page (`tab-cases`, own rail icon because its overdue badge must always be visible) to log customer problems and close them within an SLA of 7 working days.
- **Data**: `pm_cases` - `name` (the subject; called `name` so the generic delete/Trash/audit code works), `docNo` (`CS` + yyyymmdd + `-NNN`, from `pm_counters`), `customerId`/`customerName`,
  `contact`, `projectId`/`projectLabel`, `equipKey`/`equipLabel`, `warrantyExpiry`, `detail`, `channel`, `assigneeUid`/`assigneeName`, `status` new|doing|closed, `openDate`, and once closed
  `closedAt`/`closedDate`/`closedBy`/`closedByName`/`cause`/`solution`/`dueDate`. Progress notes and photos are the subcollections `updates` and `photos` (4 photos per note), loaded only when a case is opened.
  A purge from Trash deletes both.
- **Who**: every approved user reads all cases (user's decision, so the team can help each other). Only the creator, the assignee or an admin may change an open case; a closed one is locked and only
  an admin can reopen it. `canEditCase()`/`canDeleteCase()` and the `pm_cases` rules must change together.
- **SLA**: counted from the working day after `openDate`; there is no "waiting" status and the clock never pauses (user's decision). `caseDue()` is computed live from the holiday list, so adding a holiday
  moves every open case; closing freezes it in `dueDate`. Orange at 2 working days or fewer, red when overdue.
- **`pm_settings`** (admin writes, everyone reads): `caseHolidays` `{days:[{date,name}]}`, edited with the page's "วันหยุด" button - no public holidays are built in, and an admin sees a warning until the
  current year has some; `team` `{members:[{id,name}]}`, a names-only copy of the approved users kept by an admin's session (`syncTeamNames()`), because a non-admin may not list `pm_users`.
  A new user therefore appears in the assignee list after an admin has next opened the app.
- A non-admin can pick only customers/jobs they created, so the customer is free text with suggestions, and editing keeps a linked job the editor cannot see.
- `cases`, `caseHolidays` and `team` are bonus subscriptions like the catalogs: until the rules are published the page says so and the rest of the app keeps working.
- **Untrusted documents**: `cleanCases()` is the single entry point for case data (list and Trash): it drops a case with an unsafe id or opening date and neutralises other bad fields, because the SLA runs on every
  page for the badge. The rules enforce the same shapes (SDK-style ids, real dates, string sizes). Names in the log are looked up by uid in the team list, not taken from the entry. Known gap: the rules
  check that dates are well formed, not that they are true, so a staff member calling Firestore directly could still backdate a case.
- Because `team` hands out every user id, the `pm_users` `get` rule is limited to your own profile (or an admin).
- **ฟอร์มแจ้งปัญหาของลูกค้า** (`report.html`, the only other page of the site and the only thing the public can write to): a permanent QR/link `report.html#k=<key>` per customer, with the
  customer's name locked to it (user's decision, replacing the earlier one-time QR). The page has no sign-in and no Firebase SDK - REST only: `get` its form, `:commit` to `pm_caseRequests` - and carries its own copy of the project id and web API key: change it with `FIREBASE_CONFIG`.
  - `pm_caseForms/<key>` `{customerName, open, createdAt}`: the document id is the key. `get` is public (the form shows the name), `list` is not, so nothing internal may ever be stored there. Any approved user creates
    one, only an admin switches it off/on, nobody can rename it. Read when the "QR แจ้งปัญหา" window opens, not listened to. One open form per customer name (checked by the client only).
  - `pm_caseRequests`: `k`, `ref` (code shown to the customer), `status` new|accepted|rejected, `at` (server time), `waitingAt` (same, removed when settled: the queue is `orderBy('waitingAt')`, so it needs no composite index and a sender can't jump it with a chosen id), `name`, `customerName`, `contactName`, `phone`, `detail`, `equip`, then `handledBy`/`handledByName`/
    `handledAt`/`caseId`. The rule checks on every submission that the form is `open` and that `customerName` is the form's own; field names and sizes in `report.html` and the rule must change together.
  - Waiting ones show in the "รอตรวจสอบ" panel (listener capped at 100, `cleanCaseRequests()` is the entry point) and count in `caseNavBadge`. "รับเป็นเคส" opens the normal form prefilled; `commitNewCase()` marks the
    request accepted in the same transaction so it can't become two cases. Number and SLA start at acceptance. Rejected ones stay in Firestore, no screen shows them.
  - The QR comes from `qrMatrix()` (own encoder, versions 1-6 level M, checked with an outside decoder); the downloaded PNG carries the customer's name.
  - Known gap: rules cannot rate-limit, so somebody with the link can flood the queue and use up the daily Firestore quota. Remedy: an admin switches that customer's QR off and presses "ล้างเรื่องค้าง" (rejects everything waiting from it).
    Rules also can't tell who made a QR (the document is public, so it must not carry a uid); only the client's audit entry does. No photo upload for the same reason.
- **Next phase (not built)**: maybe Outlook e-mail intake.

## Printing
Browser print -> "Save as PDF". `setPrintPage(css)` sets one `<style id="printPageStyle">` per print (portrait for the handover document, landscape for the Action Plan) and it is removed afterwards.
The handover document follows `docs/handover-template.docx` (measured with Word: TH Sarabun New, navy #1F3A5F, gold #B08D57, label cells #EEF2F7). Page 1 has the letterhead in the flow; pages 2+ get a running header and every page a footer + "หน้า x / y" through page-margin boxes (Chromium).
`thead` repeat of an outer wrapper table did NOT work in Chromium, and `position:fixed` headers do not repeat either - hence the margin boxes.
When the user says the template docx "has been edited," re-read it (`python-docx`, or unzip + diff `word/document.xml`/`header1.xml`/`footer1.xml` against the previous copy - Word re-splits unrelated text into more `<w:r>` runs on every save, so diff the *joined* text per paragraph, not the raw XML, or real edits get lost in run-fragmentation noise) and reconcile `buildProjectPrintHtml()` against whatever actually changed, then overwrite `docs/handover-template.docx` with the new file so it stays the one live reference copy. The page-1 letterhead's ที่อยู่บริษัท is its own `.addr` div, on the line below the company name; เบอร์โทร and เลขประจำตัวผู้เสียภาษี share the NEXT line
together (`phoneTax`, same `' &nbsp;|&nbsp; '` join as the sibling `letterheadHtml()` uses elsewhere for the same two fields) rather than each getting
its own line - only address gets split out on its own. Either line is skipped entirely when nothing in it is set; `phoneTax` itself must be computed
inside a `co ? ... : ''`-style guard (or guarded some other way) since `co` (the job's company) can be `undefined` when no company was picked - a plain
top-level `co.phone` reference blows up `buildProjectPrintHtml()` for that case where the old code never touched `co` at all until inside the ternary.
`.ho-head .addr` (not just `.co`) needs its own `text-align:right`: the info block sits flush against the page's right margin via the row's
`justify-content:space-between` regardless, but a shorter line left unstyled would sit at the LEFT edge of that block's own (content-sized) box, not the
page's right margin - it only reads as right-aligned once every line in the block shares the same `text-align:right`.

The items table (`.ho-items`, goods and services both) prints smaller than the rest of the document - 12pt main text / 10pt sub-text (the `.sub`
parenthetical line under a name), down from the document-wide 14pt/12pt that `.ho-t td, .ho-t th` still sets for every other table (section 1's
"ข้อมูลทั่วไป" info table included) - the items rows were the tightest-packed part of the page and the user asked specifically to shrink only
those. `.ho-items` cells are centered by default but `td:nth-child(2)` (รหัสสินค้า/ยี่ห้อ) and `td:nth-child(3)` (รายละเอียด) are left-aligned instead,
since a code and a free-text description read better ragged-left than centered; the remaining columns (#, รหัสอุปกรณ์/serial, จำนวน) stay centered.
Section 4's checklist gained a fourth line, "เอกสารแสดงรูปภาพของรายการอุปกรณ์ (ถ้ามี)", inserted right after "คู่มือการใช้งานอุปกรณ์ของโครงการ (ถ้ามี)"
and before "เอกสารแสดงรายละเอียดของงานติดตั้ง (ถ้ามี)" - the handover photos feature above already produces a per-project photo set, so the printed
checklist should offer to check it off alongside the other attachments.

## Loading gate: watchdog
`#loadingOverlay` ("กำลังโหลดข้อมูล...") only clears once `checkAllLoaded()` sees all six of `projects`/`customers`/`companies`/`warehouse`/
`serviceWarehouse`/`users` report their first `onSnapshot` back - but every tab already renders progressively off whatever has arrived so far
(`onAnyUpdate()` re-renders on every single one of those snapshots, not just the last). If a connection to just one of the six stalls or drops
(flaky network, a backgrounded/throttled tab, one bad listener), the app underneath was already fully usable while this plain block element -
it isn't a fixed/blocking overlay, just sits inline above the tab panels in `.content` - kept showing forever, which read as the page being stuck
loading even though everything below it worked. `attachRealtimeListeners()` now also arms an 8s `loadingWatchdog` timeout that force-clears the
overlay (and logs which key(s) never reported, via `console.warn`) if `checkAllLoaded()` hasn't already done it naturally; `checkAllLoaded()` and
`detachListeners()` (called on every fresh sign-in and on sign-out) both clear that timer so it never fires after a normal load or leaks into the
next session.

## Sample data
Rows tagged `sample: true` / names starting `[ตัวอย่าง]` are test data (generators in `tests/fixtures/`, and the two live-site
buttons below). `#deleteSampleDataBtn` on the (admin-only) Trash page hard-deletes every `sample: true` doc across
`SAMPLE_DATA_COLS` (`pm_companies`, `pm_customers`, `pm_warehouse`, `pm_serviceWarehouse`, `pm_projects`, `pm_pendingRoles`,
`pm_photos`) in one go, whether that row is currently live or already sitting in the Trash - it queries each collection
directly (`where('sample','==',true)`), not through the Trash's own `deletedAt` listing, so a soft-deleted sample row is
caught too. `pm_photos` has no Trash concept of its own but is swept the same way, so a sample job's own handover photos
never outlive it as orphaned rows. No rules change was needed: admin already has unconditional delete on all seven of those
collections. Real, non-sample rows are matched by the same tag and are never touched. Audit-log rows written while seeding
still cannot be deleted (rules) - this button doesn't try to.

`#warehouseAddSampleBtn` on the โกดังสินค้า page (admin-only, same visibility toggle pattern as `#catalogUploadBtn`) is a
one-click **add**: a fixed `SAMPLE_WAREHOUSE_SET` of 5 real-looking items (3 CCTV, 2 Switch; every field filled in,
including a full set of unique serials sized to each item's own quantity), tagged `sample: true` and named `[ตัวอย่าง] ...`.
Its actual creation logic lives in `seedSampleWarehouseSet()` - a no-op returning `false` if the set already exists rather
than throwing - so the button's own click handler and the mega-generator below (which also needs these 5 items to exist)
share one array and one guard instead of drifting into two copies of the same data. Written directly with `history: []`
and `sample: true` as extra keys beyond `pm_warehouse`'s non-admin `hasOnly()` create rule - safe only because both
callers are admin-only, since `pmIsAdmin()` bypasses that key restriction entirely. `seedSampleServiceWarehouseSet()` /
`SAMPLE_SERVICEWH_SET` mirror this exactly for โกดังบริการ (5 services, `part`/`brand`=ซัพพลายเออร์/`type`=ประเภทงาน/
`name`=ชื่อบริการ/`note`) - but with **no standalone button of its own**: the user's own call was that "เพิ่มข้อมูลตัวอย่าง"
stays a single entry point on the โครงการ page rather than spreading a button onto every page it touches.

**`#projectsAddSampleBtn` on the โครงการ page** (same admin-only pattern) is that single entry point, and seeds a full,
realistic dataset in one click - reworked from an earlier version that made only 5 projects with one equipment line each,
after a direct report that one line was "too few when testing":
- **5 ซื้อขาย + 5 โครงการ** (`SALE_SAMPLE_DEFS` names + `PROJECT_SAMPLE_DEFS` as `[name, installmentTotal]` pairs), spread
  across **3 sample customers** (`SAMPLE_CUSTOMER_DEFS` - a private company, a government office, a hospital) rather than
  one shared customer, reusing the first existing real company for the letterhead if there is one, else making a throwaway
  sample one (unchanged from before).
- Every job's `items[]` comes from `sampleItemLines(seed)`: **3 goods lines rotated off `SAMPLE_WAREHOUSE_SET`** (by
  `seed % 5`, so consecutive jobs don't all show the identical 3 items) **+ 1 service line off `SAMPLE_SERVICEWH_SET`** -
  exercising the ซื้อขาย/โครงการ form's own สินค้า/บริการ split with real-looking data instead of one bare goods row.
  Every line stays unlinked (`whId`/`svcId: ''`, `status:'done'`) exactly like the old single-item version, so this never
  touches real warehouse stock. โครงการ items use `seed = i + 2` (a different rotation offset than ซื้อขาย's own `seed = i`)
  purely so the two lists don't print identical line-for-line items against each other.
- **โกดังสินค้า + โกดังบริการ** get their own 5-item sets via `seedSampleWarehouseSet()`/`seedSampleServiceWarehouseSet()` -
  each a no-op if that set is already there (e.g. because `#warehouseAddSampleBtn` was already clicked separately), so this
  button is safe to click regardless of what order the two buttons were used in.
- Each โครงการ's Action Plan (`sampleActionPlanSteps()`) is 5 topics, but now **2 of them carry their own sub-items**
  (`SUB_DEFS` inside that function - "จัดซื้อและตรวจรับอุปกรณ์" gets 3, "เดินสายและเชื่อมต่อระบบ" gets 2) and the other 3
  stay plain leaf topics, so sample data exercises both shapes the Gantt/topic-tracker actually have to render, not just
  one. A topic with subs has its own `start`/`end` computed as the min/max of its subs' own dates and `done: true` set
  directly (matching what `persistPlan()` would have computed, since this writes to Firestore directly rather than through
  that function) - every step and sub-item is still `done: true`, keeping the existing "ready to hand over the final
  installment" narrative (`installmentNo = installmentTotal - 1`, `deliveries[]` filled to match, so the โครงการ list's
  "งวดงาน" column reads "รอส่งงวดที่ N" for the LAST installment) unchanged. ซื้อขาย rows get **no** `plan`/installment
  fields at all (a sale has neither) - every item line already `done` instead makes each one immediately ready to test
  "ปิดงาน" on.
- Every job (sale or project) still gets two real `pm_photos` rows (one per set, tagged `equipBrand`/`equipName`/
  `equipSerial` off its own first GOODS line - never the service line, since a service isn't photographed) so its
  "รูปภาพ" page has something real to open and print; `photoCounts` is set to match, and a sale's own `photoSets` defaults
  to both.
- The duplicate-run guard checks BOTH `SALE_SAMPLE_DEFS` and `PROJECT_SAMPLE_DEFS` names together (refusing the whole
  click if either set is already there), while the warehouse/service-warehouse pieces guard themselves independently -
  so re-running this after already using `#warehouseAddSampleBtn` on its own tops up only what's missing instead of
  duplicating or refusing outright.

## Health-check pass (security-reviewer / performance / ux-reviewer)
Run at the user's own request ("check the overall picture, what needs fixing or watching out for") after a run of
feature work, not tied to one diff. Three subagents reviewed the live app independently; fixed what was concrete and
low-risk, left two items as disclosed, deliberate non-fixes below.

**Fixed:**
- **Calendar month grid broke completely on phone width once a real (long) project name was in it.**
  `.cal-month-grid`/`.cal-month-dow` used `grid-template-columns:repeat(7,1fr)` - without `minmax(0,1fr)`, a grid
  track's minimum width defaults to its content's own min-content size, so one cell with a long unbroken chip title
  could force that whole COLUMN wider than 1/7, pushing the other 6 off-screen with no scrollbar to reach them (the
  grid uses `overflow:hidden`). Fixed to `repeat(7,minmax(0,1fr))` on both, plus `min-width:0` on `.cal-month-cell`
  itself (a grid item's default `min-width:auto` can still refuse to shrink below its content otherwise, even once the
  track allows it) - `.cal-chip-mini` already had `text-overflow:ellipsis`, it just never got the chance to apply.
- **The whole ซื้อขาย/โครงการ item-entry form overflowed sideways on phone width, not just its items table.**
  `#prjFormFieldset`/`#svcFormFieldset` (wraps the entire form for the view/edit-mode `disabled` toggle - see
  "click-a-row to view, edit-in-place" above) is a `<fieldset>`, and a bare `<fieldset>` has a browser-default
  `min-width:min-content` - the classic "fieldset trap." A wide item-table row (product select + 3 serial dropdowns)
  was enough to force the ENTIRE fieldset - and therefore every other field in the form, not just the table - out to
  ~747px inside a 343px modal, with no visual hint that the page needed to scroll sideways to see it. Fixed with an
  inline `min-width:0` on both fieldsets.
- **`PHOTO_MAX_BYTES` (900\*1024 = 921,600) didn't match `firestore.rules`' own `pm_photos`/`pm_files` cap
  (exactly 900000).** A photo that passed the client-side size check between those two numbers would still get
  rejected by the rule at save time (`permission-denied`) - a real, reachable UX bug, not just a theoretical mismatch.
  Changed the constant to `900000` exactly.
- **A non-admin job owner could reopen their own closed ซื้อขาย.** `closeJobButton`'s "a closed sale can never be
  deleted" guarantee (see "ซื้อขาย: ปิดงาน" above) was only ever enforced by `deleteEntity()` checking
  `!x.closedAt` client-side - nothing stopped the owner from calling
  `db.collection('pm_projects').doc(id).update({closedAt: firebase.firestore.FieldValue.delete()})` directly, then
  deleting the now-"unclosed" job. `firestore.rules`' `pm_projects` update rule now lets a non-admin owner set
  `closedAt`/`closedBy` for the first time (the real ปิดงาน action still works), but once `closedAt` is already set,
  only an admin may change or clear either field - **this reference copy needs pasting into the Firebase Console and
  re-testing with a throw-away `pmtest.*@example.com` account before it's actually enforced**, per the standing rule
  for any `firestore.rules` change in this repo.
- **`#projectsAddSampleBtn`/`#warehouseAddSampleBtn` had no JS-side admin check**, only the button's own hidden
  visibility - a non-admin could still call the click handler directly from the console. The rules already block the
  warehouse-seeding half for a non-admin (extra `sample`/`history` keys fail `hasOnly()`), so the real exposure was
  narrow (creating fake ซื้อขาย/โครงการ/customers under their own `createdBy`, which they could already do through
  the normal form anyway), but added `if (currentUserRole !== 'admin') return;` to both handlers as defense-in-depth.
- **A handful of composite/hardcoded strings still showed Thai in English mode**, caught by screenshot rather than a
  DOM check: the Action Plan list card's "N หัวข้อ · ดำเนินการแล้ว X/Y" line, the ซื้อขาย/โครงการ list's "Items"
  column ("N รายการ" / "ดำเนินการแล้ว X/Y") and its "งวดงาน" sub-line ("ครบทุกงวด" / "รอส่งงวดที่ N"), the
  calendar's own "+N เพิ่มเติม" month-cell overflow chip, and the item-form's "not linked to a warehouse/service"
  hint text. The first four are composite strings (mix a fixed word with live data) so they now pick their own
  English/Thai wording off `currentLang` directly, same pattern as `renderPager()`; the calendar warranty-expiry
  event's `meta:'ประกันหมดอายุ'` and the item-form hint strings are static, so those just needed a dictionary entry.

**Left as disclosed, deliberate non-fixes (not silently ignored - flagged to the user directly):**
- **`commitProject()` never re-reads the `pm_projects` document itself inside its own transaction** before
  overwriting it with `tx.set`/`tx.update(ref, full)` - it transactionally reads/writes the WAREHOUSE docs it touches,
  but the project document's own update is a blind overwrite of whatever was in the form when it was opened. Two
  people editing the same job at once could have the second save silently clobber the first's changes, and the second
  save's own `stockEffects()` diff is computed against the stale `editingOrigItems` snapshot from when THEIR form was
  opened, not the other person's already-saved state. This got a little more exposed by the "Item status" removal
  above (stock changes used to also apply instantly per-row for an already-open job; now everything waits for one
  whole-form save, widening the window a real concurrent edit has to collide in) - real fix would need either an
  optimistic-concurrency read/check inside the transaction or narrowing to field-level updates, both bigger changes
  than this pass's scope. Flagged for the user to decide priority on, not fixed here.
- **`pm_warehouse` update rule lets any approved user directly edit any warehouse item's quantity/serials/history**,
  with no check that the change matches a real effect from an actual `pm_projects` save - this is an existing,
  already-documented trust model (shared warehouse, not per-transaction verified), not something this session's
  changes made worse, so left alone rather than redesigned as part of a health-check pass.

## Health-check pass, round 2 (security-reviewer / performance / ux-reviewer)
A second independent pass, same format as above - run after the Action Plan card-widget work, specifically scoped to
not re-report anything round 1 already covered. security-reviewer found one CONFIRMED high-severity issue with a real
exploit path; fixed it plus everything else concrete and low-risk. Two performance findings needed a data-model change
bigger than a health-check-scale pass and were flagged for the **database** agent rather than fixed on the spot - it
later designed and shipped both as a dedicated follow-up, see the last two bullets of "Fixed" below. Two UX items were
put to the user directly and answered inline.

**Fixed:**
- **Stored XSS via `<img src="data:TYPE;base64,DATA">` built from unescaped Firestore fields, in 13 places across 6
  features** - `type`/`data` (handover photos, `pm_photos`), `photoType`/`photoData` (ค่าเดินทาง photos,
  `pm_travelExpenses`, 3 render sites + the in-memory create-form picker), `avatarBase64` (ผู้ใช้งาน list + the
  add-user modal's own in-memory preview), `logoBase64` (company letterhead, both the print document and the
  companies list/popup), and catalog PDF `thumb` (postcard grid + upload preview). All of these interpolate a
  Firestore-sourced (or, for the in-memory ones, still Firestore-bound) string directly into an HTML attribute via a
  template literal assigned to `innerHTML` - a value containing `" onerror="..."` breaks out of the `src="..."`
  attribute and runs arbitrary JS in whoever's browser renders that row. Confirmed exploit path: an approved
  non-admin user (no special access needed) writes a crafted `avatarBase64` directly through the Firebase SDK
  (bypassing the app's own upload UI entirely, which always produces a clean data URL) onto their OWN `pm_users` doc -
  the rules' own update rule has no format check on that field - then waits for an ADMIN to open "ผู้ใช้งาน" (which
  renders every row, admin included); the payload runs in the admin's own session and can immediately rewrite the
  attacker's own `role` to `'admin'` from there, a full privilege escalation. The same pattern reaches an admin via
  `pm_photos`/`pm_travelExpenses` too (attacker attaches a crafted photo to their OWN project/trip, waits for admin to
  open that photo page or print it). Fixed by wrapping every one of these 13 interpolations in the existing
  `escapeHtml()` helper (already used everywhere else in the file for exactly this) - `escapeHtml()` escapes `"` and
  `'` too, so it's attribute-safe, not just text-safe.
- **`firestore.rules` hardened to match**, so the same hole can't be reopened by a future code change that forgets to
  escape: a new shared `pmValidImageField(type, data)` function restricts `type` to a real image mime
  (`['image/jpeg','image/png']`, matching what the app itself ever actually writes) and `data` to the base64 alphabet
  via `.matches('^[A-Za-z0-9+/]*={0,2}$')`, applied to `pm_photos`' create rule and (via a small `pmValidPhotoFields()`
  wrapper, since `photoData`/`photoType` are optional - only present once a trip has a photo at all) to
  `pm_travelExpenses`' create/update rules. `pm_travelExpenses` also had no size cap on `photoData` at all before this
  (unlike `pm_photos`/`pm_files`'s existing `< 900000` cap) - folded into the same `pmValidImageField()` check.
  `avatarBase64` on `pm_users` was NOT given the same treatment (it's a full `data:image/jpeg;base64,...` data URL,
  not a bare base64 string like the other three, so it needs its own regex shape) - flagged to the user as a smaller
  follow-up rather than done opportunistically here, since the client-side XSS is already closed and this would be
  defense-in-depth on top of that, not a live hole.
- **`deletedAt` (Trash) can now only be SET by a non-admin owner, never cleared/changed once set** - `pm_customers`,
  `pm_projects`, and `pm_travelExpenses`'s update rules all previously left `deletedAt` completely unguarded for a
  non-admin owner (only `pm_projects`' `closedAt` had a similar guard, from round 1), so any owner could restore their
  own trashed record directly via the SDK (`.update({deletedAt: FieldValue.delete()})`) without going through the
  admin's Trash tab at all - contradicting the documented "Trash tab (admin) restores" model. Same shape as the
  existing `closedAt` guard: `resource.data.get('deletedAt',null)==null || request.resource.data.get('deletedAt',null)
  == resource.data.get('deletedAt',null)` - a non-admin can go null -> a value (the real "ลบ" action) but never touch
  it again once it's set; only `pmIsAdmin()` bypasses that.
- **`pm_projects`' `closedBy` can no longer be forged on the first ปิดงาน** - the existing `closedAt` guard (round 1)
  only locked `closedBy` once `closedAt` was ALREADY set; the very first transition (`closedAt` null -> a value) had
  no check that `closedBy` was the caller's own uid, so an owner could close their own sale and attribute it to
  someone else in the audit trail. Added `request.resource.data.get('closedBy',null) == request.auth.uid` to that
  first-close branch specifically (a ternary on `resource.data.get('closedAt',null)==null`, since the "already closed"
  branch's existing check is unrelated and unchanged).
- **The new Action Plan card widget's weekly-bar tooltips are now reachable without a mouse** - `tabindex="0" role="img"
  aria-label="..."` added to each `.plan-card-bar-col` (see the widget's own section above) - a ux-reviewer finding
  that the bars carried zero information outside mouse hover once round 1's own "drop the day labels" change shipped.
- **The widget's two stat lines are now `currentLang`-aware, and reworded to match the detail view's own phrasing** -
  see the widget's own section above; both were ux-reviewer findings (one a gap in the English-mode pass this
  session's "Language: English overlay" work already did everywhere else on this same card; one a copy inconsistency
  between this card and `renderPlanDetail()`'s `#planMeta` for the identical number).
- **`pm_users` is no longer read by every approved user - a non-admin's own listener now only ever subscribes to
  their own single document.** `attachRealtimeListeners()`'s `users` subscription now branches on `isAdmin`: admin
  keeps the original `watch('users', db.collection(COL.users), ...)` full-collection listener (needed for the
  "ผู้ใช้งาน" management page), while a non-admin gets a brand-new `watchDoc('users', db.collection(COL.users)
  .doc(currentUserUid), ...)` - a single-document listener (`watchDoc()`, a new sibling to the existing `watch()`
  helper, identical loading-gate/error-toast wiring but built around a `DocumentSnapshot` instead of a
  `QuerySnapshot`) that resolves to a one-element `data.users` array holding just their own profile. This was
  confirmed safe before being done: every non-admin-facing feature that reads `data.users` (`renderUsers()`'s own
  self-view filter, `userFullNameTH()`/the sidebar avatar, ค่าเดินทาง's claim header) only ever needed the CURRENT
  user's own doc to exist in that array, never anyone else's - grepped every `data.users` call site first to confirm
  nothing else depended on seeing other users. `firestore.rules`' `pm_users` `list` rule narrowed to admin-only (plus
  the pre-existing one-time bootstrap-check branch, untouched) since a non-admin's read now goes through `get`
  (already covered by the existing per-document rule) rather than `list` at all - **publish this rules change** like
  any other. This also incidentally closed performance finding (3) below (every colleague's `avatarBase64` no longer
  downloads to every non-admin on login) as a side effect of the same fix, not a separate change.
- **`loadProjectFiles()` no longer fetches a NEW attachment's full base64 bytes just to show its name/size/date** - the
  original finding: even a read-only VIEW of a job (just clicking a row in ซื้อขาย/โครงการ - see "click-a-row to view,
  edit-in-place" above) ran the exact same query as editing it, pulling every attached file's full `data` field even
  though that view only ever displays metadata, discarding up to ~5.2MB per row click on a job with a full 8
  attachments. Firestore's client SDK has no field-projection on a query (`.select()` only exists server-side, in the
  Admin SDK) - the only real fix is moving the bytes out of the document the query returns at all. A NEW upload now
  writes its metadata doc (`pm_files/{id}`: `projectId`/`ownerId`/`name`/`size`/`type`/`createdBy`/`createdAt`, exactly
  as before minus `data`) and its actual bytes as a sibling `pm_files/{id}/blob/content` document in the SAME
  `db.batch()` (two new shared helpers, `createFileRecord()`/`deleteFileRecord()`, used by both the general "ไฟล์แนบ"
  uploader and ปิดงาน's own signed-document upload so neither drifts into writing the old inline shape by hand again) -
  `loadProjectFiles()`'s own query is completely unchanged, it just now returns lighter documents for anything uploaded
  from here on. `downloadProjectFile()` is the only place that ever needs the bytes: it uses `f.data` directly when
  present (an OLD row, saved before this change, still has it - already sitting in memory from the same query, nothing
  to gain by pretending otherwise) and otherwise fetches `fetchFileBlobData()` on demand, exactly once, only when
  "ดาวน์โหลด" is actually clicked. **This does NOT shrink an OLD attachment already in the database** - its `data` is
  permanently inline on that one document and there is no way to stop a collection query from returning a field that's
  actually on the matched document; only a (not-yet-written) migration moving every existing row's `data` into its own
  `blob/content` doc would close that gap, which is a bigger, data-rewriting change deliberately left undone here since
  it needs to run once by hand against the live project, not shipped inside a code change. `firestore.rules`' `pm_files`
  create rule now treats `data` as OPTIONAL (validated exactly as before when present, simply absent for a new upload)
  and a new `blob/{blobId}` subcollection rule validates the new sibling doc (`ownerId` duplicated onto it directly,
  rather than looked up on the parent via `get()`, purely so the rule can check scoping the same flat way every other
  collection here already does) with the same size cap and admin/owner read-write shape as the parent - **publish this
  rules change**. Purging a project (Trash's single/bulk purge) now deletes each attachment's `blob/content` doc
  alongside its metadata doc too, same as it already did for catalog PDF chunks.
- **`pm_warehouse`'s shared listener no longer carries a NEW withdrawal/return entry's full content to every signed-in
  session** - the original finding: `history[]` (capped at 500 entries, each holding `serials[]`/`projectName`/etc.)
  loaded in full for every role even though the warehouse LIST view only ever read `history.length`, and the full
  per-entry content was only ever actually used one item at a time, inside `openSerialModal()`'s own history table.
  `warehouseEffectPatch()` (called from `commitProject()`'s stock-effect transaction) now returns `{patch, entries}`
  instead of a `history[]`-bearing patch: `patch` only ever touches `quantity`/`serials` plus a new `historyCount`
  counter (`firebase.firestore.FieldValue.increment(entries.length)`, the exact same pattern `pm_photos`' own
  `photoCounts` already uses) on the warehouse doc itself, while `entries` are written by the SAME transaction into a
  `pm_warehouse/{id}/history/{entryId}` subcollection (one document per withdrawal/return) instead of appended to an
  array field. `historyCount` is what keeps the warehouse list's own "เบิก/คืน N ครั้ง" subtext and the Excel export
  showing a real number cheaply (`warehouseHistoryCount(w)`, a tiny helper) without ever loading a single entry's
  content for every session. An item's OWN pre-existing inline `history[]`, if it already had one before this change,
  is left completely untouched going forward - frozen at whatever it was, never read or rewritten by
  `warehouseEffectPatch()` again - so `warehouseHistoryCount()` adds that frozen length to the live `historyCount`
  (covering an item that had history before this change AND has been touched again since), and `openSerialModal()`
  (now `async`, the only place in the app that still needs an item's full entries) renders that same frozen inline
  portion immediately/synchronously, then fetches the `history` subcollection on demand and merges it in once that one
  extra read resolves - a legacy-only item's content never visibly changes after the first render; one with new
  activity gets the rest a moment later. No 500-entry cap on the new subcollection (unlike the old array) - that cap
  only ever existed to keep one document's content under Firestore's 1 MB limit, which a subcollection of many small
  documents never shares, so there's nothing left to cap. `firestore.rules`' `pm_warehouse` update rule gained
  `historyCount` to its `hasOnly()` list (type-checked as a number, never allowed to shrink, same shape as the existing
  `history` guard) and a new `history/{entryId}` subcollection rule - immutable like `pm_auditLog` (create-only; only
  an admin may delete, which purging a warehouse item from Trash now does alongside the item itself) - **publish this
  rules change**. `seedSampleWarehouseSet()` (the admin "+ เพิ่มข้อมูลตัวอย่าง" seeder) no longer writes an inline
  `history: []` on a brand-new sample item either, matching what a normal (non-sample) new item has always looked
  like (no `history` field at all until it's actually touched).

**Put to the user directly, answered inline (not independent judgment calls):**
- Whether to fix the weekly-bar chart being nearly unreadable on phone width (tiny label-less dots, no hover on
  touch) - the user chose to leave it as-is for now rather than add a visible fallback or a partial day-label revival.
- Whether to make the widget's two stat lines `currentLang`-aware (a change attempted once earlier in this same
  session and stopped mid-edit by the user at the time) - asked again now that an independent reviewer flagged it as
  a real gap; the user said yes this time, see "Fixed" above.
