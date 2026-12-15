# Button

One button family for every action on the board; one `primary` per screen region.

- `variant="primary"` (yellow `accent` fill, deep-plum `on-accent` text, 800 weight): the single thing the region is for — **Create task** on Pipeline, **Save** in the drawer, **Send to client** in StatusPop. Never two primaries side by side.
- `default`: secondary actions (Open Drive, Download Excel, Copy card). Download Excel is `default` everywhere — no more green in Hours and blue on Client door.
- `ghost`: icon-only chrome (notices bell, overflow `⋯`).
- `danger`: Delete. Lives in an overflow menu, never next to Mark Closed.
- Capsules: height 32px, `radius-pill`, 13px/600. Verb first, Title Case kept as the board already uses (“Create task”, “Open Drive”).
