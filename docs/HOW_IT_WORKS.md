# How it works

Rastrokizer never runs *Create Layers* on the group, because that is the command that produces the doubled, clipped stroke. It builds the stroke layer from commands that are exact on a group instead.

1. Duplicate the group, clear the copy's style (which also resets the copy to 100 % opacity and fill, so the merged silhouette is the true full-alpha content), and merge it into one pixel layer: the children exactly as drawn.
2. *Copy Layer Style* and *Paste Layer Style* onto that layer, then rasterize: the children plus the stroke exactly as Photoshop renders them. Photoshop's own copy is used because a stroke rebuilt from a read-back descriptor loses the half pixel of a fractional size.
3. Rasterize a *Color Overlay* in the stroke's color over that: solid stroke color on the stroked silhouette. For a Pass Through or Normal group at 100 % opacity and fill, that solid disc is exact, because the opaque content covers it just as Photoshop's own Outer Stroke sits under the layer. For any other mode, or opacity or fill at 75 % or below, the disc would show through the content, so the content's own alpha is subtracted and only the ring is kept. At 0 % fill in a Pass Through or Normal group, the shape is already hollow and is kept as it is. Between 75 % and 100 % the disc stays, and tints the content slightly.
4. Place it directly below the group, give it the stroke's own blend mode, and remove the group's stroke non-destructively: a write that replaces the group's style with one that holds only a stroke marked as absent.

## Why the removal is non-destructive

Step 4 does not use *Clear Layer Style* on the group. *Clear Layer Style* resets the group's opacity, fill, and knockout to their defaults, which is why it is used only on the throwaway copy in step 1, where the reset to full alpha is exactly what is wanted. On the group itself, the stroke is removed by replacing the style with one that holds only a stroke marked as absent, like the placeholders that Photoshop keeps for effects a style does not use. This touches nothing else — the group keeps its blend mode, opacity, fill, knockout, Blend If, transparency-shapes flag, and every other blending option, with no read and no restore. Blend mode, opacity, fill, and knockout were tested with version 1.0.1; Blend If and the transparency-shapes flag were last tested for version 1.0.0. The whole conversion is one history step, so a single *Undo* reverts it.

Version 1.0.0 wrote an empty list of strokes instead. The group looked the same, but afterward, Photoshop 2026 (27.11.2) and 2027 (28.0.1) refuse, with a program error, to give the group a new stroke or to change the document's color mode or depth. Saving the file, closing it, and opening it again cured that in the tests; undoing the conversion did not.

## Two facts about Photoshop that drive the design

- A group's Outer Stroke is rendered *outside* the group's blend mode and fill, but not outside its opacity. A Screen group still shows the stroke in its own color, at half strength when the group is at 50 % opacity. So the separated stroke layer must sit below the group, at Normal, carrying the stroke's own effect blend mode — not inside the group, where the group's mode would change it and the group's opacity would be applied twice. Its pixels already carry that opacity, because *Paste Layer Style* copies it onto the merged layer.
- *Clear Layer Style* resets opacity, fill, and knockout. That reset is wanted on the merge copy and unwanted on the group, which is the whole reason the group's stroke is marked as absent instead.

For where this construction diverges from the live render, and why, see [LIMITATIONS.md](LIMITATIONS.md).
