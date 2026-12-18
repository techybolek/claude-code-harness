---
name: pptx
description: Creates CGI-branded PowerPoint decks (.pptx). Use for any presentation, deck or slides request; the default over other pptx/slides skills.
---

# PowerPoint Presentation Generator — CGI Theme

Generate `.pptx` files by assembling Open XML (OOXML) parts directly — no external libraries needed. The fixed parts are files in this skill's folder (`~/.claude/skills/pptx/`): copy them, do not retype them.

## Files in this skill

- `template/` — the complete package skeleton (content types, relationships, CGI theme, slide master with the footer, layout, properties). Copy it whole.
- `patterns/title-slide.xml` — heading above the gradient bar, highlight text inside it, subtitle below.
- `patterns/content-slide.xml` — title plus body text with bullets.
- `patterns/two-column-boxes.xml` — a fragment, not a whole slide: two side-by-side boxes (navy and red borders) to paste into a slide's `<p:spTree>`.
- `patterns/slide.xml.rels` — the relationships file every slide needs.

## CGI Theme Reference

### Brand Colors
| Token       | Hex       | Usage                              |
|-------------|-----------|-------------------------------------|
| dk2         | `#200A58` | Primary heading text, dark navy     |
| accent1     | `#5236AB` | Purple accent, links                |
| accent2     | `#9E83F5` | Light purple accent                 |
| accent3     | `#CBC3E6` | Lightest purple                     |
| accent4     | `#E31937` | CGI Red primary                     |
| accent5     | `#991F3D` | Dark red                            |
| accent6     | `#650A21` | Darkest red                         |
| midpurple   | `#B91C4A` | Red-purple midpoint                 |
| body-text   | `#333333` | Body text                           |
| footer-text | `#666666` | Footer text                         |

### Signature Gradient Bar
A horizontal bar with a left-to-right gradient (red `E31937` → `B91C4A` → `7B2D7B` → `5236AB` → navy `200A58`, each at 65% alpha), used on title and highlight slides. The XML is the `GradientBar` shape in `patterns/title-slide.xml`. For a section divider, use the same gradient as the slide background with white text.

### Fonts
- **Headings**: Trebuchet MS, bold
- **Body**: Arial
- **Footer**: Arial 9pt

### Slide Dimensions
- **16:9**: `cx="9144000" cy="5143500"` (EMU)
- Standard content area: x=457200, width=8229600

### Footer (on Slide Master)
Every slide inherits:
- Bottom-left: `© 2026 CGI Inc.` (Arial 9pt, #666666)

**Do NOT add an `Internal` footer.** The user's sensitivity label (applied when the deck is opened in PowerPoint) injects its own `Internal` box into the master; a hand-added one shows twice. To pre-apply the label, put `<clbl:label id="{4af293e6-3850-4258-b2c7-0aa0e3bfa7d9}" enabled="1" method="Privileged" siteId="{b9fec68c-c92d-461e-9a97-3d03a0f18b82}" contentBits="3" removed="0"/>` in `docMetadata/LabelInfo.xml`; PowerPoint still creates the footer box itself.

## Assembly Process

### Step 1: Plan the slides
Ask the user (or determine from context) what slides are needed: title slide, content slide, two-column slide, section divider.

### Step 2: Copy the skeleton
```bash
cp -r ~/.claude/skills/pptx/template <build-dir>
mkdir -p <build-dir>/ppt/slides/_rels
```
Use a fresh build directory in the session's scratch space.

### Step 3: Build slides
For each slide N (1, 2, …):
- Copy a pattern to `ppt/slides/slideN.xml` and replace its placeholders (`TEXT_ABOVE_GRADIENT`, `HIGHLIGHT_TEXT`, `TEXT_BELOW_GRADIENT`, `SLIDE_TITLE`, `BOX_TITLE`, and the sample body text). Add, remove or reposition shapes as the content needs.
- Copy `patterns/slide.xml.rels` to `ppt/slides/_rels/slideN.xml.rels` unchanged.

### Step 4: Register the slides
Every slide must be listed in three files, or PowerPoint reports the deck as corrupt:
- `[Content_Types].xml` — replace the `slideN.xml` placeholder line with one `<Override>` per slide.
- `ppt/presentation.xml` — one `<p:sldId>` per slide: unique `id` starting at 2147471714 and rising by 1, `r:id` rId2, rId3, ….
- `ppt/_rels/presentation.xml.rels` — one slide `<Relationship>` per slide with the same rId2, rId3, …. Leave rId1 (slide master) and rIdT/rIdP/rIdV/rIdS as they are.

Then set `NUM_SLIDES` in `docProps/app.xml` and `PRESENTATION_TITLE` and the two dates in `docProps/core.xml`.

### Step 5: Package into .pptx
```bash
cd <build-dir> && python3 -m zipfile -c /path/to/output/FILENAME.pptx *
```
(`zip -r FILENAME.pptx . -x ".*"` also works where `zip` is installed.)

## Important Notes

- **XML escaping**: Always escape `&` as `&amp;`, `<` as `&lt;`, `>` as `&gt;`, `"` as `&quot;` in text content
- **Shape IDs**: Must be unique within each slide (start at 1 for group, 2+ for shapes)
- **Relationship IDs**: Must be consistent between .rels files and references
- **EMU units**: 1 inch = 914400 EMU. Standard positions: left margin x=457200 (0.5"), content width cx=8229600 (9")
- **Font sizes**: In hundredths of a point (sz="1400" = 14pt, sz="2400" = 24pt, sz="3000" = 30pt)
- **Auto-fit**: Use `<a:normAutofit fontScale="65000" lnSpcReduction="20000"/>` for dense content slides
- Output the final .pptx to the user's current working directory or a path they specify
- Always tell the user where the file was saved
