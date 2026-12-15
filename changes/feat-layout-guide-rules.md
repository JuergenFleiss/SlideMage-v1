kind: new
reason: direct request: slides laid out by the assistant often had poor spacing; the user asked for layout rules the assistant follows

The assistant's layout guide (`read_guide("layout")`, `_LAYOUT` in ai/guides.py) grows from a list of helpers
into rules for amount, structure and space: 20-40 words a slide, groups before spacing, gaps between groups at
least twice those inside one, no typed lengths for spacing (data and overlay coordinates and one shared box
height excepted), \bigskip between groups and after a displayed equation, \vfill only once and only before a
takeaway (never before \source, where it is kept), the takeaway in a titled block, at most two or three text
sizes, figure text as large as body text, multi-panel tikz figures sized from the free area, labels off the
data, and one render check. Sources: the beamer user guide's presentation guidelines, Butterick, Williams,
Mayer, Tufte. The \vfill and gap behavior was measured by compiling in standardframe; the rules were tried on
slides of a real deck with the assistant and revised. Tests: tests/test_agent_tools.py (unchanged, passing).

NEW: The assistant lays out slides more cleanly.
- When the assistant writes or rearranges a slide, it groups related points, keeps spacing consistent, leaves the free space in one place and keeps text in figures readable.
