# Design system

Code source of truth: `mobile/src/theme/colors.js` and `mobile/src/theme/fonts.js`. Machine-readable copy: [design-tokens.json](design-tokens.json).

## Principles

- **Quiet chrome, content carries the color.** Surfaces, borders and text stay neutral. Blue marks the primary action and selection. Green and red mean profit and loss, nothing else.
- **One accent.** Use blue `accent` for links, focus, and selected labels. Use `buttonPrimary` for solid blue controls with `onAccent` text.
- **Flat cards.** A card is a filled surface with a hairline border. Depth comes from surface steps, not shadows.
- **Sentence case labels, Title Case titles.** Card and screen titles are Title Case ("Top Holdings", "Asset Allocation"). Small labels are sentence case.
- **No emoji as icons.** Use Iconsax line icons (Bold variant for the active state).
- **Numbers are rupees in Indian format** (`₹1,10,892.39`). Big headline values drop the paise (`₹1,12,871`). Compact grids use short form (`₹1.12 L`, `₹11.8K`).
- **Loss and profit** show a sign (`+₹854.60`, `-₹1,625.93`), a color (`profit` green, `loss` red) and `neutral` grey at zero.

## Color

Two palettes (`dark`, `light`) share the same names. Always read `COLORS.x` inside `themedStyles`, never a literal hex.

| Role | Token | Dark | Light |
|---|---|---|---|
| Page | `background` | `#111213` | `#F6F5F2` |
| Card | `cardBg` | `#18191B` | `#FFFFFF` |
| Raised / chip | `surface` | `#1F2023` | `#F1F0EC` |
| Raised stronger | `surfaceLight` | `#2A2B2F` | `#E7E5DF` |
| Accent | `accent` | `#879DFF` | `#1E41DB` |
| Solid button | `buttonPrimary` / `buttonDanger` | `#465FE2` / `#BD2737` | `#1E41DB` / `#B91C1C` |
| Text | `textPrimary` / `textSecondary` / `textMuted` | `#F3F2EF` / `#A5A39D` / `#9A9690` | `#161615` / `#5C5A55` / `#64615B` |
| Profit / loss / warning | `profit` / `loss` / `warning` | `#22C55E` / `#F87171` / `#F59E0B` | `#137535` / `#B91C1C` / `#92400E` |
| Border | `border` | `#2A2B2F` | `#E7E5DF` |
| Input outline | `inputBorder` | `#777670` | `#85827A` |
| Divider | `divider` | white 6% | black 7% |

The palette has primary, secondary, and muted text roles. Keep readable text at 4.5:1 against its surface and input outlines at 3:1. Use `inputBorder` for interactive outlines and `border` for decorative separators.

**Charts.** One accent for the main series. When a chart must tell parts apart (donut), use `chartCategories` in order. Each color means one holding.

## Typography

**Inter** is the UI font. The selected weight maps to a bundled font asset. The table lists the shared styles used by the web and native app.

| Token | Size / line height / weight | Use |
|---|---|---|
| `screenTitle` | 20 / 26 / 600 | Screen headers |
| `sectionTitle`, `cardTitle` | 16 / 22 / 600 | Section and card headings |
| `rowTitle`, `tab` | 14 / 20 / 500 | Row names and in-screen tabs |
| `body` | 14 / 20 / 400 | Body text |
| `secondary` | 13 / 18 / 400 | Supporting text |
| `secondaryMedium`, `inputLabel` | 13 / 18 / 500 | Emphasized labels |
| `caption`, `infoTitle` | 12 / 18 / 400 | Metadata and column labels |
| `captionMedium` | 12 / 18 / 500 | Emphasized metadata |
| `smallValue`, `plPercent` | 13 / 18 / 500 | Supporting values and percentages |
| `listAmount` | 15 / 20 / 600 | Main value in a list row |
| `portfolioValue` | 28 / 34 / 600 | Main balance |
| `stockPrice` | 20 / 26 / 600 | Stock price |
| `button` | 14 / 20 / 600 | Button label |
| `inputText` | 16 / 22 / 400 | Editable text |
| `navLabel` | 12 / 16 / 500 | Bottom navigation label |

Use `AppText` and `AppTextInput` with a `variant` or a style built from `TYPE`. Leave the variant off when text needs to inherit from a parent. Android follows the device text setting by default. In **Profile → Text size**, Compact uses the standard app size. Use `useAppWindowDimensions()` for layout breakpoints that depend on text scale.

Keep full financial values visible. A holdings row keeps the name and amount together when they fit and puts the amount on an additional line when needed. Preserve readable text and usable controls at larger text sizes.

## Spacing

4px grid. Use `SPACING`: `xs 4`, `sm 8`, `md 12`, `lg 16`, `xl 20`, `xxl 24`, `xxxl 32`, `huge 48`.

- A 2px nudge is allowed inside small controls. Anything else is a multiple of 4.
- Space inside a group is smaller than space between groups.
- Page side padding: 16. Card padding: 20 (grid cells: 12). Row padding: 12.
- Bottom of every scrolling screen: `<TabBarSpacer />` so the last item clears the floating tab bar.

## Radius

`RADIUS`: `sm 6`, `md 10`, `lg 12`, `xl 16`, `xxl 20`, `full`. Cards use `xl` (16). Controls and inputs `md` (10). Company logos 8. Round buttons and avatars are circles. Inner radius is never bigger than the outer one minus the padding.

## Icons

Iconsax (`iconsax-react-native`). 18px default, 24px in the tab bar. Linear when idle, Bold when active. Color follows its text role. Never give an icon its own color.

Package naming differs from the Iconsax website. Tab icons in use: `Home2`, `Chart1` (idle) and `Chart21` (active) for Invest, `Profile2User`, `Wallet3`.

## Images

- **Company logos:** `CompanyLogo`, 40px, 8 radius, transparent background and no border, in both themes. Falls back to the first letter.
- **Member avatars:** the 14 PNG files in `mobile/assets/avatar` (`avatar-1.png` to `avatar-14.png`). Shown as a plain image: no background, border or rounding. A new member gets a random unused one.

## Motion

- Press: scale to 97% and opacity 85% (`PressCard`).
- Screens slide in from the right and slide out on back.
- Toast springs in from the top.
- No looping or decorative animation. Nothing animates width or height.

## Navigation

- Bottom bar, floating, 5 tabs: **Home, Stocks, News, Members, Dividend**.
- Profile is not a tab. It opens from the round avatar at the top right of every header.
- Every detail screen has a back arrow in its header.
- On the web, the page the user is on survives a browser reload. It resets to Home after logout.

## Responsive and platform

- Works at phone width first (360 to 430) and stretches on a browser.
- Web: no focus outline on inputs (the container shows focus). Stack swipe-back is off on the web because it blocks touch scrolling. Horizontal chart drags select a snapshot. Vertical swipes scroll the page.
- Never rely on hover. Every action is a tap.

## Do not

- Keep content surfaces flat and free of gradients, glows, blur and emoji. The existing floating navigation uses a translucent material.
- Do not use another font or a size outside the tokens.
- Do not write a color literal (except the avatar background and the toast pill).
- Do not add a second accent color.
- Do not copy a component to change one value. Add a prop to the shared one.
