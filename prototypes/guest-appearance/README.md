# Guest appearance prototype

This is an isolated visual exploration based on the guest shell and styles after
PRs #121 (Area grouping) and #122 (compact cards) were merged. It changes no
production guest HTML, CSS, JavaScript, theme, authorization, or layout setting.
The fixture contains sample entities and never calls a service.

The proposal reduces the oversized brand row, keeps the page description
visible on phones, makes the access status easier to scan, and adjusts card
spacing and shape. Area grouping and filled action buttons are already part of
the current guest page and are retained. It keeps Access Pages branding and a
separate guest page. Existing `midnight`, `aurora`, `ember`, `amethyst`, and
`daylight` tokens are inherited from `static/themes.css`.
`layout=standard` and `grouped=false` demonstrate the current noncompact and
ungrouped options.

| View | Current merged default | Proposed appearance |
| --- | --- | --- |
| Desktop, compact + Areas | ![Desktop before](desktop-before.png) | ![Desktop after](desktop-after.png) |
| Mobile, compact + Areas | ![Mobile before](mobile-before.png) | ![Mobile after](mobile-after.png) |

## Home Assistant appearance study

The separate `home_assistant` fixture is based on Home Assistant's
[default 2026 Overview](https://www.home-assistant.io/blog/2026/02/04/release-20262/)
and its [tile-card guidance](https://contributors.home-assistant.io/design/dashboards/tile-card/).
It previews a smaller header, icon-led entity tiles, solid neutral surfaces,
state-aware icon color, and light and dark modes. Filled, labeled guest action
buttons remain prominent for clarity. This is a static mockup; it does not add
an App theme option or change production guest markup or styles.

| Device | Light | Dark |
| --- | --- | --- |
| Desktop | ![Home Assistant light desktop](home-assistant-light-desktop.png) | ![Home Assistant dark desktop](home-assistant-dark-desktop.png) |
| Mobile | ![Home Assistant light mobile](home-assistant-light-mobile.png) | ![Home Assistant dark mobile](home-assistant-dark-mobile.png) |

Open `prototype.html?variant=before` or `prototype.html?variant=after` locally.
Add `layout=standard`, `grouped=false`, `theme=daylight`, or
`theme=home_assistant` to inspect other options. To recapture the images with the system Chrome and the repository's
browser test dependency, run `node prototypes/guest-appearance/capture.cjs`.

This is for visual review only. Before any production change, test the real
guest flow in both modes, all five themes, both layouts, grouped and ungrouped
pages, longer labels, unavailable entities, touch target size, and WCAG contrast
on desktop and mobile.
