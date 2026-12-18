# TGT post-event automation — working notes

Going through each action one at a time. Recording decisions/findings here as we go.

## Runbook: ordering & parallelization for next time

**Raw inputs** (nothing starts without these): video + Gemini notes doc
(Drive, appear on their own after the event), plus the manual asks to Dave —
speaker photos, guest-list CSV, parish-notices confirmation (full list at the
end of this doc). The next event's Luma URL is found automatically (item 9).

**Before anything else, for each event:** make `automation/<YYYY-MM>-<slug>/`
for the drafts (see `2026-11-cymru/`: `blog.md`, `youtube.json`,
`podcast-entry.yml`, `previous-events-entry.yml`), and fill the `EVENT` dicts
in `create_newsletter_draft.py` and `post_bluesky_thread.py`, leaving `TODO`
for links that don't exist yet (both scripts refuse to post while any remain;
`--dry-run` previews). Run the scripts with
`/var/www/podcast-host/venv/bin/python`.

**Working files go in `/tmp/tgt-<YYYY-MM>-<slug>/`, never in `~`.** That means the
recording, the MP3, the exported Gemini notes/transcript and any
background-job logs. Nothing in it is kept (the outputs live
in `automation/<YYYY-MM>-<slug>/`, YouTube, the podcast feed and the site),
and a folder in `~` gets flagged by the nightly system-doc drift check (as
`~/tgt-2026-11-london/` was on 2026-11-26). The server's `/tmp` is a RAM-backed
tmpfs (3.6 GB in total): run `df -h /tmp` before downloading the recording (~0.6-0.8 GB)
and check the copied file's size matches Drive's, since a full tmpfs truncates
files without failing loudly. Delete the folder once A1 and A2 are both done
(a reboot also clears it).

**London vs Cymru:** Cymru (Cardiff) events are hosted by Transform Wales
(host line "Hosted by Transform Wales." — `host` with only `org`/`org_url`),
usually have three speakers, and get the same newsletter, Bluesky account and
everything else as London (Dave, 2026-11-18). Names:
YouTube `TGT Cymru: TransformGov Talks x Transform Wales <Month> <Year>`,
podcast `TransformGov Talks Cymru: <Month> <Year>`,
MP3 `TGT_Wales_<Month>_<Year>.mp3`, dashboard `TGT Cymru <Month> <Year>`.

**Independent tracks — kick all of these off together, right at the start:**

| Track | Steps | Blocked on |
|---|---|---|
| A. Video | find the files with `rclone lsf -R --max-age 6h TGT:` (Meet makes a **new** "Google Meet" folder each event — see item 1); ask Dave to share that folder with the service account as Editor; `rclone copyto` the recording to the event's working dir in `/tmp` (see above) | nothing |
| B. YouTube auth | `upload_youtube.py --consent-url` → Dave approves as the TGT account → `--auth-code '<pasted URL>'` (~30s; token lasts 7 days, so can be done before the event) | nothing |
| C. Photos | from the Mac's Downloads (`ssh macair-new`) or Dave's email → resize to 1200px wide **and re-save without EXIF** (phone photos carry GPS) → `images/<YYYY-MM>-<first>-<last>.jpg` (the newsletter needs public image URLs) | nothing |
| D. Guest CSV → Kit + dashboard | `scp` the CSV into `private/` (chmod 600) → `sync_luma.py` → add opt-ins to Kit (item 10) → `sync_kit.py` → **delete the CSV** (it holds guests' details; everything needed is now in `data/` and Kit) | nothing |
| E. Next event info | find the next event via Luma's `events-hosting` API (item 9), then read its page's `__NEXT_DATA__` | nothing |
| F. Website: next-event section | update `index.shtml`, **confirm the live-stream link each time** (don't assume unchanged). **Then check every Register button's link on the LIVE page** (see "Checking the front-page Register links" below). Dec 2026 gap: the heading and text were swapped to January but the button still pointed at the December Luma page for 4 days | E |
| G. Website: front-page "latest video" | update the embed | A1 (below) only |
| H. Website: Related events / parish notices strip | `index.shtml` has its own hardcoded "Related events:" strip, **separate from the blog/newsletter copy's parish notices list** — keep both in sync manually. Gap found 2026-10-01: Dave dropped a stale "GovCamp Scotland" entry from the blog copy (already passed) but the website strip still had it — two different places, easy to update one and forget the other. | parish notices confirmation |

**Fork once the video's downloaded — these two don't depend on each other,
run them side by side (this session's mistake: did them sequentially and
deleted the video in between, forcing a wasteful re-download):**
- **A1. YouTube upload** = `upload_youtube.py <video> <drafts>/youtube.json`
  → YouTube URL (public). Then `sync_youtube.py` for the dashboard.
- **A2. Podcast** = `ffmpeg -i <video> -vn -c:a libmp3lame -b:a 112k -ar 48000`
  → add episode entry → render feed → publish (item 6)

**Trim?** October's published video was ~20 min shorter than the raw
recording; November's needed nothing (the Gemini transcript's first line was
the welcome, 3 s in, and its end matched the recording). Check the transcript
tab's first and last timestamps against the recording length before
uploading.

**The one real bottleneck, not parallelizable — just a clock:** after A2
publishes the feed, Spotify/Apple each independently index the episode
(Spotify was near-instant, Apple took a few hours). Everything in
tracks C–H should happen *during* this wait, not after it. Poll with
`check_episode_links.py`, but it lags the apps — if Dave already sees the
episode, ask him for the links.

**Final convergence — blocked until YouTube + Spotify + Apple links all
exist:**
1. Finalize blog copy (draft it earlier with the other content, just not the
   three links). Make the Gemini notes doc public first with
   `share_gemini_notes.py <file_id>`. Build the docx with
   `pandoc blog.md --resource-path=. -o "../TGT <event> - blog and newsletter copy.docx"`
   and upload it to the TGT Drive folder (item 8).
2. Dave posts it to Medium → blog URL
3. Once the blog URL exists, these three are mutually independent — run in
   parallel: **Bluesky thread** (`post_bluesky_thread.py`), **newsletter
   draft** (`create_newsletter_draft.py`), **past-events page `blog:` link**
   (below)
4. Dave reviews and sends the newsletter from Kit's dashboard — manual,
   deliberately never automated (see item 10)

**Past-events page (`previous.shtml`) — don't skip this.** Add a new entry
at the top of `previous_events.yml` (month, one item per talk in running
order, `links:` with `blog`, `youtube`, `spotify`, `apple podcasts`), then
rebuild and check the live page:
```
python3 build_previous.py --input-yaml previous_events.yml \
  --template previous_template.shtml.j2 --output previous.shtml
```
It doesn't have to wait for the blog: add the entry as soon as the
YouTube/Spotify/Apple links exist, then add the `blog:` link and rebuild
once Dave posts to Medium (done this way for October 2026).

**Dashboard (`dashboard.shtml`) — also don't skip.** Its data lives in
`data/` (gitignored), fed by:
- `sync_luma.py --file <guest csv> --event-name ... --event-date ...`
  (registrations + "heard about" chart), then add the new opt-ins to Kit
- `sync_kit.py` (subscriber counts)
- `sync_youtube.py` — **not cron'd**, run it after the YouTube upload
  (it was stale from 23 Sept until the October run)
- `sync_podcast_host.py` — cron'd daily 07:00, after podcast-host's 06:45
  listen count, so a new episode shows up the morning after publishing

Critical path ≈ *(Google's own recording/notes delay) → download → publish
podcast feed → Apple indexing wait → Dave posts blog → final parallel
batch.* Everything else is slack, not critical path.

## 1. Upload video to YouTube

**Needs:** raw video file.

**Finding so far:** uploading needs OAuth2 with YouTube upload scope. The existing
`transformgov_talks_youtube_api_key` secret is a read-only v3 API key (used by
`sync_youtube.py` for stats) — it can't upload.

**Finding:** the recording lands under the TGT Google account's "Google Meet"
Drive folder — Dave confirmed it'll always be the most recent file there (exact
layout below: scan recursively, don't trust folder names).

**Access approach decided:** a plain API key won't work for private Drive files
(unlike the YouTube stats key, which only reads public data). For an unattended
cron-style script, use a **Google Cloud service account**:
1. Create a Google Cloud project, enable the Drive API.
2. Create a service account, download its JSON key → store in `secrets/`.
3. Share the relevant TGT Drive folder(s) with the service account's email address.
4. Script authenticates with the JSON key, no browser login/token refresh needed.

(Separately, uploading to YouTube still needs real OAuth2 w/ upload scope — different
problem, see above.)

**Status:** DONE — service account `access-my-google-docs@sinuous-branch-503021-e4.iam.gserviceaccount.com`
(key: `secrets/cholten99_google_sa.json`).

**But Meet makes a NEW top-level "Google Meet" folder per event** (Sept, Oct
and Nov 2026 each got their own — same name, different IDs), and the service
account only sees folders shared with it by hand. So each event: find the
files with the read-only `TGT:` rclone remote (`rclone lsf -R --max-age 6h
TGT:`), then ask Dave to share that night's "Google Meet" folder with the
service account as **Editor** (needed for `share_gemini_notes.py` and for
reading the transcript tab). Timing on 2026-11-18 (recording ended ~19:35
UTC): folder + notes doc appeared 19:43–19:45, notes filled in by ~20:30,
recording (759 MB) finished processing 20:33.

The notes doc has three tabs (Quick notes, Full notes, Transcript); the plain
text export only gives the first. Read all of them with the Docs API
(`GET docs.googleapis.com/v1/documents/<id>?includeTabsContent=true`) via the
service account.

**Folder structure found:** under My Drive > "Google Meet" there isn't one consistent
recordings folder — there's a "Meet Recordings" subfolder plus separate per-event
dated subfolders (e.g. "TGT live stream - 2026/09/17 17:32 BST"), and at least one
folder contained recordings from two different event dates mixed together.

**Robust approach:** recursively list all files under the "Google Meet" folder,
filter to names ending in "- Recording" (video/mp4) or "- Notes by Gemini"
(Google Doc), then take the max by `modifiedTime`. Don't rely on folder name/location
alone.

Confirmed latest event (as of 2026-10-01): **2026/09/17 17:32 BST** folder actually
contains the newest files, dated **2026/09/30 17:54 BST**:
- Recording: `TGT live stream - 2026/09/30 17:54 BST - Recording` (mp4, 637MB)
- Gemini summary: `TGT live stream - 2026/09/30 17:54 BST - Notes by Gemini` (Google Doc)

## 2. Gemini summary (for blog/newsletter copy)

**Status:** DONE — same answer as above. It's the "... - Notes by Gemini" Google Doc
sitting alongside the recording. No separate lookup needed; same recursive scan finds
both in one pass.

**Public access — resolved (2026-10-01):** the doc was shared with the blog
newsletter while still private (owner + service account only) — a reader
clicking the link would've hit a permission wall. Turns out the service
account's inherited **writer** role on the file is enough to add sharing
permissions too, not just read it — tested directly:

```
POST https://www.googleapis.com/drive/v3/files/<doc_id>/permissions
{"role": "reader", "type": "anyone"}
```

returned 200, and the doc became readable with zero auth immediately after
(verified via a plain unauthenticated `curl` of the export URL). **This is
now a standard step, not a manual prompt to Dave** — set `anyone`/`reader`
on the Gemini notes doc as part of step 1's Drive scan, before drafting the
blog copy, every time.

## 3. YouTube upload — auth

**Why OAuth, not an API key:** write operations like `videos.insert` require OAuth2
user consent identifying the channel, regardless of who uses the app — API keys only
authenticate the calling app, not a channel. Service accounts don't work either (no
Drive-style folder-sharing equivalent for a YouTube channel).

**Decision: skip full "In production" verification.** It needs privacy policy/homepage
info etc., too much for an internal tool. Instead: kept the OAuth consent screen in
**Testing** status, added `transformgovtalks@gmail.com` as a test user. Caveat:
refresh tokens issued under Testing status hard-expire after 7 days regardless of use.
**Accepted tradeoff:** redo the ~30-second browser consent fresh before each event's
upload rather than persisting a long-lived refresh token — trivial next to the rest of
the manual post-event process, and avoids the verification paperwork entirely.

- Client: Desktop app OAuth client, project `tgt-post-event-automation`,
  stored at `secrets/transformgov_talks_youtube_oauth_client.json`.
- Flow: build consent URL (scope `youtube.upload`, `access_type=offline`,
  `prompt=consent`) → Dave opens it signed in as the TGT account → approves →
  redirected to dead `http://localhost/?code=...` → copy the `code` param →
  exchange at the token endpoint. `upload_youtube.py --consent-url` /
  `--auth-code` do all of this and save the token (7-day refresh token) to
  `~/secrets/transformgov_talks_youtube_token.json`.

**Status:** DONE (auth flow proven end-to-end for the Sept 2026 event upload).

## 4. YouTube upload — title & description

**Title convention:** `TransformGov Talks: <Month> <Year>` — confirmed against actual
past video titles fetched via the read-only YouTube API (e.g. "TransformGov Talks:
July 2026"). Regional events get different naming (e.g. "TransformGov Talks Scotland :
September 2026") — only applies to the flagship (non-regional) event.
Cymru videos follow Sept 2026's: `TGT Cymru: TransformGov Talks x Transform
Wales <Month> <Year>`, with a sentence-style description ("Hosted by
Transform Wales." / "Our first speaker was …" / "That was followed by …" /
"Then finally …"), not the bulleted London one.

**Description convention:** fetched an existing video's real description via the
YouTube API to copy the exact format:
```
​Hosted by Gavin Freeguard, Director, State of the Future.

* <Speaker>, <role/org>, on '<topic>'.

* <Speaker>, <role/org>, on '<topic>'.
```
Speaker names/topics/host/location come from the event's **Luma page**
(`https://luma.com/bm1xsbsv` — lists past + upcoming TGT events). Host line
(Gavin Freeguard) appears constant across events so far.

**Decision: always publish as Public** (not Unlisted), matching how every past video
has been published.

**Status:** DONE for the Sept 30 2026 event — pulled from Luma: Riz Parveen (DWP)
on "People at the heart of change", Julia Finch (Athene Leadership) on "Eggs in One
Basket: Strategic Risk in an Age of Volatility". Upload in progress.

## 5. Next event info (for website + newsletter CTA)

**Finding:** Luma's event page (`https://luma.com/bm1xsbsv`) doesn't show the next
event yet — only lists the just-happened one as "Past Event". But the **Gemini
summary doc itself** captured the live announcement made during the event: next
event is **October 28 2026**, featuring **Harry Trimble (DXW)** and **Asma Nafi
(NHS England)**. No venue/time/registration link yet — that'll need checking Luma
again closer to the date, once it's published there.

**Status:** resolved — since 2026-10-28 the next event's Luma page is found
automatically (item 9), which gives date, venue, speakers and the
registration link. The Gemini "Details" section is still useful as a check on
what was announced on the night.

## 6. Add MP3 to podcast project

**Finding:** fully documented already in `/var/www/podcast-host/CLAUDE.md`
("Adding a new episode"), reusable as-is:
1. Add audio file to `audio/transformgov-talks/`, named `TGT_<Month>_<Year>.mp3`
   (Cymru: `TGT_Wales_<Month>_<Year>.mp3`).
2. Add new entry to top of `episodes:` in the relevant `data/*.yml` (copy shape of
   most recent entry).
3. Re-run `generator/render_feed.py <data.yml> <feed_url> <output.xml>` to
   regenerate `dist/*.xml` (vhost serves `dist/`, not the yml directly).
4. Commit `data/*.yml` (not `dist/`, gitignored).
5. (Bluesky posting — see below, now relevant to TGT.)

**Status:** DONE for Sept, Oct and Nov 2026 — the process above works as-is.
Feed URL for step 3: `https://podcast-feed.transformgov.org.uk/feed.xml`,
output `dist/534749-transformgov-talks.xml`.

## 7. Bluesky cron post — simplification found

**Big find:** podcast-host already has `generator/post_to_bluesky.py` — it posts
the top episode in a `data.yml` to Bluesky as a link card (title + truncated
description + show artwork). It's currently only wired up for WYSLI
(`SHOW_CONFIG` entry using `willyoustillloveit_bluesky_handle`/`_app_password`).
The doc literally says: "Not wired up for TGT — add a `SHOW_CONFIG` entry in the
script if TGT gets its own Bluesky account later." TGT now has one
(`transformgov_talks_bluesky_handle`/`_app_password`, saved this session).

**Mistake made and corrected (2026-10-01):** I initially used
`post_to_bluesky.py` (with a TGT `SHOW_CONFIG` entry added) as TGT's actual
Bluesky posting mechanism, posting one generic "New episode of X: title" link
card. **This is wrong and was reverted (Dave deleted that post).**
`post_to_bluesky.py` is the right tool for WYSLI, which really does just want
a single episode-announcement post — but TGT's own template
(`TGT Post Event Automation.docx`, "Bluesky template" section) explicitly
calls for **a chain of 7 linked reply posts**: intro+blog link, speaker 1
(with photo), speaker 2 (with photo), YouTube (embedded), Spotify, Apple
Podcasts, next event + registration link. A single announcement post is not
an acceptable substitute — don't reach for `post_to_bluesky.py` for TGT again.

**Correct tool:** `automation/post_bluesky_thread.py` — builds the full
reply chain per the template (one post per speaker, so 7 posts for two
speakers, 8 for three), with an `EVENT` dict at the top to edit
for each new event. Real gotcha hit: Bluesky rejects images over ~1MB
(`blob too big`) — the raw speaker photos from Downloads were 3-4MB, so the
script compresses them (Pillow, iterating JPEG quality down until under
1MB) before upload. Don't skip that step even for "small-looking" photos.

**Status:** DONE — posted successfully for the Sept 2026 event, thread root:
`at://did:plc:il2wth3satwuzblw7ybec7af/app.bsky.feed.post/3mwtpjwuzxu2i`.

## 8. Blog post (Medium)

**Finding:** no Medium credentials exist in `secrets/`. Medium discontinued
self-serve API tokens for new integrations years ago — likely **not
automatable** via official API.

**Decision (2026-10-01):** don't chase Medium automation. For now, generate the
blog/newsletter copy as a `.docx` (filled from the template using YouTube link,
Gemini summary, Luma speaker data, photos, parish notices, next event) and Dave
pastes it into Medium by hand. **Future plan: migrate the blog to WordPress**,
which has a proper REST API — revisit full posting automation once that move
happens.

**Status:** DONE — Dave posted it:
https://medium.com/@transformgovtalks/transformgov-talks-our-september-2026-london-event-505e12f717f7

### Refined template (superseding the first draft, based on Dave's edits)

Dave edited the generated docx by hand before posting; diffing his version
against what I generated (via the docx's embedded hyperlink relationships,
not just visible text) showed a consistent set of copy conventions to use
from now on:

- **Links are real hyperlinks on short anchor text, never visible raw URLs.**
  E.g. "Video on YouTube" / "Read the Gemini AI Summary" / "Register now!" are
  the clickable text — don't write out `https://...` inline like a first
  draft would.
- **Drop the full street address** in running copy — "the Ministry of
  Justice" not "Ministry of Justice, 102 Petty France, London SW1H 9AJ".
  Applies both to the event-just-happened paragraph and the next-event
  paragraph.
- **Hyperlink the host's org name** too — "State of the Future" links to
  `sotf.org.uk`, not just the speakers' orgs.
- **Photo captions**: each speaker photo gets a plain-text name caption
  directly underneath it, not just the bare image.
- **Parish notices is a bulleted list with each item individually
  hyperlinked** to that org's site, not one comma-separated paragraph of
  links. **Drop any notice for an event that's already passed** (he removed
  GovCamp Scotland, which had already happened) — don't carry stale entries
  forward just because they were in a previous event's notices. Short
  editorial asides are fine too (he added "(more post-event publications
  soon)" next to Policy Camp).
- **The "download this poster" line gets a real link** to the poster file
  (he added a Drive link: `drive.google.com/file/d/1ZkA37iPO9NbALvxvNBA431fVpAAMKtwP`)
  — the same link every time (item 9), never plain unlinked text.
- The Gemini summary link points at the Drive doc itself
  (`docs.google.com/document/.../edit`). In Sept it was still private when
  posted; now `share_gemini_notes.py` makes it public first (item 2), so
  readers don't hit a permission wall.

**How to apply:** build the next event's docx against this refined list, not
the original flat template text from `TGT Post Event Automation.docx`.

**Where the docx goes (Dave, 2026-11-18):** the TGT account's
`Shared TGT folder/Automation/Blog and newsletter copy`
(folder id `1XQBjOPKYi0dMnnIlUhDtsX0KcmbPHIK_`), shared with cholten99 as
Editor. Upload with the existing cholten99 rclone remote:
`rclone copyto --drive-root-folder-id 1XQBjOPKYi0dMnnIlUhDtsX0KcmbPHIK_ "<docx>" "cholten99:<docx>"`.
The service account can create folders there but **not files** — Google
gives service accounts no storage quota outside Shared Drives (403
"Service Accounts do not have storage quota"), and the TGT Gmail account
has no Shared Drives.

## 9. Luma: finding the next event's page automatically

**Problem found:** Luma's pages are a client-rendered JS app — fetching the
raw HTML (via `curl` or the WebFetch tool) only gets an empty shell; the event
list/cards are loaded dynamically in a real browser and aren't in the static
HTML. This means **the specific URL for the next event can't currently be found
automatically** — not from the series page (`luma.com/bm1xsbsv`, which is
actually just September's own event page, not a calendar) nor from the org's
profile page (`luma.com/user/TransformGTalks`, which also needs JS to render
its event list).

**Original decision (superseded, see update below):** don't reverse-engineer
Luma's backend API — ask Dave for the URL instead. Once given the
specific event URL, pulling date/time/venue/speakers from it works fine (its
`__NEXT_DATA__` JSON blob has structured data once you're on the right page).

**Update (2026-10-28): found automatically after all.** Luma's own frontend
API answers unauthenticated: take a host's `usr-…` id from the current
event page's `__NEXT_DATA__`, then
`GET https://api.lu.ma/user/profile/events-hosting?user_api_id=<usr-id>`
lists that host's upcoming events (`url` field is the slug, e.g.
`8oaszd9g` → `luma.com/8oaszd9g`). The host that worked was
`usr-PrqB1ALWQZqRVBR`. The `calendar/get-items` endpoint rate-limits
quickly, so don't hammer it. The guest CSV still needs host login (the
official Luma API needs a Luma Plus key, which we don't have), so it stays
a manual export.

**Poster link (for "download this poster")** is stable across events:
`https://drive.google.com/file/d/1ZkA37iPO9NbALvxvNBA431fVpAAMKtwP/view`,
and it appears in previous round-up broadcasts in Kit
(`GET /v4/broadcasts/<id>`).

### Checking the front-page Register links (do this after editing `index.shtml`)

**Gap found 2026-12-18:** the December post-event run swapped the front page's
next-event block to January but left the Register button on the December
Luma page (`4pwpi726`) for four days. The replacement script cut from the
`<h2>` to the *first* `</a>` after it, which is the "streamed here" link in
the paragraph, not the button. The only check was `grep -c` for a couple of
strings, which cannot see a link target.

- Don't splice by "up to the first `</a>`". Replace the whole card (between the
  `<aside>`'s first `<section ...>` and its `</section>`), or edit by hand.
- The check that would have caught it: every Luma link on the live page must be
  the slug of an event in the host's `events-hosting` list (item 9) and must
  not be a past event:

  ```bash
  curl -s https://www.transformgov.org.uk/ | grep -o 'luma.com/[a-z0-9]*' | sort | uniq -c
  curl -s "https://api.lu.ma/user/profile/events-hosting?user_api_id=usr-PrqB1ALWQZqRVBR" \
    | python3 -c "import json,sys; [print(e['event']['start_at'][:10], e['event']['name'], e['event']['url']) for e in json.load(sys.stdin)['entries']]"
  ```
  Every slug in the first list should appear in the second (upcoming events only).
  Also check the `/new/` preview (`new/build.py`, `new/index.html`) carries the
  same slugs.
- The front-page card now covers both the London and the Cardiff (Cymru)
  event, each with its own button: update both each month.

## 10. Newsletter (Kit)

**Script:** `automation/create_newsletter_draft.py` — builds the same content
as the blog post (speaker photos, all four links, parish notices, next event)
as HTML and creates it as a **Kit broadcast draft** via the v4 API.

**Hard rule: this only ever creates a draft, never sends.** No `send_at`
field is set in the API call — status comes back as `"draft"`. Sending is a
deliberate separate manual step Dave does from the Kit dashboard after
reviewing. **Never add code that schedules or sends** — that was an explicit
instruction, not just a default.

**Dependency:** speaker photos must be hosted somewhere with a public URL
first (Kit emails need real image URLs, not local files) — copy them into
`/var/www/transformgov-talks/images/` (track C) before running the script.

**No parish notices on the night?** Use our own list (the website's Related
events strip, pruned) and set `parish_intro` so the copy doesn't claim they
were read out.

**Adding Luma opt-ins to Kit** (how it's been done, Oct + Nov 2026): after
`sync_luma.py`, for each opt-in email for the event, look it up
(`GET /v4/subscribers?email_address=…&status=all`); if absent,
`POST /v4/subscribers` with `state: active` and the first name from the CSV.
Regional events also get a tag (`TGT Cymru <Month> <Year>`) on every opt-in.
Then `sync_kit.py`.

---

## Manual inputs still needed after every event (can't be found automatically)

These need to be supplied by Dave each time — everything else in this doc is
scriptable/automatic once these are in hand:

1. **Speaker photos** — from the Mac's `~/Downloads/` root by filename
   (e.g. `Riz.jpg`, `Julia.jpg`), or emailed to cholten99 from Dave's phone
   (Nov 2026: one email, three attachments, subject naming one speaker —
   check who's who before naming the files).
2. **Guest list CSV from Luma** — also lands in the Mac's `~/Downloads/` root
   (named like `TransformGov Talks_ <Month> <Year> - Guests - <timestamp>.csv`).
   Needed for both the Kit subscriber sync and the dashboard's "how did you
   hear about us" data. Luma's official API needs a Luma Plus key, which we
   don't have, so this is always a manual export + copy.
3. **Parish notices confirmation** — assumed unchanged from the website's
   "Related events" strip (`index.shtml`) unless told otherwise each time;
   drop anything that has already happened.

No longer manual: the next event's Luma URL (item 9) and the public Gemini
notes link (item 2, once Dave has shared the night's Meet folder). Spotify/
Apple links come from `check_episode_links.py`, or from Dave if the apps have
them first.

### How to reach the Mac to pull photos/guest CSV

Plain `ssh macair-new` / `scp macair-new:...`. Since 2026-11-04 the ssh
config picks NordVPN Meshnet if it's up and falls back to the LAN address
otherwise. If it still times out, find the Mac with `avahi-browse -art`
(look for its `_ssh._tcp` entry, `Davids-MacBook-Air.local`) and connect
to the address that gives.

### Where secrets actually live — a gotcha hit this session

**`/home/dave/secrets/` is the canonical, live secrets directory** — every
script in this repo (`sync_youtube.py`, `sync_kit.py`,
`podcast-host/generator/post_to_bluesky.py`, etc.) reads from there.
`/mnt/portable1/managed/config/secrets/` is just a **one-way backup mirror**
(`backup.yml`: `source: /home/dave/secrets/` → that mirror) — writing a new
secret there only does nothing for any running script. Every secret created
during this session (Bluesky handle/password, YouTube OAuth client) had to be
copied into `/home/dave/secrets/` after initially being written only to the
backup path. **Any new secret file must go into `/home/dave/secrets/`
first** — the backup copy will pick it up automatically on the next backup
run, not the other way round.

## Bluesky post — full prerequisite checklist

The rich multi-post thread (from the original automation doc's template) needs
**four** links, not just the video — checked status as of 2026-10-01, right
after publishing the Sept 2026 episode:

- YouTube — ✅ have it (https://youtu.be/0pio6HFWSO8)
- Blog post URL — ❌ doesn't exist until Dave pastes the docx copy into Medium
  by hand (see item 8 above)
- Spotify episode — ✅ DONE, found immediately: **no API app needed at all**.
  Dave questioned why one would be required — correctly. The public show page
  (`open.spotify.com/show/0PUIa0T6fVxo0UkcTO9J2M`) is server-rendered and lists
  episode titles with their `/episode/<id>` links right in the static HTML
  (unlike Luma, which needs JS). `automation/check_episode_links.py` scrapes
  it directly. Got: `https://open.spotify.com/episode/7kFeIergJysuxfugvFfFaR`
- Apple Podcasts episode — ❌ checked via Apple's public, no-auth iTunes
  Lookup API (`https://itunes.apple.com/lookup?id=1776623246&entity=podcastEpisode`)
  — newest episode it has is still Sept 23 (Scotland), not the new one. Re-run
  `check_episode_links.py` periodically until it appears.

**Status (2026-10-01, ~21:00):** Apple indexed too — confirmed via
`itunes.apple.com/lookup` with explicit `country=gb`/`us` params (the earlier
no-country-code query happened to be checking the wrong storefront timing).
`https://podcasts.apple.com/gb/podcast/transformgov-talks-september-2026/id1776623246?i=1000792627799`.
Docx, `previous_events.yml` (past events page, rebuilt via `build_previous.py`)
all updated with YouTube + Spotify + Apple links. The blog post URL was the
last blocker — Dave posted it to Medium:
https://medium.com/@transformgovtalks/transformgov-talks-our-september-2026-london-event-505e12f717f7
(added to `previous_events.yml` too, same rebuild step).

**Bluesky: DONE — see the corrected version in item 7 above.** (First attempt
used the wrong tool — a single generic announcement post via
`post_to_bluesky.py` — which Dave caught and had removed; corrected with
`post_bluesky_thread.py`, the proper 7-post thread.) One real bug hit along
the way, independent of which script: the stored
`transformgov_talks_bluesky_handle` secret had a leading `@`
(`@transformgovtalks.bsky.social`), which broke login with a cryptic
`InvalidEmail` error — Bluesky's login endpoint tries to parse any identifier
containing `@` as an email address, and an empty local-part before the `@`
fails validation. Fixed by storing the bare handle
(`transformgovtalks.bsky.social`), matching the existing WYSLI secret's
format — **no leading `@` for any Bluesky handle secret, ever.**

## October 2026 run — gotchas

- **Run the automation scripts with `/var/www/podcast-host/venv/bin/python`**
  — system `python3` lacks `atproto` (Bluesky) and `google-auth`.
- **Bluesky intro wording:** `EVENT["when"]` ("this evening" / "last night")
  — set it to match when the thread actually goes out.
- **Talks without a title:** set `"quote_topic": False` on the speaker in
  both `post_bluesky_thread.py` and `create_newsletter_draft.py`.
- **Kit's create-broadcast response is wrapped** (`{"broadcast": {...}}`);
  fixed in the script. If it ever errors after the POST, check the
  broadcast list before re-running — the draft may already exist.
- **Gemini notes sharing:** `python3 automation/share_gemini_notes.py
  <file_id>` — works once the night's "Google Meet" folder is shared with the
  service account as Editor (a new folder each event: item 1). The `TGT:`
  rclone remote can't do this itself: it's `drive.readonly`.
- **Apple Podcasts check:** `check_episode_links.py` now queries the GB
  storefront, which picks up new episodes hours earlier.
- **YouTube description order** came from Luma (Harry first) but the talks
  ran Asma first — check the actual running order (Gemini "Details"
  section) before writing the description.

## November 2026 Cymru run (2026-11-18) — what changed

Rules found this run are folded into the runbook and items above. History:
- Scripts now take any number of speakers, an org-only host, several
  upcoming events (one without a Luma link is listed as "details coming
  soon"), `parish_intro`, `--dry-run`, and refuse to post with `TODO`s left.
  `upload_youtube.py` added (sign-in + resumable upload).
- Drafts kept in `automation/2026-11-cymru/` as the pattern for future events.
- **`automation/` is blocked from the web** (`RedirectMatch 404` in
  `.htaccess`) — it was publicly readable until 2026-11-18. Cloudflare caches
  files for up to 4 hours, so a URL fetched before blocking keeps working
  until its cache expires; none of the server's Cloudflare tokens can purge.

## November 2026 London run (2026-11-25) — what changed

- **Spotify/Apple links: use headless Firefox on daves-pc, not the scrapers.**
  Both were live in the apps within ~45 min of the feed going out, while
  `check_episode_links.py` still said "not indexed" (iTunes Lookup and the
  static Spotify page both lag). What found them:
  `ssh daves-pc '~/bin/ff-check "https://podcasts.apple.com/gb/search?term=<title>" --wait "a[href*=\"/podcast/\"]" --viewport --js "<return links whose href contains the episode slug>"'`
  and the same on `open.spotify.com/show/0PUIa0T6fVxo0UkcTO9J2M` with
  `a[href*="/episode/"]` filtered by title text. Match on the slug
  (`transformgov-talks-november-2026`) so Cymru/older years don't match.
  Apple shows the episode as posted at its `pub_date` (event start), not
  publish time.
- **Running order:** Luma listed Tom & Jack second; Beatriz actually spoke
  second. Always check the transcript before uploading to YouTube (the
  description can't be edited later with the upload-only token).
- **Unlabelled speaker photos:** match them to people from the recording —
  the camera strip (right side of the Meet layout; crop
  `crop=iw*0.25:ih*0.2:iw*0.75:ih*0.37`) at transcript timestamps where
  someone says "I'm …". One photo was the host (Gavin), not a speaker.
  Two people giving one talk: one side-by-side image, caption "(left)/(right)".
- **Scripts:** optional per-speaker `lead_in`; newsletter `extra_paragraphs`
  (survey, asks); Bluesky `extra_posts` (posted before the final one).
  Website notices strip drafted in `<event>/notices-section.html`.
- **Guest CSV** can be taken before the event (registrations don't change
  much); found in daves-pc `~/Downloads`, deleted there after processing.
- When stopping a background poll, kill by PID — `pkill -f`/`pgrep -f` on a
  pattern in your own command line kills the command itself.
