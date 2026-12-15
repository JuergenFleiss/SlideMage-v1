# SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
# SPDX-License-Identifier: GPL-3.0-or-later
"""Short guides the agent can load on demand with read_guide (2026-10-10, UI redesign step
10a). Condensed from README.md and docs/SlideMageCommands.md; the frame skeletons come from
slide_add, so they are the ones the Add slide sheet writes. A guide is kept short on purpose:
it costs context every time it is read, and the slides of the project (find_files, search,
read_file) are the better examples for anything not covered here."""
from __future__ import annotations

from collections.abc import Callable

from .. import slide_add
from . import translation_style
from .image_instructions import IMAGE_DESCRIPTION_RULES
from ..project import ProjectContext

_SLIDES = """\
Slides, files and decks.
- A slide is slides/<id>-<LANG>-<Slug>-current.tex: a 3-character permanent id (never changes),
  the language (EN, DE or mult) and a hyphenated slug. The live content is the -current.tex file.
- slides/<id>-<LANG>-<Slug>-v1-0-0.tex files are frozen older versions: read-only records. SlideMage's
  Save asks "major/minor/patch/overwrite" and freezes the outgoing content itself. Never edit them.
- The first lines of a slide file are a comment block ("%% Included in decks: ...") that SlideMage
  maintains, and a tracked slide has a \\setSlideVersion{X-Y-Z} line. Both are protected: edits that
  touch them are refused.
- A slide file holds one frame (a begin/end of a frame environment), plus optional comments above it.
  Indent with tabs, like the existing slides.
- Decks are decks/<name>.tex. A deck calls slides: \\slide{id-slug} (follows -current.tex),
  \\slideversion{id-slug}{1-0-0} (pinned), \\conditionalslide{id-slug}[versions] (only in some deck
  versions), \\slidestep{id-slug}[versions]{steps} (only some reveal steps), \\omitslide{...} (left out of
  student versions). Sections are \\section{Title}. Do not hand-edit these calls unless asked;
  create_slide (full draft) or add_slide (skeleton) puts the call into the deck.
- Deck versions: instructor (everything), during-course, after-course (student versions).
- Find a slide with list_slides or search; read it before changing it. Use modify_slide with ordered
  edits (old/new, each old matches once) or full text, plus expected text if read: one call checks,
  writes and shows the preview, using the linked partner in the edited EN/DE language."""

_REVEALS = """\
Reveal steps (overlays) and deck versions.
- Plain beamer overlays work inside a slide: \\pause, \\only<2>{...}, \\uncover<3->{...},
  \\textcolor<2>{...}{...}, \\item<2->. The instructor deck shows every step; the student decks
  show what \\slidestep / \\conditionalslide in the deck select.
- \\deckitem<3-> is an item revealed in the instructor deck and a plain \\item in the student decks.
- \\slidestep{id-slug}[instructor]{1,2} in a deck typesets only those overlay steps of the slide
  in that deck version; the slide file itself stays plain. Steps are a beamer overlay list without the
  angle brackets ("1,2", "3", "2-", "1-2,4").
- \\SMFinalStateForStudents right before a frame makes every student version show only the frame's
  last overlay page.
- An absolute overlay (\\vbox to 0pt{...}, tikz) placed after a \\pause is invisible on earlier steps
  unless \\onslide<1->\\relax comes right before it.
- Overlay blocks may be edited, but they hold measured page coordinates (annotation arrows, labels, boxes
  on a screenshot): change coordinates only when asked, then check the result with render_preview."""

_CITATIONS = """\
Citations and the bibliography.
- References live in SlideMage.bib at the project root, kept sorted by key. Keys are the first
  author's lowercase surname plus the year, with a letter if taken: markowitz1952, smith2024b.
- Cite in a slide with \\fullcite{key} (the full reference as a footnote line; the usual choice),
  \\textcite{key} (Author (year) in running text) or \\parencite{key} ((Author, year)).
- A deck that shows references has \\SMUseBibliography in its preamble; the format is the template's.
- Add an entry with add_bib_entry (types: article, book, online, report), then cite its key.
  Do not invent entries: only add what the user gave you or what a source they named states.
- \\source{Source: ...} in a frame sets a "Source:" line at the bottom for anything that is not a citation."""

_NOTES_IMAGES = """\
Images, notes and text helpers.
- Images are files in media/, named <type>-<slug>.<ext> (chart-, photo-, screenshot-, midjourney-).
  \\includegraphics[height=0.64\\textheight]{media/chart-x.png} inside a frame. You cannot see or edit
  image files; ask the user to put one there. Descriptions for screen readers (alt text) are
  managed on SlideMage's Images page, not in the slide source.
- \\cornerfigure[height=5cm, border]{media/x.png} puts an image in a corner as an overlay;
  \\begin{besidefigure}[height=5cm]{media/x.png} text \\end{besidefigure} puts text beside it;
  \\fitfigure{media/x.png} scales an image to the room left in the frame.
- QR codes (a link, email, contact, calendar event, map location): make_qr_code makes the file and gives
  \\SMQRCode[0.60\\textheight]{media/qr-x.pdf}{caption}[link], no caption by default; [link] makes the code a
  link to what it encodes (a click opens it) -- keep it right after the caption; corner="se" (ne, sw, nw) puts it
  in \\cornerfigure, a corner of the content area. Several codes on a slide each get a caption
  ('QR 1') the text refers to. Keep at least the recommended height; a code may get a slide of its own.
- Speaker notes: \\note{...} anywhere inside the frame body. Invisible in every normal compile.
- Code in running text: \\SMCode{text}; a command name: \\SMCmd{slide}; a source file as a code
  panel: \\SMCodeFile{snippets/<id>-1.tex}.
- Escape LaTeX specials in text: \\& \\% \\_ \\# \\$. Euro: \\EUR. Do not invent macro names: use
  standard LaTeX, beamer, or macros that appear in the project's slides (search for them)."""

# Sources of the layout rules (2026-12-15): the beamer user guide's "Guidelines for Creating Presentations"
# (Tantau: 20-40 words a frame, two list levels, no shrinking to fit, figure text as large as body text);
# Butterick, Practical Typography (line length, one text size throughout, no centered text); Williams, The
# Non-Designer's Design Book (proximity, alignment); Mayer's multimedia principles (labels next to what they
# name, the point signaled); Tufte (small multiples share axes, direct labels); Anthropic's pptx skill (one gap
# scale, one render check). The \vfill and gap behavior was measured by compiling in standardframe
# (docs/plans/layout-guide.md, not in the repository).
_LAYOUT = """\
Layout: helpers first, then the rules for space. Prefer these to hand-measured shifts.

Helpers
- Content is top-aligned automatically; [c] centers a frame.
- Two columns go inside standardframe: \\begin{columns}[t,onlytextwidth] with column{0.48\\linewidth} x2. Do not
  combine columns with \\pause reveals next to a bulky image; use an overlay or a minipage.
- Tables: \\begin{SMTable}[gap=12pt]{lcc} with \\toprule \\midrule \\bottomrule.
- Blocks: block, exampleblock, alertblock, definitionblock, infoblock, referenceblock.
- A stacked fraction in a list: use \\tallitem instead of \\item on that line and the next.
- \\shrinklists{1|2|3} makes lists one to three sizes smaller; \\small or \\footnotesize shrink text. These are for
  secondary text only (a caption, a label, the cells of a dense comparison table), never to make body text fit
  (rule 7).
- Text beside a figure in columns: \\begin{columns}[c,onlytextwidth] centers both columns vertically; do not
  spread the text with \\itemsep or shift it with \\hspace.

Amount
- 20 to 40 words on a slide, about 80 at most (the title, the \\source line and short labels in a figure or
  diagram of up to about four words each not counted). More than that: cut words or split the slide.
- A line holds at most about 90 characters; a bullet longer than one line gets shorter first.
- Lists have at most two levels.

Space: decide the structure before the spacing
1. Find the groups first. Most slides have two or three: a claim, its evidence, a takeaway. Points of one group
   go in one list (a pair of contrasts becomes a sublist under the point they explain); a new group starts a new
   list, block or column. Five equal bullets are a structure missing, not a spacing problem. A line that
   explains a point stays under it as a sublist, even a sublist of one item; never promote it to a bullet of its
   own, which makes it look like a separate claim.
2. Gaps show the groups: the gap between groups is at least twice the gap inside one. A heading or label sits
   closer to what it names than to anything else.
3. Never type lengths for spacing. No \\vspace{..}, \\\\[..], \\hspace{..}, \\setlength{\\itemsep}{..} or empty lines;
   the theme already spaces lists, blocks and paragraphs. Between groups use \\bigskip (\\vfill only as rule 4
   says); \\medskip only for a smaller step. One slide uses the same gap between all its groups. A displayed
   equation that the rest of the slide refers to is a group of its own: \\bigskip after it too (without it, it
   sits half as far from the next list as the groups do from each other and looks like part of the first group).
   Typed values are fine where they are data or measured positions, not spacing: coordinates of data in a plot,
   overlay coordinates at page positions, and one fixed height shared by boxes that must be equally tall side by
   side (the same \\begin{minipage}[t][<height>][t] in every column). A gap that looks wrong in the theme itself
   (too much space below an equation, at the top of a block) is not fixed with a negative \\vspace on the slide:
   leave it and tell the user it looks like a theme issue.
4. Free space has one place, and most slides keep it at the bottom: everything at the top, \\bigskip between the
   groups, the free space below. A short slide whose content fills less than about half the free height and has
   no takeaway is centered instead: \\begin{standardframe}[c]{...} splits the free space evenly above and below
   (the \\source line stays at the bottom). Use \\vfill only to move a takeaway (rule 5) to the bottom of a slide
   that is more than a third empty: one \\vfill, directly before the takeaway, never two. Groups of equal weight
   (two points, claim and evidence) are not spread apart with \\vfill: that leaves holes and a group floating in
   the middle. Never put \\vfill before \\source or \\note: it is kept there and splits the free space.
5. Make the point visible: the sentence the slide exists for goes in its own element, not as one more bullet: a
   block with a short title (\\begin{alertblock}{One parameter, not two effects}; never an empty title, which
   draws an empty bar) or a bold line after the \\vfill. A title that states the claim ("X is two poles of one
   parameter") is better than one that names the topic ("X").
6. Shared edges: columns start on the same top line ([t]); text and figures share left edges; never center body
   text, only equations, figures and titles.
7. Text sizes: two or three per slide at most, and the same ones on every slide of the deck. Body text is not
   shrunk to make it fit (no \\small for a whole slide): cut words or split the slide. \\small is for secondary
   text (see Helpers); nothing below \\footnotesize.

Figures and tikz
- Text in a figure is as large as the slide's text: titles and labels at body size, tick numbers \\small at
  least, never \\tiny or \\scriptsize. If the figure gets crowded at that size, use fewer ticks, fewer or shorter
  labels (a panel title fits its panel's width), not smaller text and never a flatter plot: larger text does not
  justify shrinking the data area.
- Size an image by width (width=\\linewidth in a column, or a fraction of \\textwidth), never by height and width
  together; let it use the free height rather than leaving an empty band below it.
- In a tikz figure with several panels, derive every position from a few values set once at the top (panel
  width, panel height, column gap, row gap). Work them out from the free area, in this order: the free height
  and width of the slide (below the title, above the \\source line), minus the text the figure needs, then
  divided among the panels. The figure fills the free width and height; never place panels at hand-typed
  coordinates (the data inside a panel keeps its own coordinates). Row gap at least twice the gap between a
  panel's title and its plot.
- Panels that are compared (small multiples) share the same axes, scales and ticks, so they can be read against
  each other; label the data directly rather than through a legend, and keep gridlines faint.
- Labels never overlap data: put annotations (medians, values) above the tallest mark or outside the plot area,
  next to what they name, and units on the axis itself, not in a legend.

Check
- A full frame overflows into the footer: the lint and render_preview show it.
- After a layout change, look at render_preview once against the amount, rules 2, 4 and 6 and the figure rules:
  groups readable, free space in one place, edges aligned, figure text readable, no label on data. Fix what is
  wrong, render once more, stop."""


def _translation(ctx: ProjectContext) -> str:
    informal = translation_style.address(ctx) == "informal"
    lines = ["Translating slides.",
             f"- Address the audience {'informally' if informal else 'formally'} in every language "
             f"(German: {translation_style.de_address(ctx)})."]
    if glossary := translation_style.glossary(ctx).strip():
        lines += [f"- Use the terms of the project's glossary ({translation_style.GLOSSARY_PATH}):", glossary]
    return "\n".join(lines)


def _frames(ctx: ProjectContext) -> str:
    lines = ["For free-form creation, draft one full frame body and call create_slide once with the open deck name. "
             "It checks, inserts, renders and shows it. add_slide stays for skeletons/translations in place. Frame skeletons:"]
    for frame in slide_add.FRAMES:
        body = slide_add.frame_body(ctx, frame, "Title").replace("\r\n", "\n").strip()
        if frame == slide_add.STANDARD_FRAME:
            lines.append("standardframe: the default content slide, with a title and bullets (columns, tables, blocks inside).")
        lines.append(f"\n{frame}:\n{body}")
    lines.append(
        "\nUse \\source{...} in figureframe/sideimageframe/standardframe for the Source line. highlightframe "
        "is a standardframe with a different title bar for slides the presenter must notice. sectionframe "
        "opens a part (add \\section{...} before its call in the deck). Pass [c] to center a frame vertically.")
    return "\n".join(lines)


GUIDES: dict[str, tuple[str, str | Callable[[ProjectContext], str]]] = {
    "slides": ("file names, versions, protected parts, deck calls", _SLIDES),
    "frames": ("the frame types and their LaTeX skeletons", _frames),     # built on demand
    "layout": ("columns, tables, blocks, figures, spacing", _LAYOUT),
    "reveals": ("\\pause, \\only, \\slidestep, deck versions", _REVEALS),
    "citations": ("SlideMage.bib, \\fullcite, \\textcite", _CITATIONS),
    "translation": ("the form of address and the glossary for translations", _translation),
    "images_and_text": ("images, notes, code and text helpers, escaping", _NOTES_IMAGES + "\n" + IMAGE_DESCRIPTION_RULES),
}
TOPICS = tuple(GUIDES)


def topic_overview() -> str:
    return "; ".join(f"{topic} ({about})" for topic, (about, _text) in GUIDES.items())


def guide(ctx: ProjectContext, topic: str) -> str:
    text = GUIDES[topic][1]
    return text(ctx) if callable(text) else text
