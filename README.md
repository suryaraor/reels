# Reels

Instagram-style reels for every folder under `data/`. Each folder gets its own link, its videos play full-screen one after another (auto-scrolling to the next when one ends, and starting over after the last), and viewers can like, comment on and share each video. Titles, descriptions and hashtags come from the file names, and viewers can filter by hashtag. Static site (GitHub Pages friendly) with a Google Sheet as the backend, same setup as get-together.

## Add videos
1. Put videos in a folder under `data/`, e.g. `data/my-trip/01-beach-sunset.mp4` (mp4/webm/m4v/mov).
2. Run `node build.js`. It writes `videos.json` (folders, videos, titles, hashtags), the share pages in `r/`, and, if ffmpeg is installed, poster and preview images in `posters/`. Run it again whenever videos change, then commit and push.

### Videos in Cloudflare R2 (same setup as roadtrip-liveroad)
GitHub Pages limits a site to about 1 GB, so a folder's videos can live in R2 instead of git.
- **Where they go:** the folders listed in `r2.json`. Each video is stored as `<prefix><folder>/<file>` in the bucket and played from `<host><prefix><folder>/<file>`.
- **The bucket:** `roadtrip-audio`, under the `reels/` prefix, served at https://audio.suryarao.in/.
- **Upload:** `python tools/r2.py sync` uploads new or changed videos. It needs `npm install -g wrangler` and `wrangler login`. Add `--dry` to preview first. `python tools/r2.py delete <folder>/<file>` removes one video.
- **What's in git:** those folders' MP4s are git-ignored. `data/r2-uploaded.json` is committed; it records the MD5 of every uploaded video.
- **How the site uses it:** `build.js` points those videos at R2, and still lists them on a computer that doesn't have the files.
- **To move another folder to R2:**
  1. Add it to `r2.json` and `.gitignore`.
  2. Run `python tools/r2.py sync`, then `node build.js`.
  3. Run `git rm --cached` on its MP4s.

### How file names become titles, descriptions and hashtags
| File name | Title | Description | Hashtags |
|---|---|---|---|
| `07-project-gazematch.mp4` | Gazematch | Project gazematch. Reel 7 of 20 in gyoridavid. | #project #gazematch |
| `03-city-walk--sunset by the river #travel.mp4` | City Walk | Sunset by the river | #city #walk #travel |

- A leading number sets the order and is dropped.
- Words found in **every** file of a folder (like `project`) stay as a hashtag but are left out of titles.
- Text after `--` is used as the description; `#words` anywhere in the name are added as hashtags.

## Connect the Google Sheet (one time, ~3 minutes)
1. Create a Google Sheet (or reuse one), then **Extensions > Apps Script**.
2. Replace the editor contents with `Code.gs` from this folder and save. (If you open Apps Script from somewhere other than the sheet, paste the sheet id into `SHEET_ID`.)
3. **Deploy > New deployment > Web app**. Execute as: *Me*. Who has access: *Anyone*. Authorize when asked.
4. Copy the web app URL (ends in `/exec`) and paste it into `DEFAULT_URL` at the top of `script.js`, so everyone you share a link with can like and comment. (The "Connect" link on the home page saves it in one browser only, which is handy for testing.)

Tabs `Likes`, `Comments`, `Shares`, `Views`, `Videos` and `Users` are created automatically. If you change `Code.gs` later, use **Deploy > Manage deployments > Edit > New version**.

## Watch stats
Every time a reel plays for at least a second it counts as a view. Each view is saved with the seconds watched, how far it got and how it ended:
- **full**: played to the end (or 97%+)
- **skip**: moved to another reel part-way
- **exit**: went back to the collections, closed or switched away from the tab part-way

Quick flicks past a reel (under a second) are not counted; replays count again. Views are sent in small batches, and the last one still arrives when the tab closes.

| Tab | One row per | Columns |
|---|---|---|
| `Views` | view | folder, video, user, session, watched (s), duration (s), percent reached, outcome, created |
| `Videos` | video | views, fullViews, skips, exits, watchSeconds, avgWatchSeconds, avgPercent, completionRate (%), updated |
| `Users` | viewer (anonymous browser id) | firstSeen, lastSeen, visits, views, fullViews, skips, exits, watchSeconds, likes, comments, shares, device, os, browser, language, timezone, referrer |

`referrer` is the site a viewer first came from, or `share link` when they opened a shared `r/` link with no referring site (most chat apps send none). No IP address or exact device model is collected. The view count is also shown under each reel's caption.

## Run it
- Locally: `node serve.js` and open http://localhost:8000 (`node serve.js 8000 lan` to open it from a phone on the same Wi-Fi).
- Hosted: push the folder to GitHub Pages. GitHub limits each file to 100 MB and a Pages site to about 1 GB, so keep large collections elsewhere.

## Links
- `r/<folder>/`: share link for a collection, e.g. `https://suryarao.in/reels/r/gyoridavid/`
- `r/<folder>/<video name without extension>/`: share link for one reel (what the Share button sends)
- `#/<folder>?tag=xray`: only the reels with that hashtag

The `r/` pages are made by `build.js`. Chat apps and social sites don't run JavaScript or read anything after `#`, so these pages carry Open Graph tags (title, description, hashtags and a 1200x630 preview image from `posters/*.og.jpg`) for a rich preview, then send people straight into the player. The public address used in those tags defaults to `https://suryarao.in/reels/`; for another host run `node build.js --site=https://example.com/reels/`. WhatsApp and others cache previews, so a link shared before a change may keep its old preview for a while.

## Using it
- Swipe or scroll to move between reels; on desktop also use the arrow buttons or ↑/↓ keys. Space pauses, M toggles sound, L likes.
- Tap a video to pause, double-tap to like. Videos start muted (browsers require it), so tap the speaker for sound.
- Tap a hashtag under a video, or the # button, to filter. Filtered reels also auto-advance and repeat.
- No sign-in: each browser gets a random id so a like can be undone and you can delete your own comments. Your name for comments is remembered in the browser.
