# More town stories — viral research + best script (rendered ep. 1: `lie_sink`)

_21 December 2026 · Engine: WSL `~/town-story-engine` (branch `clean-english`) · Render: GitHub Actions `render-split.yml` on fork `sahilstha0007/town-story-engine`_

## What the research says (21 Dec 2026)

- **The "huss" chant is dead; the rule-story format is not.** @larpniverse's 13 Nov 2026 clip hit ~106–113M plays, but weekly plays collapsed ~95% by 2–8 Dec (HUSS HERO 103M → 4.7M). Copying "huss" now gets called slop in day-one comments. Source: local pack `research/huss-huss-town/01,06` + Growthcurve teardown (9 Dec).
- **What still wins:** one rule in the first sentence, rule visibly firing at its peak in frame 1, named locals, 2–3 escalating examples, a turn where the rule bites the hero, twist/callback ending, no outro. Dec 20's most-viral compilation is still these: _The Knocker Copies Your Voice_ (31M), _You Get 1,000,000 Steps_ (37M), _If You Hug Someone You Swap Ages_, _everyone can see your lies_ (ItsGuestCap).
- **Length:** TikTok winners run 60–90 s; engine clips run faster/shorter. This episode is ~26 s of narration (13 beats) — watch its retention shape, lengthen the same way (more lies) if it holds.
- **Hook data:** winners speak at 0.0 s, first cut ~2.5 s, something changes every 1–3 s, subject big in frame, mute-readable.

## Episode 1 (staged + sent to GitHub Actions): `lie_sink`

**Rule:** every lie makes you sink. **Why this one:** proven viral rule (lies-visible compilations 30M+), and the engine already has the `sink` verb + belly girth + hole pit + `homework`/`controller` props, so frame 1 can be the rule firing (Niko slams into a cracked hole at 0.4 s, girth +0.38 passes the hook check).

**New R6 characters (built for these roles, no old cast):**

| id | role | recipe (`new_character.py` mix-and-match) |
|---|---|---|
| `niko` | the kid who lies about everything | like ben, skin brown, h1.05, hair/shirt/pants from ben/red/mia |
| `tara` | the honest best friend | like zoe, skin fair, h1.0, hair/shirt/pants from mia/mia/zoe |
| `msoka` | the teacher who catches every lie | like teacher, skin dark, h1.18, hair from grandma |

**Script (13 beats, ~26 s, target 26):**

> In this town, every lie makes you sink. Niko lied about everything. He told Tara his homework was done. It was not done. He sank to his knees. He told Tara he won the game last night. He had never even played. He told Ms. Oka he finished it last night. Ms. Oka asked one more question. Did you finish it at all, Niko? So Niko told the truth. He had not started it. He said sorry. He did his homework at lunch. Now Tara asks him easy questions every day. Do you ever lie? Niko said no. And down he went.

Ends on the sink = loops to frame 1. `make_video.py check lie_sink` → **0 problems** (hook, picture-words, collisions, camera all pass).

**Engine fix carried on the branch:** HEAD deleted `blender/props.py` but `sets.py` still calls its `place()` (school sets crash in CI). Branch restores that file and loads it by path in `_models()`. Without this, `render-split.yml` fails on `school_front`.

**Render:** branch `lie-sink-ep` on the fork → Actions → *Render split video*, `clip=lie_sink`, `target=26`, preview `540x960`/`samples 8` first; re-dispatch with defaults (`1080x1920`, `24`) for final.

## Episode 2 (staged + dispatched): `compliment_float`

**Rule:** every compliment you *give* makes that person float. **Research basis (21 Dec):** the compliment family is proven viral — _every compliment makes you TALLER_ 1.1M, _hat grows per compliment_ (FriendBob), _wings grow per compliment received_ — but all are receive-side. This flip (giver floats others, giver stays grounded) is the new angle. Also added the missing beats from the 25-most-viewed structure (FableClip, 2 Dec): roll call of examples → "but me" stake → public moment (whole park stops) → flip.

**New R6 cast:** `junio` (like ben, hair-from ben, shirt-from theo), `sana` (like mia, hair-from zoe, shirt-from mia), `odo` the park keeper (like teacher, hair-from gary, shirt-from principal). Hook: Sana floats 2.2 studs in the first 0.5 s. `check compliment_float` → **0 problems** (2 picture waivers for spoken "give/gave"). Runs: ep1 [#50851595039](https://github.com/sahilstha0007/town-story-render/actions/runs/50851595039), ep2 [#50854527141](https://github.com/sahilstha0007/town-story-render/actions/runs/50854527141) on `town-story-render` branch `lie-sink-ep` (preview 540×960).

## Voice rule (user, 21 Dec)

Funny pitched narrator: edge voice `en-US-AndrewNeural` with `voice.pitch = "+25Hz"` in `settings.json` (baked into each clip's committed `vo_raw.mp3`; CI reuses it). Any "huss" in a script is pronounced **"hass"** — enforced in `audio_tools/make_voice.py` (`re.sub(r"\bhuss\b","hass")` on the spoken text). Pitched-voice re-renders queued: ep1 run 50856917206, ep2 run 50856925474; waiter downloads to `videos/<clip>_pitched/out.mp4`.

## Backlog — ready to stage next (new characters each)

1. **Every yawn puts the nearest person to sleep** — park/cafeteria chain-reaction hook (one yawns, friend sleeps, …). Twist: hero yawns through his own exam snore. New cast: sleepy kid + two classmates. Verbs: `sleep`, faces.
2. **Every compliment makes you float** — hook: one "nice shoes" and the hero rises off the ground. Twist: the class compliments him into the ceiling during assembly. Verbs: `fly`, `land`.
3. **Say sorry and everyone steps back** — hook: hero apologises, the whole crowd steps back in a chain. Twist: he apologises his way out of trouble he caused. Verbs: `backwards`, crowd.
4. **Everyone copies your last move** — hook: hero waves, the whole park waves 2 s later (`followers` loop). Twist: he picks his nose. Verbs: `followers`, `wave`.

Each follows the same shape: rule in line 1, peak-action hook, 3 escalating examples, turn, callback last line.
