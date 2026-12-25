# Known limitations

This lists everything that Rastrokizer is known not to reproduce exactly, and says where each difference or refusal comes from. The differences were measured on premultiplied pixels against Photoshop's own live render, on 256 px fixtures over an opaque backdrop, for version 1.0.1 in Photoshop 27.11.2 and 28.0.1. The gradient ramp, the transparency-shapes flag, and refused input, such as live text, were measured only for version 1.0.0, in Photoshop 27.9.1.

## The antialiased edge band

Everywhere the content's own edge is antialiased and the group is not fully opaque there, the converted layer can differ from the live render by at most 68/255 in the tests, on a band one pixel wide, right where the content meets the stroke. Apart from the tint and the Dissolve noise described below, this is the only difference that survives when the input is otherwise in scope.

### Why it happens

At an antialiased join pixel, Photoshop's live render is exactly

```
O = a*G + (1 - a)*R
```

where `a` is the content's own coverage at that pixel, `G` is the color the group's content composites to there, and `R` is the color the stroke composites to just outside the content. Fitting this against the measured live pixels reproduces them to under 1/255 across seventeen configurations (Pass Through and Normal groups; group opacity 1, 25, 50, 75, and 99; fill 0, 50, and 99; Multiply, Screen, Overlay, and Hue; stroke opacity 1, 50, and 99; shallow and deep knockout). No blend-mode formula appears in the partition itself — the point is the *weight*. Photoshop composites the content and the stroke into a single buffer and antialiases their shared boundary with one coverage value `a`.

Once the stroke is a separate layer below the group, the group composites over that layer instead of over the backdrop. For a Pass Through or Normal group without knockout, whose opacity times fill is `v`, the edge pixel then matches the live render only if the stroke layer covers this share of it:

```
s = (1 - a) / (1 - a*v)
```

At 0 % fill, that share is `1 - a`, which *Paste Layer Style* produces by itself, so those groups are pixel-exact. At 100 % opacity and fill, that share is 1 up to the point where the content covers the stroke, which is the solid shape the script uses, so those groups are pixel-exact as well. When opacity or fill is at 75 % or below, but fill is not 0 %, the script subtracts the content's alpha from the shape, which leaves too little of the stroke at the join. With a stroke below 100 % opacity, the solid shape keeps too much there. In the other group modes, the right share also depends on the colors of the content, the stroke, and the backdrop.

### Could it be smaller?

For Pass Through and Normal groups, yes. Computed from the exported test images, a layer with the share above matches the live render to within 1/255 at 1, 50, and 99 % opacity and at 0, 50, and 99 % fill. The script does not build such a layer in general, so the band is a limit of its construction, not of Photoshop. For the other group modes, no construction that works for every color is known.

### How large it gets

- Group modes other than Pass Through and Normal, and group opacity or fill at 75 % or below (except 0 % fill in a Pass Through or Normal group): the one-pixel band, at most 68/255. With the black test content, Lighten, Screen, Color Dodge, Linear Dodge, Lighter Color, Difference, Exclusion, and Subtract measured 0 px. A Dissolve group differs by its noise, on scattered pixels, by up to 255/255.
- Knockout: the same band, at most 55/255.
- A stroke below 100 % opacity: the same band, at most about 55/255.
- Pass Through or Normal groups between 75 % and 100 % opacity or fill: no band, but a tint of the stroke color over the whole content, *v* × (1 − *v*) of the difference between the stroke and the backdrop, where *v* is the opacity times the fill. That was at most 3/255 at 99 % and 35/255 at 80 % in the tests.
- Content that is partial-alpha *everywhere* (a gradient ramp): the join condition fails across the whole silhouette rather than on a line, so the band spreads into an area, at most about 54/255. A 55 %-opacity child in a Pass Through group at 100 % measured 0 px.

## Changing the depth or color mode afterward

The converted stroke is made of pixels. When the document changes its depth or color mode after the conversion, Photoshop converts these pixels like any others, but apparently draws a live stroke anew from its own color. In a Lab document, the two then differ slightly in color: by at most 10/255 from 16 to 8 bit, and by at most 7/255 from Lab to RGB in the tests. It is mainly the live stroke whose color changes. A group that Photoshop's own *Merge Group* had turned into pixels ended up in the same color as the converted stroke. From RGB to CMYK, the difference was at most 2/255. Changing the color mode or depth of a CMYK document afterward was not tested.

## Refusals

Rastrokizer refuses the cases below with a dialog rather than convert them wrongly. Each is either a Photoshop boundary or a scoped choice; the last column says what to do instead.

| Refused input | Why | What to do instead |
| --- | --- | --- |
| Inside and Center strokes | The layer construction cannot match Inside geometry — a fill-0 ring reconstruction diverges by more than 1600 px. | *Create Layers* is exact for an Inside stroke on a group; use it. |
| Gradient and pattern strokes | The recolor step is a solid *Color Overlay*, which cannot carry a gradient or a pattern. | Try the Action recipe in [AS_AN_ACTION.md](AS_AN_ACTION.md), in which Photoshop renders the stroke itself (not measured as a whole). |
| A live text child | Fine concave glyph detail diverges by up to 40/255 — the same edge mechanism at a geometry the rebuilt stroke antialiases slightly differently. | Rasterize the text first, then convert, or use the Action recipe. |
| Any other effect in the style | The construction is proven only for a lone outside stroke; other effects were not verified to survive it. | Remove the other effects first. |
| Masked or clipped groups | Out of the verified scope; the mask and clip interactions with the separated layer were not proven safe. | — |

**Not detected:** a group with *Transparency Shapes Layer* switched off (*Layer Style > Blending Options*). The flag changes where Photoshop inserts the effect in its compositing graph and makes the outside stroke vanish, so there is nothing to move, but the script still converts the group: the new layer holds no visible stroke, and the content's edge changes by up to 55/255. Leave such a group alone.

The text, gradient, pattern, and Inside refusals are conservative on purpose: rather than emit a result that is close but wrong, the script declines and points at the route to try instead.

## What turned out not to be a limit

Several things an earlier audit recorded as limits were re-examined and are reproduced faithfully, so they are deliberately absent from the list above:

- **Knockout** (Shallow and Deep) is preserved on the group, edge-band only.
- **Blend If** is preserved on the group. This was last tested for version 1.0.0, in Photoshop 27.9.1: once the stroke was removed, the group rendered like one that had never had a stroke. How a group whose Blend If hides part of its content looks over the new stroke layer was not measured.
- The group's **opacity and fill** are preserved with no reset. So is the **transparency-shapes flag**, which was also last tested for version 1.0.0, although a group with it off does not convert exactly (see above).

The conversion removes only the stroke and disturbs nothing else, so every other blending option rides along untouched. See [HOW_IT_WORKS.md](HOW_IT_WORKS.md) for the mechanism.
