# Independent source review — UI motion

Scope: reviewed staged presentation assets and documentation candidates only. No repository file, historical evidence, business code, database, branch or commit was changed by this reviewer. The untracked startup-guide Word document was not opened or edited. This is a source and deterministic mock review; real browser, HTTP/SQL, media, final selector and cleanup observations belong to the fresh verification evidence.

## Frozen sources

Both apps package byte-identical common assets:

| File | SHA-256 |
| --- | --- |
| `static/css/app.css` | `cd71aae9c33426b65c29454f13632964bbaa39d1b1d67935df29ef31ecbe18b8` |
| `static/js/motion.js` | `80d478262e876daaaaf5a8166d240275c5c66fca71f8a1cf756aa2f1ae58d367` |
| `static/js/app.js` | `8314bb3edfa92019dab7467a6e4d5df0c3e395342c68c953877b8e8a9609ee3e` |
| `static/js/theme.js` | `63ad8a7650d5493103a13a7b9d321d401b2042359d1a9ef2f7ef6946b7ae4298` |

## Results and boundaries

- `audit_source_scope.py` / `audit-source-scope.json`: 9 checks passed against immutable `db87f1edb56962867868a72f650dcd4f7c6c2fa5`. The original business form/image IIFE, synchronous theme bootstrap and original static CSS are preserved prefixes after explicit CRLF→LF normalization; physical asset hashes above use unmodified file bytes. The four common runtime assets match across apps. A bounded scan found no fetch, XHR, sendBeacon, FormData or requestSubmit primitive in motion.js. This scan is not a proof about arbitrary dynamic behavior.
- `audit_theme_vm.cjs` / `audit-theme-vm.json`: 9 deterministic cases passed using the actual app.js click listener plus motion.js. It counts localStorage commits and verifies aria/label values. Two rapid clicks restore light and three end dark; late platform callbacks do not double-apply; startViewTransition throwing before/after update, missing API, ready/finished rejection, dynamic reduce and stale completion retain exactly one real theme commit per click. These are API mocks, not a browser-compatibility certification.
- Source review found no new form request/serialization hook in motion.js. Only native summary clicks are conditionally prevented for an optional visual close. No animation completion invokes a business submit. Button label copies use CSS generated content with an empty accessibility alternative; the original text DOM and original aria-label stay intact.
- Entry is opt-in and static-visible by default. Screen-external objects are not hidden. Error-summary/focused regions skip reveal, focus cancels the relevant intro, and temporary classes are cleared. Dynamic reduce stops owned visuals and never replays page entry on re-enable.
- Native details retain native fallback, record actual inert support once, move focus before animated close, restore inert and use generations to reject stale finishes. App/theme enhancement failure leaves normal forms and page content usable.

## Findings corrected before freeze

| Finding | Final treatment |
| --- | --- |
| Calm initially kept the full press distance and parallax transition time | Press 1px→0.5px; parallax 300ms→150ms and ±6px→±3px |
| Calm initially kept image scale 1.02 | Token is 1.02 full / 1.01 calm |
| Changing label color before the yellow wipe arrived could reduce interim contrast | Yellow fill and black visual label share one clipped pseudo layer; original DOM text is unchanged |
| A single forced black inset focus ring could be lost on the pre-wipe dark button | Original foreground focus ring retained; revealed layer has a second contrasting inner ring |
| Mirroring summary text could misalign its native caret/label | Summary excluded from label mirrors; native immediate hover feedback retained; panel and arrow still animate |
| Restoring `inert` on an unsupported element could create a misleading expando | Support recorded once; restoration only performed where supported |
| Independent row decoration could conflict with mobile column labels/row numbering | Empty aria-hidden span in first cell; existing td::before/after are preserved |
| Reusing old uncoordinated entry could double-animate page titles | New coordinator disables old page-head/notice/details entrance and owns the authored sequence |

## Intentional decisions

- User-requested calm halves time/distance while retaining entrance; fixed 38ms/100ms cadence and the explicit second-line 140ms offset are preserved. This follows the user over the skill default that omits calm entrance. The 45ms token is reserved and unused.
- Full reveal masks still reach the entire target; the busy cycle keeps a full texture tile period. No half-mask remains over content.
- No IntersectionObserver or scroll-triggered hide/reveal. This matches the skill's static below-fold rule and prevents content waiting on a script.
- Cross-page view transitions remain disabled; the optional root snapshot is reserved for actual theme switching.
- A stable 6px table edge allowance is layout styling at first paint, not a hover-time layout animation; actual overflow and focus behavior must be checked in browsers at requested widths.

## Documentation candidate scope

`docs-candidate/docs/UI设计规范.md` replaces only the existing `## 动效` section. The prefix before that section and suffix beginning with `## 响应式与可访问性` are byte-identical. `docs-candidate/README.md` adds only one motion-enhancement paragraph and leaves the previous UI redesign paragraph and all other original bytes intact. See `doc-candidate-report.json` for before/candidate hashes. Neither document claims browser or business acceptance merely from its implementation tables.

Pending reviewer boundary: inspect actual after frames for button/focus, row trace, theme and native confirmation; verify no-JS/reduce and three widths from the real run. Do not describe this source review as all-P0 or real-device certification.
