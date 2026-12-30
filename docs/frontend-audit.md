# RepoGuard AI · Dashboard audit and redesign plan

**Decision for review · Phase 4 · design only**  
[Audit](#current-product) · [Navigation](#navigation) · [Visual system](#visual-system) · [Wireframes](#four-screen-wireframes) · [Components](#component-inventory) · [Delivery](#implementation-order)

A developer working on `review.py` changes `if not code.strip()` to
`if not source.strip()` but leaves the parameter named `code`. In the saved
[preview](images/diff.png) the addition is patch row 6. Its actual position
in the new file is **line 2**. In the [saved model response](images/review.png),
the reviewer describes a rename and suggests tests. An undefined name can be
missed behind a plausible explanation. The product should let the developer
answer three questions in order: What changed? Which tool observed what?
Which claims still need evidence?

The recommended direction is a charcoal code surface surrounded by warm paper,
with a single muted-lime action in the review toolbar. Keep the diff visible
while reading the explanation. Spend the recovered vertical space on the
developer's source and its evidence. Open directly into Review.

## Current product

### Evidence and limits

I inspected the current single Vue entry point, all eight child components,
both Pinia stores, both services, all four CSS files, the HTML entry, package
scripts, Vite config, frontend tests and Python dashboard contract. The two
linked screenshots illustrate the layout at 1230 px. They predate the current
static-report section and some labels. Source governs the behavior below.
This is a source and screenshot audit. Mobile layouts, keyboard behavior,
browser zoom and screen reader output need live verification in implementation.
The three trusted frontend tests passed locally. They use simulated responses.

UI/UX Pro Max's local Developer Tool / IDE, Data-Dense Dashboard, Developer Mono,
Vue, keyboard and contrast references informed this proposal. Emil's design
engineering guidance favors instant feedback on frequent actions. The motion
review below applies improve-animations review mode. See the [local guide](frontend-skills.md).
No font, library, network asset, new route, inference or generated design system
is needed for planning.

### Priority findings

| Priority | Evidence in the current tree | Consequence and proposed decision |
| --- | --- | --- |
| P0 | [CodePreview](../frontend/src/components/CodePreview.vue#L23) colors by first character and numbers every physical row. [CSS](../frontend/src/styles/workspace.css#L145) inserts those numbers as generated content. | File headers look like changes. A reviewer can follow the wrong line. Parse hunk headers into old and new counters, leave metadata gutters blank and show literal signs. Degrade to raw patch when uncertain. |
| P0 | [Server](../app/dashboard.py#L61) returns Ruff evidence plus model prose, including a fallback string on model failure. [Store](../frontend/src/stores/review.js#L88) keeps only the formatted static report and prose. [Panel](../frontend/src/components/ReviewPanel.vue#L129) displays a single review phase. | A tool diagnostic, an unavailable model and a suspected defect need different treatment. Keep structured Ruff data in memory alongside the original report. Scope every status to its evidence. Never infer verification from prose. |
| P0 | [Review store](../frontend/src/stores/review.js#L33) clears the report, preview and snapshot on a new preview. Run clears the current report again. The backend checks the snapshot before inference. | Protect that stale-data guard. Warn before replacing an unsaved result and offer save, download, discard or cancel. A stale preview needs a visible Refresh action. Keep context changes distinct from navigation. |
| P1 | [App](../frontend/src/App.vue#L41) and [toolbar](../frontend/src/components/ReviewToolbar.vue) repeat file, task and instructions. The screenshots show about 310 px above the panels and an illustration occupying the ready state. | On a short laptop screen the developer sees little of the code. Place repo, scope and action in two short rows. Remove the empty illustration, repeated title, sparkle decoration and repeated local claims. |
| P1 | [Current grid](../frontend/src/App.vue#L57) is 50/50 from Bootstrap md, while [source height](../frontend/src/styles/workspace.css#L125) is fixed by viewport. Long reports grow the page, moving both code and export actions away. | Give code about 60% and make the report actions reachable at its header. Keep the two panes independently navigable at wide widths. At smaller sizes preserve the selected line and position on switching views. |
| P1 | [References](../frontend/src/components/ProjectReferences.vue) sit below the preview. Context changes rebuild the snapshot. The [dashboard](../app/dashboard.py#L45) returns reference records at preview time. | Put inclusion with the run controls. Show actual passages and source locations before running. Distinguish disabled, retrieving, missing preview and no matches. Inclusion establishes what was sent, never proof that the model followed a rule. |
| P1 | [SavedReviews](../frontend/src/components/SavedReviews.vue#L14) opens a native modal, swaps list and detail, and compares path, scope and snapshot. A different snapshot can still be compared. | Preserve native focus behavior until a full history view has keyboard entry, back, return focus and scope guards. A different snapshot needs persistent labels on both reports. History stores report text and reference paths. It cannot reconstruct a previous diff. |
| P1 | [ReviewPanel](../frontend/src/components/ReviewPanel.vue#L19) owns the elapsed clock, temporary clipboard text, error notices, save, download and Markdown assembly. [SavedReviews](../frontend/src/components/SavedReviews.vue#L96) repeats report presentation. | A screen change can reset timers or strand a notice. Keep review state mounted and use one report presenter and export formatter across live, saved and comparison views. Show action feedback next to its trigger. |
| P1 | [History store](../frontend/src/stores/history.js) prepends a save and keeps 20. [Storage validation](../frontend/src/services/history.js) allows old records without static evidence. | Surface impending eviction and code privacy at save. Handle unavailable, full, damaged and cross-tab-deleted records. Never read absent historical evidence as zero diagnostics. |
| P2 | [Base](../frontend/src/styles/base.css) uses a pale green shell, 72 px header, 34 px title and a glowing local dot. [Workspace](../frontend/src/styles/workspace.css#L92) styles all sections as rounded elevated panels. Saved reports inherit that nesting. | The local dot can look like service health. Use a plain workspace label and display the configured model once. Use a shared divider for adjacent panes and reserve elevation for overlays. |
| P2 | [Workspace](../frontend/src/styles/workspace.css), [history](../frontend/src/styles/history.css) and [mobile](../frontend/src/styles/mobile.css) restyle buttons, panel headings and notes with element selectors, IDs and repeated sizes. Review and history repeat inline preformatted text styles. | Centralize state, type, spacing, control sizing and code overflow in semantic classes. Keep IDs for labels and test hooks. Limit Bootstrap to the existing reset, grid and utilities. |

### Interaction and accessibility

- **Reading order.** At 768–800 px the two Bootstrap columns coexist with a
  wrapped toolbar. At narrower widths source and references precede the
  entire report. A developer can miss an error below the fold. The current
  source height becomes 225 px at 540 px. Make status and a Findings jump
  available next to scope at all sizes.
- **Focus.** Retain the native labeled file select, pressed scope buttons,
  focusable code pane, labeled references checkbox, native confirmation and
  existing status regions. Make decorative SVGs hidden from assistive technology.
  Keep repository and local scope reachable when the current mobile CSS
  sets the local text to 0 px. Give truncated paths a selectable full-text view.
  Provide visible focus inside overflow edges. Check focus restoration after
  opening a saved report, removal, cancellation and failed requests.
- **Evidence.** The report is returned as a single response. A spinner cannot
  indicate which check has finished. Existing markup puts status inside a
  busy region, potentially delaying announcements. Place a polite phase
  announcement outside the busy region, keep seconds silent, and announce
  actionable failures once. A completed request alone conveys no safety result.
- **Controls.** The existing toggle is 34 × 20 visually. Its enclosing label
  enlarges the hit area. Saved dialog buttons can be 36 px high. Test the
  complete hit region and aim for 44 px on coarse pointers. Replace the
  color-only diff help with explicit added and removed labels and preserve
  the actual signs. A dimmed disabled action needs an adjacent reason.
- **Text.** Preserve Vue text interpolation and the small formatting vocabulary
  in [ReviewText](../frontend/src/components/ReviewText.vue). Keep dynamic
  headings subordinate to the evidence source. Limit code overflow to its own
  named region. Treat model-generated commands, suggested tests and Markdown
  as inert, including in saved reports. Keep file and line data left-to-right
  inside bidirectional labels.

### Motion review

| Before | After | Why |
| --- | --- | --- |
| [Run button spinner](../frontend/src/components/ReviewToolbar.vue#L56) uses Bootstrap rotation. The installed reduced-motion rule slows the loop. | Use an immediate Reviewing… label and the existing elapsed timer, with a fixed button width and a static indicator for reduced motion. | A long inference already has textual progress. Continuous rotation adds distraction for people requesting reduced motion. |
| [Hover backgrounds](../frontend/src/styles/workspace.css#L26) apply on every pointer and can persist after touch. | Gate hover by hover capability and fine pointer, retain immediate focus and press feedback. | A previous touch should never resemble selection. |
| [Copy feedback](../frontend/src/components/ReviewPanel.vue#L84) changes the caption and schedules a reset. | Keep a fixed action slot, clear the previous timeout on repeat, announce success near Copy. | Prevent reflow and avoid the first timer cutting short the second success. |

**Motion verdict: Block carrying the existing spinner into the redesign.**
Reduced motion needs a static alternative. Keep the current instantaneous
scope selection and switch state. No custom entrance, scroll, page, pane,
keyboard, saved-list or code-line animation is justified. Keep keyboard focus
instant and screen changes interruptible. There is no measured reason for
a motion dependency.

### State, data and test audit

| Boundary | Preserve | Design consequence |
| --- | --- | --- |
| [main.js](../frontend/src/main.js), [index.html](../frontend/index.html), [Vite](../frontend/vite.config.js) | Vue 3, Pinia, Bootstrap CSS followed by the four project sheets, same-origin entry, generated app/web/dist assets | One mounted app and document title per active view. Leave dashboard.js, style.css, index.html and all scripts intact. |
| [API service](../frontend/src/services/api.js) | GET files, POST preview and POST review. Pass path, diff, references and snapshot as today. | Show root, model name, paths, source text and supplied passages only. No branch name, project-wide health, per-test outcome or service heartbeat is available. A non-JSON transport failure needs readable recovery copy. |
| [Review store](../frontend/src/stores/review.js) | Initial refresh, preferred example or first available file, stale-preview protection, workspace-change rejection, loading and review locks | Keep one store across views. Separate visual request state from evidence confidence. Preserve current results on navigation. Preview and run remain explicit for input changes. No inference on navigation. |
| [History](../frontend/src/services/history.js), [root lifecycle](../frontend/src/App.vue#L20) | Workspace-scoped v1 key, old reports, optional static text, 20 rows, storage event refresh, browser-only consent, deletion | Keep the persisted record format. Treat old reports as read-only text. An unreadable store shows unavailable instead of a zero count. Avoid persisting source, passages, extra model text or new tool payloads. |
| [Frontend tests](../frontend/tests/dashboard.test.js) | Three Node tests cover mocked selection and preview binding, clean diff and denied preview, legacy storage and cap | No mounted component, focus, visual, responsive, browser clipboard, download or motion checks. The existing server tests cover request origin, stale input, reference-aware diffs and clean diffs. No test establishes a visually usable review. |

## Navigation

Use four hash destinations so the Python server keeps serving the existing
root URL. Keep a small persistent top bar with the project name, repository
name and text links. Default `/` and `#/review` open Review. Use a visible
underline and aria-current on the active destination. Browser Back restores
the last view and focus. Use navigation links for screens and ordinary
buttons for actions. Avoid routing private paths, snippets, prompts and
reports through URLs. Keep report selection in memory.

| Destination | Developer's question | Existing data and action |
| --- | --- | --- |
| Overview · #/overview | Where did I leave off? | Current workspace, supported file count, current review in this tab, recent saved reports and storage capacity. Continue review or open a saved report. |
| Review · #/review | What changed and what supports each claim? | Preview, whole file or diff, reference inclusion, explicit Run review, comparison of evidence with code, export and local save. |
| History · #/history | What did the previous report say? | Saved list, single report, compare with current, delete and reuse report actions. Header count reflects local storage only. |
| Settings · #/settings | Which workspace and model am I using, and what is saved? | Read-only configured values plus local presentation preferences. Show the link to history for deletion. |

At narrow sizes keep four text links on a second row. A single navigation
component can use hashchange with a fixed allowlist. Unrecognized hashes
return to Review. Route changes keep the review store alive. Preserve existing
busy locks on review inputs and opening history. Always allow a return to the
active review. No router package is needed.

## Visual system

**Warm paper and charcoal.** Read one continuous working document. A narrow
olive rule marks the active location. Lime highlights the primary action on
a dark toolbar and a two-pixel selection rail in code. Reserve red and green
diff washes for removed and added source. No gradients, glowing health dots,
decorative metrics, permanent icon rail or illustrations. Use the current
shield once in the masthead. Use copy, close, expand and refresh glyphs only
where their action is clear and labeled. The editorial detail is a fixed
line-number gutter paired with rule and source labels aligned on the same grid.

### Palette

Names below are proposed CSS variables. Ratios use WCAG relative luminance,
rounded for these exact flat pairs. Recheck rendered states with opacity,
selection and syntax colors in a browser.

| Token | Value | Use and contrast |
| --- | --- | --- |
| --canvas / --surface / --subtle | #F2F2ED / #FAFAF7 / #ECEDE6 | Shell, primary reading surface, table headers |
| --ink / --muted | #22251F / #555A52 | Main and secondary text on surface, 14.85 and 6.76 to 1 |
| --edge / --control-edge | #DADDD4 / #767A70 | Decorative separators and control outlines. Control outline 4.19 to 1 on surface |
| --code-bg / --code-ink / --gutter | #20231F / #ECEEE7 / #ABB3A5 | Source and numeric labels, 13.58 and 7.36 to 1 |
| --action / --action-ink | #C1D987 / #20231F | Run review and selected code rail, 10.25 to 1 |
| --focus-light / --focus-dark | #526B24 / #C1D987 | 5.76 to 1 on paper and 10.25 to 1 on charcoal |
| --added-bg / --added-text | #223B2B / #C5F5CF | Plus prefix, new gutter, 10.03 to 1 |
| --removed-bg / --removed-text | #462B2B / #FFD1C9 | Minus prefix, old gutter, 9.27 to 1 |

### Evidence contract

When the developer sees `F821 source`, Ruff has reported an unbound name.
It has established a diagnostic, leaving the model's claims about impact and
suggested fixes open. The dashboard returns a Ruff report and unstructured
model text. It has no structured per-claim validation result. Use **source**
and **evidence state** as separate fields. Run status is independent of both.

| Visible label | Ink / fill · contrast | Eligibility and text alternative |
| --- | --- | --- |
| Tool-detected · Ruff | #31547D / #E9EFF7 · 6.74 | Current diagnostic. Always show tool, rule, location and message. Preserve scope and any incomplete baseline warning. |
| Suspected · Unverified | #794509 / #FFF1D7 · 7.05 | Model narrative, including confident statements. A tag stays above the prose. No automatic severity, line links or finding counts inferred from Markdown. |
| Inconclusive | #574286 / #F0ECFA · 7.15 | Name the missing evidence and scope. Example: HEAD unavailable, current-file results only. Reserve a per-claim verdict for explicit evidence. |
| Verified | #186145 / #E7F2EB · 6.46 | Future only. Require a trusted per-claim verdict, exact scope and snapshot, method and evidence. A green marker requires the text and evidence link. No dashboard payload currently enables this. |
| Check failed | #912F25 / #FBEAE6 · 6.83 | Show the failed step, retained evidence and possible next action. A failed check never presents as a clean review. |
| No result supplied | Muted on surface | Use for absent historical fields. Zero diagnostics requires a completed applicable check. |

Render labels as text with a compact square or rule, never as color alone.
A comparison failure leaves individual current-file Ruff observations visible.
A failed model request can arrive as fallback prose in a successful response.
Display the returned text under Model review, unverified. Avoid guessing
availability from its wording. Use call-level errors only when provided.
The evidence area can explain that runtime validation was not requested in
the dashboard. It cannot invoke Docker, the CLI or the experimental comparator.
The proposed badges are semantic examples. No synthetic verified event belongs
in a real report.

### Typography and dimensions

Use the existing native sans stack with system-ui first, then -apple-system,
BlinkMacSystemFont, Segoe UI and sans-serif. Use ui-monospace, SFMono-Regular,
Menlo, Consolas and monospace for code, hashes, counts and line references.
Keep ligatures off in source so the developer can read operators literally.
No remote font. Use tabular numbers for elapsed time and table counts.

| Role | Size / line height, px | Weight | Application |
| --- | --- | ---: | --- |
| View title | 22 / 28 | 600 | Overview, history and settings. Review uses the file path as its 18 / 24 h1. |
| Section | 16 / 24 | 600 | Source, findings, report groups |
| Body | 16 / 24 | 400 | Guidance, settings and long explanations |
| Compact UI | 14 / 20 | 500 | Rows, buttons, switch labels and tabs |
| Code | 14 / 22 | 400 | Python, patches and examples, tab size four |
| Metadata | 13 / 18 | 400 or 600 | Short provenance, time, filename context and rule labels |

Use rem units in implementation. Spacing scale 4, 8, 12, 16, 20, 24, 32, 48 px.
Shell 52 px, review toolbar 56 px, pane header 40 px, controls 36 px desktop,
44 px coarse pointer, 16 px inline icons, 1 px rules. Use 4 px radii on controls,
6 px on overlays and square pane edges. Normal focus is a 2 px visible outline
with 2 px offset. Use an inset ring or double ring where overflow clips it.
Body copy wraps at roughly 68 characters. Preserve indentation and horizontal
scroll for code. Buttons and toggles require a distinct border, selected state,
pressed feedback, focus, and disabled reason. Plan for system forced colors
using native checkboxes, visible signs and system outlines.

### Layout rules

- **1200 px and up:** full-width working area with 24 px gutters. Use a 3:2
  code-to-evidence grid, minimums 560 and 380 px. Other views cap at 1160 px.
  Keep reviewing controls above the fold and the first 15 lines visible at
  1280 × 720 for a sufficiently long patch. Put references below the source
  in a labeled disclosure. Avoid stacking report cards.
- **960–1199 px:** use 16 px gutters, grid min widths 480 and 340, flexible
  remainder. Wrap file controls onto a dedicated row before shortening scope
  labels. Keep file path selection and both panes usable at 1024 px.
- **Below 960 px:** one document column, visible in-page links to Code,
  Findings, References and Evidence. Preserve all sections in DOM order.
  On completion announce results with a jump link. No automatic scroll while
  reading. Compare by switching Saved / Current on small screens.
- **Below 600 px:** use 12 px edges, two header rows, full-width file select,
  scope and refresh on one row, references and Run together if space permits.
  Allow a separate Run row at 320 px. Long paths wrap at separators. Pin only
  one small navigation row if space allows. Remove sticking at high zoom or
  short landscape heights. No page-level sideways scroll. Let code scroll
  horizontally with its gutters intact.

## Four screen wireframes

The frames illustrate hierarchy and reading order. Brackets indicate controls.
Rows and counts are examples. All proposed destinations use the current local
workspace. New settings are pending frontend features.

### 01 · Overview

Show one place to resume and a short list of intentionally saved reports.
A newcomer sees the available Python files and a direct way to start. No
repository-wide bug counts can be inferred from a single-file report.

```text
RepoGuard    demo-project      Overview*    Review    History  2    Settings
──────────────────────────────────────────────────────────────────────────
Workspace                                              Local · This browser

demo-project                                   [Continue review →]
12 Python files available                      Configured model
                                               qwen2.5-coder:7b
Current in this tab
review.py                    Git diff · completed                [Open]
──────────────────────────────────────────────────────────────────────────
Saved in this browser                                     [View history]
Path                         Scope             Saved             Action
src/auth.py                  Whole file        Today 10:05       [Open]
lib/filters.py               Git diff          Yesterday 17:12   [Open]

Saved reports may quote private code.                   2 of 20 slots used
```

If the workspace is loading, hold stable text positions. On first use replace
Continue with Choose file and place focus in the workspace selector. When
no supported files exist show Refresh and a short supported-file explanation.
A storage error leaves the current review available. Display latest only when
it exists. Never count an unsaved run as saved. Recent rows open History.

### 02 · Review workspace

This is the default destination. Use the same toolbar and line gutter before
and after review. The report below is an illustrative response. No live check
was triggered to draw these diagrams.

```text
RepoGuard   demo-project     Overview   Review*   History  2   Settings
──────────────────────────────────────────────────────────────────────────────
[ src/review.py            ▾ ]  [Whole file | Git diff*]  [Refresh]  [Run review]
Changes since HEAD                 [x] Include references · 1    Preview ready
┌─────────────────────────────────────────────┬────────────────────────────────┐
│ src/review.py                  Unified diff │ Findings      [Report actions] │
│ Old New                                     │                                │
│         @@ -1,4 +1,4 @@                     │ TOOL-DETECTED  Ruff            │
│   1   1 def review(code):                   │ New vs HEAD · 1 diagnostic     │
│   2     -   if not code.strip():            │ F821   [review.py:2:12]        │
│       2 +   if not source.strip():         ◀│ Undefined name 'source'        │
│   3   3         raise ValueError            │                                │
│   4   4     return code                     │ SUSPECTED   Unverified         │
│                                             │ Qwen · qwen2.5-coder:7b        │
│                                             │ “The guard may have changed.”  │
│                                             │ Check against the code.        │
├─────────────────────────────────────────────┼────────────────────────────────┤
│ [▾ References supplied · 1]                 │ Validation evidence            │
│ docs/rules.md:3                             │ Ruff · New diagnostics vs HEAD │
│ “Reject empty input before review.”         │ Runtime check · Unavailable    │
│                                             │ [Show original tool output]    │
└─────────────────────────────────────────────┴────────────────────────────────┘
Report actions open    [Copy report]   [Save locally]   [Download .md]
```

**How the review works**

1. Choose a file, scope and reference preference. Refresh reloads files and
   preview. The selected path, checkboxes, actual code and passages come from
   the existing preview. Supply a short HEAD explanation via accessible help.
   Let the user see the matching passages before sending any review request.
2. Run review submits the current snapshot. Lock changes and repeated runs,
   retain code and references, and display elapsed time once. While waiting,
   show “Reviewing locally · 18 s”. The server delivers tool and model results
   together. Preview-only copy says “Run review to check this snapshot.”
3. On response, show the static evidence first. Select F821 to focus and
   highlight new line 2 while preserving the triggering button as the return
   point. Use file mode line numbers directly. In diff mode parse each
   `@@ -old,count +new,count @@`. Context advances both columns. Removals
   advance old only and additions advance new only. File headers, hunk metadata
   and end-of-file notices consume neither. A source line starting with ++
   inside a hunk can legitimately appear as +++. Parse it by hunk state.
4. If the row lies outside the patch or the header is ambiguous, show the
   original location and a “Not shown in this patch” explanation. Keep the raw
   patch accessible. Never guess a row or switch scope automatically.
5. Expose supplied passages with full paths and text. Reading or collapsing
   this list preserves the report. Changing inclusion requests a new preview.
   Leave model prose intact with a distinct source heading. The validation
   area describes the actual Ruff run and comparison coverage. Keep failures
   visible even when there are no diagnostics.
6. Report actions use the current copy, confirmed browser save and Markdown
   download flows. Make actions visible in the report header or one native
   disclosure. Confirm loss of an unsaved report before replacing the review.
   The text export retains the scope, model, reference locations, tool text
   and the unverified warning.

**Workspace states**

| Condition | What the developer sees and can do |
| --- | --- |
| Idle / Loading | File selector and “Reading preview…” with a quiet status region and locked inputs. |
| Ready | Preview plus references state, enabled Run, evidence area with a one-line instruction. |
| Reviewing | Stable toolbar, visible source, text timer and busy region. No made-up progress percentage, per-tool progress or cancel button. |
| Unchanged | “No saved changes since HEAD.” Offer Whole file and Refresh. Disable Run. |
| Paused or no files | Show the supplied explanation by the path. Offer Refresh, select another file or reload for a workspace change. |
| Stale snapshot | Preserve the error message and provide Refresh preview. Require a fresh successful preview before retrying the same stale request. |
| Review error | Retain the source, reference passages and available retry. Escape all server text. A failed request has no implied new evidence. |
| Completed | Use “Complete” for the request. Keep the model section “Unverified”. Retain static findings when Ollama is unavailable. A clean Ruff report is scoped to selected rules and input. |

**Narrow workspace**

```text
RepoGuard   demo-project
Overview    Review*    History    Settings
[ src/review.py                        ▾ ]
[Whole file | Git diff*]        [Refresh]
[x] Include references       [Run review]
Code    Findings    References    Evidence
──────────────────────────────────────────
@@ -1,4 +1,4 @@
2   −      if not code.strip():
  2 +      if not source.strip():
[Jump to findings]
Ruff · Tool-detected        [F821 · 2:12]
Undefined name 'source'
Qwen · Unverified
…
```

### 03 · History and reports

```text
RepoGuard    demo-project     Overview   Review    History*  2     Settings
──────────────────────────────────────────────────────────────────────────
History and reports                                      2/20 saved locally
Private excerpts may be visible to anyone using this browser profile.

[Filter path…]        [All scopes ▾]                   [Back to workspace]
─────────────────────────────┬──────────────────────────────────────────────
Today                        │ src/auth.py                  10:05 · Today
› src/auth.py                │ Whole file · qwen2.5-coder:7b
  Whole file       10:05     │ Snapshot differs from the current preview
                             │ [Saved*]  [Compare with current]
Yesterday                    │
  lib/filters.py             │ Ruff · Tool-detected
  Git diff         17:12     │ F821   2:12    Undefined name 'source'
                             │
                             │ Qwen · Unverified
                             │ Check this name against its declaration.
                             │
                             │ [Copy]  [Download .md]      [Delete saved]
─────────────────────────────┴──────────────────────────────────────────────
```

Use 300 px for the report index. At wide widths comparison expands the report
to two labeled columns with a Back to list action. At narrow widths use a
single report with Saved / Current controls and independent scroll positions.
Require matching path and scope, a current report and distinct IDs for comparing.
Preserve the preview digest match message separately. If a developer has saved
a report for a different version, allow reading both and label the difference.
Keep browser-local save consent, deletion confirmation, fallback download,
workspace isolation, cross-tab refresh and the latest-20 policy. Keep the list
when a filter misses and provide Clear filter. If storage fails, allow reviewing
in memory and downloading the current result. Historical reports contain paths
and model text, with optional static text. Never imply that old source or full
reference passages were retained.

### 04 · Settings

```text
RepoGuard    demo-project     Overview   Review    History  2    Settings*
──────────────────────────────────────────────────────────────────────────
Settings
Workspace                      demo-project            Set at server launch
Configured model               qwen2.5-coder:7b        Set by Python
Review scope                   One Python file or its saved changes vs HEAD

Appearance                     [Comfortable* | Compact]     This browser
Code display                   [ ] Wrap long lines          This browser
                               [Reset display preferences]

Local reports                  2 of 20 saved                [Open history]
Privacy                        Reports can quote source. Confirm each save.
──────────────────────────────────────────────────────────────────────────
```

The first three rows describe existing capabilities. Density and code wrap
are proposed browser preferences. Give both explicit defaults, store only
these booleans in a separate versioned preference key, degrade to session
memory on failure and reset independently of reports. Keep references and
active scope in Review. Provide no controls for model downloads, changing
the server root, approving runtime execution or modifying model parameters.
If this screen needs to ship before preferences, title the section
“Workspace details” and show only available information.

## Component inventory

Organize by responsibility. Reuse existing components when one renderer can
serve the live and historical data. New names below describe proposed roles.

| Existing component | Future role and owner |
| --- | --- |
| App.vue | Keep shell, stores, repository refresh, workspace listener and privacy statement. Add WorkspaceNav and one active view. Keep the review mounted across destinations and dispose listeners on app unmount. |
| ReviewToolbar.vue | Keep labeled native file select and pressed Whole file / Git diff controls, refresh and guarded run. Add readable disabled explanations and the references option. Wrap the line of controls as a labeled form. |
| CodePreview.vue | Own SourcePane, SourceGutter and an isolated, tested unified patch reader. Preserve escaped source, indentation, selectable text, tab stops and snapshot reset. Current keyword matching is approximate. Always keep the original text. |
| ProjectReferences.vue | Divide the include control and the preview disclosure. Give the checkbox one owner. Derive passage count, location and text from the current preview. |
| ReviewPanel.vue | Retain phase copy, elapsed time, errors, warnings and results. Extract ReviewStatus, EvidenceReport and ReportActions. Reuse the same report across detail and comparison. Keep copy, browser save and Markdown download reachable. |
| ReviewText.vue | Keep the limited safe text renderer, inline emphasis and fenced blocks. Expose a heading level appropriate to each container. Do not interpret model text as trusted widgets. |
| SavedReviews.vue | Migrate native dialog list, detail, snapshot explanation, comparison, confirmed remove and error region together into HistoryView. Keep the old entry path working until the new view reaches parity. |
| IconSymbols.vue | Retain a small local sprite and named action labels. Mark decorative uses hidden. Replace ambiguous sparkles with Run review text. |
| ReviewArt.vue | Retire only once each ready, loading, unchanged and error state has explicit helpful content. Keep existing art while the current layout is in use. |

Add OverviewView and SettingsView as thin projections of current state.
Keep review data in the existing review store. Keep report history in the
history store. Keep selected saved ID, active source row, expanded passages
and transient notices local to their owning view. Use a small presentation
composable for focus and preference state only when shared. A pure function
can derive report labels and scope from the payload and a separate formatter
can preserve the existing Markdown. No new global store is needed for colors.

### Accessibility and acceptance gates

1. With an inserted name error on a patch containing two hunks, a keyboard user
   reaches Ruff first in the report, activates its location, lands on the right
   new line and returns to the originating finding. Test removed lines, context
   lines, metadata, differing file lengths, no trailing newline and fallback
   navigation. Do not generate a link for a location with missing evidence.
2. Preserve a visible path, pressed scope and reference choice through keyboard,
   touch and pointer use. Provide a skip link to the active review. Dialogs trap
   focus only while modal. Escape returns focus. On a view change focus its
   heading, set document title, then allow natural tab traversal. Explain
   disabled actions with text. Ensure activation by Enter or Space as appropriate.
3. At 320, 390, 768, 820, 1024, 1280 and 1440 px verify the previous flow with
   a 200-character path, 500-column code, long rule text, fenced HTML, wide
   Unicode and duplicate basenames. Test 200% text zoom and 400% browser zoom.
   No hidden keyboard focus, accidental horizontal page scroll, clipped export
   or disclosure controls. Tab into and out of horizontally scrollable code.
4. Check normal text at 4.5 to 1, large text and control states at 3 to 1.
   Test keyboard alone, VoiceOver on Safari, reduced motion, forced colors and
   touch. Read the status once on start and completion. A screen reader can
   identify inserted and removed lines without relying on color or invisible
   generated text. Old and new numbers stay out of copied code.
5. Test the supplied HTTP states with inert fixtures. Include Ruff failure,
   an unavailable HEAD, unavailable model with retained static report,
   no references, blocked storage, changed repository and a stale snapshot.
   A tool-free legacy report can never display Verified. Confirm references
   remain inspectable before a run. Verify HTML-like model replies render as
   text in current and saved views. Check a copied report and downloaded file
   against the original text and status boundaries.
6. Keep Node tests and Vite production build on their existing commands. Use
   trusted checks and the Python-served build for actual browser inspection.
   Add unit cases for pure diff mapping, evidence state and scope comparison.
   Start with a manual browser matrix before adding a browser test dependency.
   Capture comparable screenshots of preview, review, model failure and saved
   comparison using synthetic examples. Record limitations next to results.

## Implementation order

| Priority | Work after design approval | Exit evidence |
| --- | --- | --- |
| P0 · Correctness | Capture trusted baseline. Add read-only projections for the existing Ruff payload and tests for line mapping. Keep raw text and legacy report fallback. | All current tests plus paired fixtures for new, removed, unchanged and out-of-hunk lines pass. No false verified badges or fabricated findings. |
| P0 · Workspace | Introduce scoped tokens, compact navigation, file controls, code pane, references, tool evidence, model section and report actions. Preserve current default file and whole-file mode. | Complete the undefined-name walkthrough on desktop and mobile, including offline-model fallback. Check each existing review phase and export path. |
| P1 · History | Add full history destination, report selection, comparison and storage failure handling. Migrate the existing entry only after parity. | Existing browser records, 20-item limit, compare guard, delete confirmation and cross-tab updates work under keyboard and touch. |
| P1 · Overview and Settings | Add four hash destinations, recent local reviews and configured workspace details. Introduce density and wrap as small local preferences if approved. | Reload and Back work, view changes preserve the latest report, no implicit review or additional source access. |
| P1 · Release check | Remove obsolete empty-state art, duplicate panel CSS and obsolete modal selectors after parity. Inspect actual compiled app at the breakpoints above. | Trusted Python, Ruff, whitespace, frontend tests and production build pass. Verify the packaged dashboard still loads its three assets. Log browser checks separately. |

The first design decision for approval is the default Review workspace with a
60/40 split and dedicated history navigation. Advanced validation states remain
documented until the API can provide them. Phase 4 keeps the current permission,
reference, model and execution boundaries. No new backend work is implied.
