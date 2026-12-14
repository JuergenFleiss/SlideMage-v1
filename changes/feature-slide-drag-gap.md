kind: new
reason: direct request: dragging a slide in the slide list almost always dropped it onto a slide; the slides should move apart where it will land

SlideTree (ui/workspace/slide_tree.py) works out the drop place itself: a slide's upper half is above it, its lower
half below it (Qt's own test gave only 8 px at each edge of a 44 px row). While slides are dragged, the row next to
that place is DROP_GAP taller and paints a dashed slot there; Qt's drop indicator is off. A section heading still
takes the drop into the section, and a dragged section still takes the other section's place. The drop positions
ON_ITEM, ABOVE_ITEM and BELOW_ITEM now live in slide_tree.py. The drag picture is the picked-up row on the surface color
(SlideTree.drag_picture): Qt's own was transparent, which Wayland showed as a black box.

NEW: The slide list makes room where a dragged slide will land.
- While you drag slides in the left column, the slides move apart and a highlighted gap shows where they will go.
- The slide you drag shows as itself, not as a black box.
- Drop in the upper half of a slide to put the dragged slides above it, in the lower half to put them below it.
