# Versions and tests

What changed in each version of the kit, what has been tested and what has not. Read it when you want to know how far to trust a part of the kit; the setup does not need it.

## Versions

Each entry: what changed, then what it means for an existing board.

- **1.4.0, 2026-12-09, teams and people.** An optional list of teams adds a filter line under the header (Everyone, one pill per team, a Person list), applied to Today, ranked, All tasks, By person and Projects; Today, ranked can group by team; tables fold, sort and fit narrow windows; the sample gains three teams. Names match without case or spaces, and rows tied to nobody are hidden while a filter is on.
  A new optional Setup step, Teams. A board on 1.3.0 updates with "From 1.3.0 to 1.4.0" in `update.md`.
- **1.3.0, 2026-12-04, groups, sizes and checklists.** Today, ranked folds into groups by who waits (each colleague, Claude, You alone) with counts and total time; rows show a size (`2m` to `days`); a new card kind, `checklist`, holds a day's approvals of Claude's housekeeping; cards show when they were added and revised, with your comment on hover.
  The hourly job starts approved Claude work in the same run through one subagent that writes only to `drafts/`. A board on 1.2.0 updates with "From 1.2.0 to 1.3.0" in `update.md`.
- **1.2.0, 2026-12-03, one ranked list.** The top of the page is one list, Today, ranked, with tasks and cards together, two lines per row and tags for whose move it is. You reorder by drag or arrow keys; the next morning run reads your moves (`rankfeedback`) and adjusts. A Projects tab and an Ask Claude button on notes are new; the Now, Unblock others, Deadlines and Focus panels are gone.
  A board on 1.1.0 updates with the last section of `update.md`.
- **1.1.0, 2026-12-01, work starts at once.** `BRAIN.md` sorts each task into three lanes: Claude finishes it through a subagent and puts it on a card, a separate session takes work that ends in a pull request, and only your own work stays a card alone.
  Not yet tested on a fresh setup.
- **1.0.0, 2026-11-23, first release.** 40 automated tests in `tests/` (a GitHub workflow for Mac, Windows and Linux is included and has not run yet), UTF-8 on Windows, safer writes to `tasks.md` (a `.bak` backup before each import), a damaged job queue no longer wipes the record of filed notes, and `SECURITY.md`.
  Fixes came from an independent code review of the scripts and the page.
- **2026-11-23, setup asks which tools you use.** New questions 18 and 19 propose the usual Google setup or ask for work or personal use, Google or Microsoft, and the chat tool; meeting notes can be mailed, saved as files in a folder, or stay in a note-taker app. A tool Claude cannot read is named once and keeps its Setup step.
  Personal use skips the manager questions and runs the job twice a day.
- **2026-11-21, fixes from two test runs and the download path.** Safer Ask Claude prompt and note links, a 40-character limit on categories, `--help` fixes, and README and `setup.md` steps for unzipping on Windows, the macOS folder prompt and Python on a fresh Mac or Windows.
  A person who stops the first sitting early still gets the one offer of the hourly job.
- **2026-11-20, three releases in one day.** One pasted line starts the setup; the first sitting asks three questions and offers the calendar; the page welcomes you by name and a Setup button lists ten open steps; the page escapes every link address (an address copied from a mail could run script before).
  Limits rose for busy days (5 points per group in a meeting row, 8 per list, 8 cards in Now, 12 items per mail and chat sweep); file names went lower case. An earlier board takes these with the last section of `update.md`.
- **2026-11-18, day view.** The day view (Now, Unblock others, The day, Deadlines, Focus) replaced the Top three panel; drafted messages got a Copy button; the job checks the calendar hourly.
  A board from the first version updates with `update.md`.
- **2026-11-17, first version.**

## Tested and not tested

Every run so far was on the author's own Mac or in a sandbox, by Claude sessions answering from a written sheet or playing an invented person. No other person has run the setup, and no setup time for a person is known. Python 3.9.6 unless noted.

| Version or date | What ran | Not tested |
|---|---|---|
| 1.4.0, 2026-12-09 | 58 tests pass (six new); page scripts parse with `node --check`; the demo from `tools/preview.py --no-serve` served and driven in headless Chrome at 1280 and 390 pixels, light and dark, no console error and no sideways scroll. Team pills, the Person list, group by team, header text, hidden-rows line, keyboard use, reload and a deleted team all behaved. The table scrolled inside its box at 981 to 1066 pixels. Sample names checked against a list of real surnames. | The published page on claude.ai; a real board with 20 to 60 people; the job applying the Teams answer; a drag with a filter on; dark mode in a real window; `update.md` from 1.3.0 on any board. |
| 1.3.0, 2026-12-04 | 52 tests pass; demo in headless Chrome at 1280 and 390 pixels, light only. Eight rows in five groups with counts and totals, "~5h 24m" in the header, the checklist ("Apply all 3" becomes "Apply 2 of 3" after an untick), the arrow key swaps rows within a group, fold state written to storage. | Dark mode; the published page; Apply and Undo against a real database; a mouse or finger drag; fold state after reload; the job writing groups, sizes or checklists or starting a subagent; `update.md` from 1.2.0. |
| 1.2.0, 2026-12-03 | 46 tests pass; demo at 1280 and 390 pixels, light and dark, no console error. Ranked rows, in-place rows, tick, arrow keys, "Saved", Ask Claude note, Projects tab, welcome and Setup panel all worked. | The published page; a mouse or finger drag; the job writing `ranked` or reading `rankfeedback`; `update.md` from 1.1.0; the ranking rules on a real day. |
| 1.0.0, 2026-11-23 | 40 tests pass on Python 3.9.6 and 3.12, also in an ASCII-only locale. An independent review (Sonnet) ran every script with edge cases, simulated Windows cp1252 and rendered hostile text in headless Chrome: no script ran. A persona run with every connector and publish step simulated left no placeholder. | Safari before 16.4; the tests on Windows and Linux. |
| 2026-11-23, tool questions | Four persona runs, no connector calls: product manager on Google, operations lead on Microsoft 365 with transcripts in OneDrive, personal use, and a person who answers "skip". Two bugs fixed and rerun: the Setup button lost the Calendar, Mail and Chat steps when no connector existed, and "build it" skipped the hourly-job offer. | A real person; a real Microsoft 365 account (no Outlook, Teams or OneDrive connector existed in the directory searched on 2026-11-23). |
| 2026-11-22, demo on a weekend | Demo clock set to a Wednesday, a Friday, a Saturday, a Sunday and the nights before a clock change: right day each time, no script error. | None known. |
| 2026-11-21, download and public line | Two fresh sessions followed `setup.md` from a ZIP and from a clone on Linux (Python 3.14) up to publishing. A third found `setup.md` in two tool calls from the README line alone. | Publishing, the scheduled job and connectors. |
| 2026-11-20, three releases | Persona runs (senior manager, marketing manager, product manager, staff engineer, plus a fresh session from one line): a board built, a page published with 10 tasks and 5 cards, 13 imported tasks in a database, the welcome and Setup panel in light and dark. The link fix: an old page ran a script handler three times, the new one did not. The raised limit showed five points and "2 more". Scripts run on the sample and on malformed input. | The text changed after the senior manager run (calendar answer, questions after the summary, language) has not been run again; the copy-only board, time zone rule and a scheduled task created later. |
| 2026-11-18 | Scripts on the sample; the page through `tools/preview.py` at desktop and phone width, light and dark; two sessions followed the setup to a published page with no calendar. The first scheduled run stopped on a rule since removed; the corrected job filed a note, queued two cards and wrote the brief when followed by hand. | The start of the corrected job from the scheduler. |

## Not yet tested, by area

- Release 1.3.0 in use: the hourly job writing `size` by rule, `sub`, one checklist card a day, revised cards with `yourComments`, applying `skipped`, and starting one build subagent per run; the update from 1.2.0.
- Release 1.2.0 in use: the hourly job writing `ranked`, `short` and `actor`, learning from a day of drags, applying task cards and "(for Claude)" notes, and the update from 1.1.0.
- The automated tests on Windows and Linux, and on Python 3.13: so far they ran on a Mac only, with Python 3.9.6 and 3.12.
- The questions about your tools with a real person, and with a real Microsoft 365 account. No Outlook, Teams or OneDrive connector was found in the connector directory searched on 2026-11-23, so the Microsoft route was run with no connectors only.
- A person running the setup. Every run so far was a Claude session answering from a written sheet or playing a person, so no setup time for a person is known.
- The third release with a real calendar: the first day's meetings written by the setup, a Setup step finished by saying its sentence, and an answer typed on the page being applied by the hourly job.
- The interview one question at a time with a person answering.
- The setup text of the second release beyond the interview: the copy-only board, the time zone rule and a scheduled task created later have not been run.
- The new questions with their sources switched on: a calendar with the rule for which meetings count, and existing tasks read from a Google Doc, a Sheet or a tracker. A text file and a pasted sheet were imported in the persona runs.
- `tools/preview.py` removing its temporary folder when the preview server stops.
- A second account, and an account on another Claude plan.
- The download path on a Mac: macOS asking whether the Claude app may open `Downloads` or `Documents`, and what the setup says after the person declines.
- A Mac with no working Python: the window that offers Apple's command line developer tools, and the setup going on after the install.
- Windows: a ZIP file opened by double-click without being extracted, and the setup as a whole on Windows.
- The hourly-job offer to a person who stopped the first sitting early.
- The start of the corrected hourly job from the scheduler, and the permission questions of a first job run.
- Ask Claude on a newly set-up page.
- Gmail, Slack and Google Calendar as sources outside the author's own board.
- `update.md` on a board other than the author's own, where the same changes were made by hand.

## Known limits

- The page's own labels (Today, ranked, The day, Projects, the status names) are English only. Tasks, cards and the morning brief follow the language chosen in the setup.
- The hourly job's limits are instructions to Claude. What is enforced: the row check of `tasks.md`, the run lock, and the permissions the person gives to tools in the first run. Text from mail, chat and notes is treated as data by rule.
- Two runs of the job at the same time: a run refreshes its lock while it works, and a lock older than 45 minutes is taken over. The `finish` of one run removes whatever lock is there.
- The hourly job runs while the Claude app is open and the computer is awake; after a pause the app starts one catch-up run.

Every person, company, product and figure in `sample/` is invented.
