# Work task board kit

A private task board that Claude keeps for you. You open one page in the morning and see what waits on you today, who you meet and what to raise with each person, and the decisions Claude has already prepared for your yes or no. This folder is the kit that builds your own copy. Claude sets it up by asking you questions; you write no code and need no technical knowledge.

![The board in a desktop browser: two reminders to read first, then Today, ranked: seven rows, each a short title with its reason below and who acts, the project and the date on the right.](docs/img/board-desktop.png)

Every person, company and figure in the picture is invented. See the same sample in your browser, with nothing to install: https://danielercohen.github.io/ai-pm/toolkit/work-task-board-demo/

## Set it up

**You need:** the Claude desktop app with the Code tab, signed in; Python 3.9 or later (the setup checks it); optionally your calendar, mail and chat connected to Claude. [Full list below.](#what-is-checked-for-you)

1. Download the kit: on this repository's page press **Code**, then **Download ZIP**, and double-click the ZIP file so you have the folder `work-task-board-main`. On Windows, right-click the ZIP file and choose **Extract All** instead; a double-click only opens it. Leaving it in your Downloads folder is fine. If you use git, clone the repository instead.
2. In the Claude desktop app, open the Code tab, start a new session (**+ New**), choose a folder for it (your Documents folder is fine; Claude makes its own folders inside) and paste this one line:

> Read setup.md in the work-task-board folder I downloaded and set up my work board. Interview me first, one question at a time, and build nothing until I confirm your summary.

On a Mac, the app may ask whether Claude can open your Downloads or Documents folder: choose **Allow**, or Claude cannot read the kit. If you declined, switch it on in System Settings, Privacy & Security, Files and Folders, under Claude, and paste the line again.

When Claude cannot find the folder, it says so and stops. Paste the line again with the folder's full path in place of "the work-task-board folder I downloaded". To get a folder's path on a Mac, right-click the folder in Finder, hold the Option key and choose **Copy "<folder name>" as Pathname**. On Windows, right-click the folder and choose **Copy as path** (on Windows 10, hold Shift while you right-click).

What happens after you paste it:

1. Claude finds the kit folder and works from it. When the kit sits in a git repository, Claude copies it to a working folder first, so the repository stays as it is.
2. It asks four questions (your name, which tools you use, what the board is for, how you want to start) and offers one connection, your calendar, so your page shows today's meetings from the start. You can stop at any point: say "that's enough" and it goes on with what you gave and the usual choice for the rest.
3. It reads back what it will build. Nothing is built until you confirm that list.
4. It builds your board folder and your private page, then asks once more before it switches on the hourly job.
5. Your page welcomes you by name. Its **Setup** button lists what is still open, such as your mail, your chat, the people you work with and your limits, and how to add each one when you want it.

To look before you answer anything, ask Claude to "show me the sample board first". It opens the invented sample on your own computer and publishes nothing.

So far only the author's own Claude sessions have run this setup. No other person has. `versions-and-tests.md` lists what each test covered.

## What you get

- **One page that follows your day.**
  - At the top: the reminders to read first, then **Today, ranked**, one list of what to do now, tasks and decisions together. Each row is a short title with a subtitle and its size.
  - Rows fold into groups by who waits (one per colleague, one for Claude, one for you alone), each with its count and total time. The list header shows the time for the whole day.
  - A row opens in place. Drag it to reorder within its group, and the next morning's ranking learns from the move.
  - Below: **The day** (one row per calendar meeting, with what you owe, what to ask and what to decide together), every task grouped and searchable, and a **Projects** tab with each project's state.
- **Teams and people.** Name the teams you work with (an optional Setup step) and a line under the header filters the whole page to one team or one person, with a count on each; Today, ranked can group its rows by team instead of by person. It stays useful with dozens of people.
- **Decisions prepared for you.** Each one arrives as a card: a drafted message, a comparison table, bars, free time slots or a plain question, with a recommendation. You pick an option and press Send. Claude's own housekeeping comes as one checklist a day: untick what you do not want and press Apply. A card Claude reworked after your comment says so, with your words on hover.
- **A task list in plain text.** One table in a file called `tasks.md`, in your own notes folder. The page shows a copy of it. Each task opens to a description, the last decision, its history and its sources. You change a field there and it saves; a note marked **Ask Claude** becomes work for the next run.
- **An Ask Claude box on the page.** You add, change or close a task by writing one sentence.
- **An hourly job on your computer.**
  - It files your meeting notes (by default the notes Gemini mails after a Google Meet call).
  - It reads your mail and chat (Gmail and Slack by default) twice a day for requests and promises, and checks your calendar.
  - It applies the answers you gave on the page and writes the morning's page.
  - When you approve work Claude can do, it starts that work in the same run and brings the result back as a card.
  - It never sends, posts or publishes. A message you approve goes out from your next chat with Claude, or stays a text for you to copy when you prefer to send everything yourself.
  - It runs while the Claude app is open and your computer is awake.
- **A rules file in your words.** `BRAIN.md` holds how Claude works for you: prepare first, ask second, and never act on the list you set without your yes. The setup writes it from your answers. You can change it at any time.

## What is checked for you

You do not have to check any of this yourself. The setup tests each item on your computer and tells you in one line what it found.

| What the board uses | In plain words | If it is missing |
|---|---|---|
| Claude Code in the Claude desktop app, signed in | The app you paste the line into | The setup cannot start |
| A page with its own data store | Claude can publish a private page on claude.ai that only you can open (Claude calls it an artifact) and that keeps your tasks in a small database | The setup stops and says so; the board cannot work |
| Ask Claude on the page | The page's permission to call Claude | The page shows a New task button instead; the rest works |
| A scheduled task | A prompt Claude Code runs by itself at set times | You start the job by saying "run the board job" |
| Python 3.9 or later | The language the kit's small scripts are written in; Claude runs them for you | On a Mac without it, macOS offers to install Apple's command line developer tools, which include it: choose Install, then Agree, and tell Claude when it has finished. On Windows, install it from python.org before you start, and tick "Add python.exe to PATH" in the installer. Otherwise the setup stops and tells you what to install |
| Your calendar, mail and chat connected to Claude (Google Calendar, Gmail and Slack by default) | The links (connectors) that let Claude read them; the setup asks which tools you use and tells you which ones Claude cannot read yet; you switch them on in the Claude app under Customize, then Connectors | Each one switches on a part of the job; the board works without them, and the meeting rows at the top stay empty without the calendar |

## What stays private

Your tasks, notes, cards and morning page live in your own notes folder and in your own private page. The kit folder holds none of it, so it can be shared as it is.

What a connector reads goes to Claude, like anything you paste into a chat. Check your company's AI and data policy before you connect a work account. The rules the job follows are on the [board's page](https://danielercohen.github.io/ai-pm/toolkit/work-task-board.html#work-account-h) under "Before you connect work mail or chat".

## What is in the folder

| Item | What it is for |
|---|---|
| [setup.md](setup.md) | The instructions Claude follows to build your board: a first sitting of four questions and one connection, the full list of 19 questions, and the later steps behind the page's Setup button |
| [update.md](update.md) | For a board that already exists: the instructions Claude follows to bring it to this version of the kit |
| [versions-and-tests.md](versions-and-tests.md) | What changed in each version, what has been tested and what has not |
| [board/](board/README.md) | The page, the script that keeps the page and `tasks.md` in step, and the template of the rules file |
| [job/](job/README.md) | The template of the hourly job and its two helper scripts |
| [skill/](skill/README.md) | The template of a "sync the board" command for when you edit `tasks.md` by hand |
| [docs/](docs/README.md) | The formats of a task row, a task summary, a card and the morning page, and three pictures of the board |
| [sample/](sample/README.md) | Thirteen invented tasks, eight cards, three teams and one invented day, to try the board before you use your own data |
| `tools/` | `preview.py` shows the page on your own computer and publishes nothing; `load_sample.py` copies the sample into a board folder with its dates moved to today |
| `tests/` | The automated checks of the scripts, the page's code and the templates. Run them in the kit folder with `python3 -m unittest discover -s tests` |
| [SECURITY.md](SECURITY.md) | How to report a security problem, and what the kit does with your data |
| `LICENSE` | MIT |

## Report a problem

Open an issue on this repository with the form **Something did not work**, and leave out your own tasks and mail. A security problem goes through **Security**, then **Report a vulnerability**, as [SECURITY.md](SECURITY.md) says.

How the author uses the board and why he built it: https://danielercohen.github.io/ai-pm/toolkit/work-task-board.html
