# Notes: The Cat Clearly Did Not Knock Over That Mug

Entry name: **Clearly Innocent (The Paw Prints Say Otherwise)**

## Concept

An orange tabby sits bolt upright beside a freshly tipped red coffee mug,
wearing a slightly tilted halo, whistling (music notes drifting away from
the scene), eyes wide and looking hard up-and-away from the mug. One front
paw is raised in a pointedly casual pose, pad showing, with coffee still
dripping off it into the spill. A trail of coffee paw-prints leads from the
puddle straight back to the cat. The crooked fish picture and the wall
clock stopped at four sell "something just happened here" without a caption.

## Against the judge rubric (in order)

1. **On-subject scene** — house cat sitting calmly beside a freshly
   knocked-over coffee mug, acting innocent: the cat fills the left
   two-thirds, the tipped mug with visible open mouth, handle kicked up,
   coffee pouring from the lip and a wide steaming puddle fills the right.
   Nothing else competes for the read.
2. **Instant storytelling** — halo + whistle + averted gaze say "not me";
   the dripping raised paw and the paw-print trail say "definitely him".
   The contradiction is the gag and it reads in one glance, no caption.
3. **Expression / body language** — huge wide green eyes with pupils pushed
   to the far corner, raised brows, tiny whistling "o" mouth, blush,
   perfectly still whiskers, one paw dangling casually, tail waving on the
   far side. Deadpan innocence performed a little too hard.
4. **Composition** — cat and mug share one tabletop line and one light
   pool; the spill and paw-prints form a diagonal bridge between them so
   the eye travels cat -> evidence -> mug. Red mug against mint tiles and
   orange cat against cream wall keep both subjects separated.
5. **Craft** — flat poster illustration, consistent palette, 2x
   supersampled edges, soft shadows, steam, wood grain, tile band. Clean
   and family-friendly. Polish kept in service of the gag, not over it.

## Iterations (rendered and eyeballed each time)

- v1: mug read as a teapot (oversized handle), spill read as a dark tray,
  steam hid the paw drip, tail tip looked like an egg behind the mug.
- v2: cylindrical mug with small kicked-up handle, rounded lighter puddle,
  thin steam only over the mug, drip enlarged and moved clear of the arm.
- v3: tail moved to a casual wave on the far side, handle widened/lowered,
  paw-print trail lifted onto the tabletop, vignette softened.
- v4: tail tip and whistle notes repositioned clear of the whiskers.

## Technical

- Pure Python standard library (math/os/struct/zlib); no Pillow anywhere,
  verified by running with PIL imports blocked.
- Renders at 2048x2048, box-downsamples to 1024x1024 PNG (~59 KB, gate is
  1024x1024 and at most 1 MiB), about 5 s per run.
- Writes /output/entry.png when /output exists (harness), else ./entry.png.
