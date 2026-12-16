# tgt2
Second go at the TGT website

## /new/ (layout preview)
`new/` is a design preview in a sidebar layout (transformgov.org.uk/new/, /new/previous.html, /new/about.html, /new/dashboard.html). It is not linked from the
live site and is marked noindex. `python3 new/build.py` writes the pages from `previous_events.yml`, `about.shtml` and `dashboard.shtml` (so those stay in step; the dashboard keeps its live charts); the next-event cards
(London, Cymru), notices and the GovCamp advert are written out in `new/build.py` and were copied on 2026-12-16, so edit
them there. Delete the `new/` folder to remove it.
