# Khadya Disha (खाद्य दिशा)

EY Techathon 7.0, Problem Statement 3: a voice-first Government Interface Navigator for one journey, **a new FSSAI food registration or licence**.

A small food business owner talks in Hindi, Hinglish or English. The app works out which route the official documents point to, shows the clause behind it, checks documents and requirements, and prepares a mock form or a clarification letter. It never submits anything and never claims an approval.

**Live demo: https://saharshkumar7.github.io/khadya-disha/** (open in Chrome or Edge to use the microphone)

The live demo has no server. The same Python rules engine runs inside your browser with Pyodide, so what you type stays on your device. Speech goes to the browser's own speech service. The live demo reads only the sample documents; the installed version reads your own photos and PDFs.

## Run it

```powershell
python -m pip install -r requirements.txt
```
```powershell
python -X utf8 -m app
```

Open http://127.0.0.1:8765 in **Chrome or Edge** (they provide speech input). Pick a story under "Demo chalayein", or tap Boliye and talk.

## What to show the judges

| Problem statement requires | Demo | What happens |
|---|---|---|
| Changed fact that changes the route | Sunita's pickles | A document shows ₹2.2 crore against the ₹90 lakh she said. The app stops, asks, and Registration becomes State Licence |
| Missing document | Sunita's pickles, Small caterer | Layout plan, water test report |
| Requirement not met | Sunita's pickles, Chaat cart | Home kitchen opening into the living area is fine for Registration but not on the licence route |
| Ambiguous condition | Herbal health mix, Bakery near the limit | Product class unclear; turnover "around 1.5 crore" |
| Needs the authority or a person | Herbal health mix, Small caterer | Clarification letter with the exact question and clauses |

## How it works

```
speech / typing / document
   -> app/extract.py, numbers.py, documents.py   propose facts, each with the words it came from
   -> app/dialogue.py                            confirms, spots conflicts and changes, asks the next useful question
   -> app/engine.py                              fixed rules over app/data/kob.json decide the route
   -> app/requirements.py                        applicable / conditional / inapplicable / unresolved
   -> app/pack.py                                decision pack, mock form, clarification letter, audit
```

- **Rules and language are separate.** No language model takes part in the decision. Same facts, same answer.
- **Turnover is a range.** "1 se 2 crore" is only settled if every point in it gives the same route.
- **Every claim has a clause.** `app/data/sources.json` holds the quotes. `tools/verify_sources.py` checks them against the PDFs in `official_sources/`: 71 match word for word, 7 come from a scanned order and were transcribed by eye, 1 is the helpdesk contact from the portal.
- **Official documents can disagree.** For caterers and grain mills, the 13 March 2026 order and the later FoSCoS table point to different routes. The app follows the later, more specific table and says the point must be confirmed.
- **Optional AI fallback** (`app/llm.py`, off by default). With `KHADYA_LLM=1`, the `anthropic` package and credentials, Claude may restate a sentence the built-in code cannot read. The user must confirm it, and it cannot touch the route.

`tools/build_site.py` builds the live demo into `docs/`, which GitHub Pages serves. `web/` holds the two small files that replace the server there.

## Evidence

Run `python -X utf8 -m unittest discover -s tests` (43 tests) and `python -X utf8 eval/run_eval.py [--fresh]`. Results are saved in `eval/`.

| Set | Phrases understood | Correct route | Confidently wrong route |
|---|---|---|---|
| Set 1, first run | 54 / 62 | 32 / 32 | 0 |
| Set 2, first run (written after fixing set 1) | **35 / 43** | **11 / 12** | **0** |
| Both sets after fixes | 104 / 105 | 44 / 44 | 0 |
| Both sets after fixes, with simulated mishearing | | 218 / 220 | 0 |
| Baseline: turnover table only | | 18 / 44 | |
| Baseline: limits from before April 2026 | | 15 / 44 | |

**Quote the Set 2 first-run figures**: they are the only ones from data the code had never been adjusted to. Before the fixes, simulated mishearing on set 1 gave 5 confidently wrong routes in 160 runs. The expected answers and both sets were written by the same author as the code.

**Speed:** median about 2 ms per turn on the server. Reading a photo takes about 4 seconds, or about 10 when a figure needs a second pass.

**Cost per case:** no paid API is used by default, so the software cost is hosting only. The optional Claude fallback would cost roughly half a US cent per unclear sentence (estimate: about 400 input and 150 output tokens at $4 / $20 per million). A paid speech service would be the main cost at scale; get a current quote before presenting a figure.

## Speech accuracy

Recorded voices were played into Chrome's own recogniser, the one the app uses. No microphone was involved. See the charts at http://127.0.0.1:8765/speech-test.

**Real people** (word errors, lower is better; their sentences are not about food licences)

| Recordings | Word errors, lenient (95% range) | Strict | Clips |
|---|---|---|---|
| Hindi, clean * | 13.1% (10.7 to 16.0) | 16.8% | 80 |
| Hindi, kitchen noise at 10 dB * | 13.3% (10.6 to 16.4) | 16.4% | 41 |
| Hindi-English mixed, clean | 41.0% (33.0 to 49.4) | 61.1% | 80 |

\* Measured before the pause fix below. Not repeated.

**Synthetic voices** speaking our 24 business sentences (2 female computer voices), scored on whether the app understood every fact

| Condition | Understood (95% range) | Asked again | Wrong meaning |
|---|---|---|---|
| Clean | 48 / 48 (92.6 to 100.0%) | 0 | 0 |
| Kitchen noise, 10 dB | 44 / 48 (80.4 to 96.7%) | 2 | 2 |
| Loud kitchen noise, 5 dB | 42 / 48 (75.3 to 94.1%) | 4 | 2 |

**The pause fix.** Chrome's normal mode stops at the first pause and drops the rest. `static/listen.js` keeps listening until there is a real silence. On the same 77 mixed clips, the share of words that came through rose from 92% to 98%, and from 80% to 94% on clips under 5 seconds. Word errors fell only from 41.6% to 40.2%, which could be chance: Chrome still mishears many technical words. On the synthetic sentences, "understood" went from 48, 43 and 40 out of 48 to 48/48, 44/48 and 42/48 (clean, noise, loud noise). The cost is a slightly longer wait after you stop talking.

The very first clean synthetic score was 46 / 48. Both misses were one bug: Chrome writes "साढ़े सात लाख" as "7:30 लाख", like a clock time. It was fixed using this set, so these are not untouched-data figures.

What to know before quoting these:

- **Synthetic voices are cleaner than people.** Always call them synthetic. Only the Hindi and mixed rows are real speakers.
- **The mixed set is hard:** software tutorials full of computer terms, so it is not a forecast for food-business Hinglish.
- **Wrong meanings** that remain are misheard amounts and a lost "except the layout plan". By voice, the app reads every amount back, and repeats "all ready" back, and waits for a yes.
- The lenient measure treats 90 and नब्बे, or "turnover" and टर्नओवर, as the same word, and forgives near matches across scripts. The strict one compares exact spelling.
- The noisy Hindi run was stopped early, so that row has fewer clips.
- Earlier runs are kept in `eval/speech/before_pause_fix` and `second_attempt`.
- Files named `hinglish_heard.jsonl` contain openSLR 104 transcripts and are shared under CC BY-SA 4.0.
- The kitchen noise is computer-made and mixed in digitally. Room echo and distance from the microphone were not tested.

Repeat it: `tools/get_fleurs.py`, `tools/get_hinglish.py`, then `eval/run_speech.py <set>` and `eval/speech_report.py`. Sources: Google FLEURS (CC BY 4.0), openSLR 104 / MUCS 2021 (CC BY-SA 4.0), HeyGen voices. Audio is not kept in the project's git files. The same page can also score live speakers.

## Look and feel

Indian pickle labels: mango yellow, leaf green, chilli red, with Baloo 2 and Mukta (both by Ek Type, SIL Open Font License, stored in `static/fonts`). The three jars stand for the three licence levels, and the full jar is the applicant's. v0 and Dribbble were used for direction only; no template or artwork was copied.

## Limits, stated plainly

- **Live microphone use is not measured.** The speech figures come from recordings, and the business sentences were spoken by computer voices.
- **Privacy:** Chrome sends audio to Google's speech service. Documents are read on this computer and not stored; ID numbers are masked. Sessions live in memory and disappear when the server stops.
- **Spoken replies need a Hindi voice** on the device. Without one, replies are text only.
- **Document photos** are read with the OCR built into Windows, tested on generated samples, English text only. On other systems, use PDFs with text or tick the checklist by hand.
- **Languages:** Hindi, Hinglish, English only.
- **The base regulations are a 2017 compendium.** The 2026 changes are layered on top, but amendments in between may be missing. Check hygiene, timeline and annual-return clauses against the latest text.
- **Out of scope, sent to a person:** existing licence holders, star hotels, mid-day meal and anganwadi units, modifications.
- **The AI fallback has not been run against the live API**, only against a stand-in.
- Rules were read on 13 December 2026. If FSSAI updates the table, edit `app/data/kob.json` and `sources.json`, then re-run the tests.

All businesses, people and sample documents are fictional.
