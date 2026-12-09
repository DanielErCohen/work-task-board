"""Tests for the Work Task Board kit. Standard library only.

Run from the repo root:  python -m unittest discover -s tests -v

Every test works in a fresh temporary folder and never writes inside the repo.
"""
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parent.parent
SYNC = REPO / "board" / "sync_tasks.py"
PRECHECK = REPO / "job" / "scripts" / "hourly_precheck.py"
EFFICIENCY = REPO / "job" / "scripts" / "efficiency_report.py"
LOAD_SAMPLE = REPO / "tools" / "load_sample.py"
PREVIEW = REPO / "tools" / "preview.py"
PAGE = REPO / "board" / "tasks-board.html"
FIXED_DATE = "2026-03-10"
NODE = shutil.which("node")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(str(path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def env():
    e = dict(os.environ)
    e.pop("BOARD_CONFIG", None)
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    e["PYTHONIOENCODING"] = "utf-8"
    e["PYTHONUTF8"] = "1"
    return e


def run(script, *args, cwd):
    """Run a kit script with this Python; returns the CompletedProcess (text, utf-8)."""
    return subprocess.run([sys.executable, "-B", str(script), *map(str, args)], cwd=str(cwd), env=env(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", timeout=120)


def task_rows(tasks_md):
    return [l for l in read(tasks_md).split("\n") if re.match(r"^\| T\d+ \|", l)]


def repo_snapshot():
    out = set()
    for p in REPO.rglob("*"):
        if ".git" in p.relative_to(REPO).parts:
            continue
        out.add(p.relative_to(REPO).as_posix())
    return out


class TempBoard(unittest.TestCase):
    """Base class: a fresh temp folder per test, with the repo's file list checked before and after."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="board-test-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.before = repo_snapshot()
        self.addCleanup(self._repo_untouched)

    def _repo_untouched(self):
        self.assertEqual(repo_snapshot(), self.before, "a test wrote inside the repo")

    def board(self, name="board", shift=True):
        folder = self.tmp / name
        folder.mkdir(parents=True)
        args = [folder, "--date", FIXED_DATE] if shift else [folder, "--no-shift"]
        r = run(LOAD_SAMPLE, *args, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return folder


class SampleBoardTests(TempBoard):
    def check_board(self, folder):
        r = run(SYNC, "check", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = run(SYNC, "stale", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.split(":", 1)[-1].strip(), "none", "stale printed: " + r.stdout)
        r = run(SYNC, "export", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        docs = sorted((folder / "board" / "out" / "docs").glob("T*.json"))
        self.assertEqual(len(docs), len(task_rows(folder / "tasks.md")))
        self.assertGreater(len(docs), 0)
        for d in docs:
            self.assertEqual(json.loads(read(d))["id"], d.stem)

    def test_01_shifted_sample_checks_and_exports(self):
        self.check_board(self.board(shift=True))

    def test_01_unshifted_sample_checks_and_exports(self):
        folder = self.board(shift=False)
        self.assertEqual(read(folder / "tasks.md"), read(REPO / "sample" / "tasks.md"))
        self.check_board(folder)

    def test_01_shift_moves_dates_to_target_day(self):
        folder = self.board()
        brief = json.loads(read(folder / "state" / "brief-today.json"))
        self.assertEqual(brief["date"], FIXED_DATE)

    def test_08_space_and_non_ascii_folder_name(self):
        self.check_board(self.board(name="Mi tablero é ü 日本 board"))


class RoundTripTests(TempBoard):
    def test_02_import_changes_only_the_edited_row(self):
        folder = self.board()
        self.assertEqual(run(SYNC, "export", cwd=folder).returncode, 0)
        docs = folder / "board" / "out" / "docs"
        before = read(folder / "tasks.md").split("\n")
        target = docs / "T003.json"
        doc = json.loads(read(target))
        self.assertNotIn(doc["status"], ("Done", "Abandoned"))
        new_status = "Postponed" if doc["status"] != "Postponed" else "In Progress"
        doc.update(title="Renamed by the page test", status=new_status, dirty=True, editedFields=["title", "status"])
        inbox = self.tmp / "inbox"
        inbox.mkdir()
        write(inbox / "T003.json", json.dumps(doc, ensure_ascii=False))
        r = run(SYNC, "import", inbox, cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("T003", r.stdout)
        after = read(folder / "tasks.md").split("\n")
        self.assertEqual(len(before), len(after))
        diff = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
        self.assertEqual(len(diff), 1, "expected exactly one changed line, got %s" % diff)
        self.assertTrue(after[diff[0]].startswith("| T003 |"))
        self.assertIn("| Renamed by the page test |", after[diff[0]])
        self.assertIn("| " + new_status + " |", after[diff[0]])
        self.assertEqual(run(SYNC, "check", cwd=folder).returncode, 0)

    def test_02_clean_documents_are_ignored(self):
        folder = self.board()
        self.assertEqual(run(SYNC, "export", cwd=folder).returncode, 0)
        before = read(folder / "tasks.md")
        r = run(SYNC, "import", folder / "board" / "out" / "docs", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(read(folder / "tasks.md"), before)

    def test_02_check_rejects_nine_cells(self):
        folder = self.board()
        text = read(folder / "tasks.md").rstrip("\n")
        write(folder / "tasks.md", text + "\n| T099 | Nine cells only | Not started | Low | general | | notes | 2026-03-10 | 2026-03-10 |\n")
        r = run(SYNC, "check", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("T099", r.stdout + r.stderr)

    def test_02_check_rejects_bad_date(self):
        folder = self.board()
        text = read(folder / "tasks.md").rstrip("\n")
        write(folder / "tasks.md", text + "\n| T099 | Bad due date | Not started | Low | general | 2026-13-45 | notes | 2026-03-10 | 2026-03-10 | |\n")
        r = run(SYNC, "check", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("T099", r.stdout + r.stderr)
        self.assertNotEqual(run(SYNC, "export", cwd=folder).returncode, 0)


class JobScriptTests(TempBoard):
    def test_03_start_lock_finish(self):
        folder = self.board()
        r = run(PRECHECK, "start", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("BUSY", r.stdout)
        self.assertIsInstance(json.loads(r.stdout), dict)
        self.assertTrue((folder / "state" / "run.lock").exists())
        again = run(PRECHECK, "start", cwd=folder)
        self.assertIn("BUSY", again.stdout)
        fin = run(PRECHECK, "finish", cwd=folder)
        self.assertEqual(fin.returncode, 0, fin.stdout + fin.stderr)
        self.assertFalse((folder / "state" / "run.lock").exists())
        third = run(PRECHECK, "start", cwd=folder)
        self.assertNotIn("BUSY", third.stdout)
        self.assertIsInstance(json.loads(third.stdout), dict)

    def test_03_seen_and_filed(self):
        folder = self.board()
        r = run(PRECHECK, "seen", "doc-a", "doc-b", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout.split(), ["doc-a", "doc-b"])
        r = run(PRECHECK, "filed", "doc-a", "2026-03-10_note.md", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = run(PRECHECK, "seen", "doc-a", "doc-b", cwd=folder)
        self.assertEqual(r.stdout.split(), ["doc-b"])

    def test_03_efficiency_report_prints_json(self):
        folder = self.board()
        run(PRECHECK, "start", cwd=folder)
        run(PRECHECK, "finish", cwd=folder)
        for args in ([], ["30"]):
            r = run(EFFICIENCY, *args, cwd=folder)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIsInstance(json.loads(r.stdout), dict)


class PreviewAndPageTests(TempBoard):
    def build_preview(self):
        out = self.tmp / "site"
        r = run(PREVIEW, "--no-serve", "--out", out, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((out / "index.html").is_file())
        return out / "index.html"

    def test_04_preview_writes_index_html(self):
        index = self.build_preview()
        html = read(index)
        self.assertIn("<script", html)
        # the page itself is embedded in the preview
        marker = re.search(r"<title>(.*?)</title>", read(PAGE), re.S)
        if marker:
            self.assertIn(marker.group(1).strip(), html)
        self.assertGreater(len(html), len(read(PAGE)) // 2)

    # preview.py reads the page and writes index.html as UTF-8 whatever the platform default is.
    def test_04_preview_under_non_utf8_default_encoding(self):
        e = env()
        e.update(PYTHONUTF8="0", PYTHONCOERCECLOCALE="0", LC_ALL="C", PYTHONIOENCODING="ascii:replace")
        out = self.tmp / "site-legacy"
        r = subprocess.run([sys.executable, "-B", str(PREVIEW), "--no-serve", "--out", str(out)], cwd=str(self.tmp), env=e,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        page = read(PAGE)
        sample = next(c for c in page if ord(c) > 127)
        self.assertIn(sample, read(out / "index.html"))

    def js_scripts(self, html):
        found = []
        for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", html, re.S | re.I):
            attrs, body = m.group(1), m.group(2)
            if re.search(r"\bsrc\s*=", attrs, re.I):
                continue
            t = re.search(r"\btype\s*=\s*[\"']?([^\"'\s>]+)", attrs, re.I)
            if t and t.group(1).lower() not in ("text/javascript", "application/javascript", "module"):
                continue
            if body.strip():
                found.append((body, bool(t and t.group(1).lower() == "module")))
        return found

    def node_check(self, html, label):
        scripts = self.js_scripts(html)
        self.assertGreater(len(scripts), 0)
        for n, (body, is_module) in enumerate(scripts):
            f = self.tmp / ("%s-%d.%s" % (label, n, "mjs" if is_module else "js"))
            write(f, body)
            r = subprocess.run([NODE, "--check", str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(r.returncode, 0, "%s script %d: %s" % (label, n, r.stderr))

    @unittest.skipUnless(NODE, "node is not on PATH")
    def test_07_page_scripts_parse(self):
        self.node_check(read(PAGE), "page")

    @unittest.skipUnless(NODE, "node is not on PATH")
    def test_07_preview_scripts_parse(self):
        self.node_check(read(self.build_preview()), "preview")


def new_row(tid="T099", title="Added by test", notes="notes"):
    return "| %s | %s | Not started | Low | general | | %s | 2026-03-10 | 2026-03-10 | |" % (tid, title, notes)


def append_row(folder, row):
    text = read(folder / "tasks.md").rstrip("\n")
    write(folder / "tasks.md", text + "\n" + row + "\n")


def inbox(tmp, *docs):
    d = Path(tmp) / "inbox"
    d.mkdir(exist_ok=True)
    for doc in docs:
        write(d / (doc["id"] + ".json"), json.dumps(doc))
    return d


class SyncSafetyTests(TempBoard):
    def test_02_import_rejects_empty_title_for_a_new_task(self):
        folder = self.board()
        before = read(folder / "tasks.md")
        r = run(SYNC, "import", inbox(self.tmp, {"id": "T050", "isNew": True, "dirty": True, "title": "   ", "status": "Not started"}), cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("T050", r.stdout)
        self.assertIn("empty title", r.stdout)
        self.assertEqual(read(folder / "tasks.md"), before)
        self.assertEqual(run(SYNC, "check", cwd=folder).returncode, 0)

    def test_02_import_keeps_old_title_when_edit_is_empty(self):
        folder = self.board()
        run(SYNC, "export", cwd=folder)
        doc = json.loads(read(folder / "board" / "out" / "docs" / "T003.json"))
        old_title = doc["title"]
        doc.update(title="  ", priority="Low", dirty=True, editedFields=["title", "priority"])
        r = run(SYNC, "import", inbox(self.tmp, doc), cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("title is empty", r.stdout)
        self.assertEqual(run(SYNC, "check", cwd=folder).returncode, 0)
        row = [l for l in task_rows(folder / "tasks.md") if l.startswith("| T003 |")][0]
        self.assertIn("| " + old_title + " |", row)

    def test_03_check_fails_on_a_row_with_leading_whitespace(self):
        folder = self.board()
        append_row(folder, "  " + new_row("T098"))
        r = run(SYNC, "check", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("leading whitespace", r.stdout)
        self.assertRegex(r.stdout, r"line \d+")
        self.assertNotEqual(run(SYNC, "export", cwd=folder).returncode, 0)

    def test_04_export_refuses_summaries_state_and_foreign_folders(self):
        folder = self.board()
        summary = folder / "summaries" / "T001.json"
        before = read(summary)
        for target in ("summaries", "state"):
            r = run(SYNC, "export", "--out", target, cwd=folder)
            self.assertNotEqual(r.returncode, 0, target)
            self.assertIn("export refused", r.stdout + r.stderr)
        self.assertEqual(read(summary), before)
        mixed = folder / "mixed"
        mixed.mkdir()
        write(mixed / "notes.txt", "mine")
        write(mixed / "T777.json", "{}")
        r = run(SYNC, "export", "--out", "mixed", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(read(mixed / "T777.json"), "{}")
        self.assertEqual(run(SYNC, "export", "--out", "fresh", cwd=folder).returncode, 0)
        self.assertEqual(run(SYNC, "export", "--out", "fresh", cwd=folder).returncode, 0)

    def test_05_import_keeps_a_backup_and_leaves_no_temp_file(self):
        folder = self.board()
        run(SYNC, "export", cwd=folder)
        before = read(folder / "tasks.md")
        doc = json.loads(read(folder / "board" / "out" / "docs" / "T003.json"))
        doc.update(title="Backup test", dirty=True, editedFields=["title"])
        self.assertEqual(run(SYNC, "import", inbox(self.tmp, doc), cwd=folder).returncode, 0)
        self.assertEqual(read(folder / "tasks.md.bak"), before)
        self.assertEqual([p.name for p in folder.glob("tasks.md.*.tmp")], [])

    def test_05_plan_warns_about_unimported_page_edits(self):
        folder = self.board()
        run(SYNC, "export", cwd=folder)
        board_copy = self.tmp / "boardcopy"
        shutil.copytree(str(folder / "board" / "out" / "docs"), str(board_copy))
        doc = json.loads(read(board_copy / "T002.json"))
        doc.update(title="Edited on the page", dirty=True, editedFields=["title"])
        write(board_copy / "T002.json", json.dumps(doc))
        r = run(SYNC, "plan", board_copy, cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("warning: T002", r.stdout)
        self.assertIn("import first", r.stdout)

    def test_06_import_fails_when_the_folder_is_missing(self):
        folder = self.board()
        before = read(folder / "tasks.md")
        r = run(SYNC, "import", self.tmp / "no-such-folder", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not found", r.stdout + r.stderr)
        self.assertEqual(read(folder / "tasks.md"), before)

    def test_06_import_does_not_recreate_a_task_missing_from_tasks_md(self):
        folder = self.board()
        before = read(folder / "tasks.md")
        r = run(SYNC, "import", inbox(self.tmp, {"id": "T077", "dirty": True, "title": "Ghost", "status": "Done", "editedFields": ["status"]}), cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("skipped T077", r.stdout)
        self.assertEqual(read(folder / "tasks.md"), before)

    def test_10_check_fails_on_a_poc_with_a_full_stop(self):
        folder = self.board()
        append_row(folder, new_row("T097", notes="RACI: A. POC: Dr. Jane Smith. 2026-03-09 call: agreed."))
        r = run(SYNC, "check", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("full stop", r.stdout)
        self.assertIn("T097", r.stdout)

    def test_10_poc_without_full_stops_passes(self):
        folder = self.board()
        append_row(folder, new_row("T097", notes="RACI: A. POC: Dr Jane Smith. 2026-03-09 call: agreed."))
        self.assertEqual(run(SYNC, "check", cwd=folder).returncode, 0)


class JobRobustnessTests(TempBoard):
    def test_07_malformed_card_is_skipped_by_start(self):
        folder = self.board()
        write(folder / "state" / "confirm-queue" / "bad.json", "[1]")
        r = run(PRECHECK, "start", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIsInstance(json.loads(r.stdout), dict)
        self.assertIn("bad.json", r.stderr)

    def test_07_corrupt_processed_json_is_not_overwritten(self):
        folder = self.board()
        write(folder / "state" / "processed.json", '{"a": 1,')
        r = run(PRECHECK, "filed", "doc-z", "n.md", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(read(folder / "state" / "processed.json"), '{"a": 1,')

    def test_07_naive_last_sweep_time_is_read_as_utc(self):
        folder = self.board()
        write(folder / "state" / "hourly-run.json", json.dumps({"last_sweep_at": "2026-03-10T08:00:00"}))
        r = run(PRECHECK, "start", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIsInstance(json.loads(r.stdout), dict)

    def test_07_a_crash_after_the_lock_releases_it(self):
        folder = self.board()
        write(folder / "state" / "hourly-run.json", json.dumps({"last_run_date": 5}))
        r = run(PRECHECK, "start", cwd=folder)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((folder / "state" / "run.lock").exists())

    def test_08_efficiency_report_skips_bad_lines_and_cards(self):
        folder = self.board()
        state = folder / "state"
        good = json.dumps({"at": "2026-03-10T08:00:00+00:00", "seconds": 5})
        write(state / "run-log.jsonl", "garbage\n\n" + good + "\n[1]\n" + good + "\n")
        write(state / "confirm-queue" / "list.json", "[1]")
        write(state / "confirm-queue" / "opts.json", json.dumps({"id": "o", "createdAt": "2026-03-10T08:00:00Z", "answer": "confirm", "options": ["x"]}))
        write(state / "confirm-queue" / "origin.json", json.dumps({"id": "p", "createdAt": "2026-03-10T08:00:00Z", "origin": 3}))
        r = run(EFFICIENCY, "36500", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["runs"], 2)
        self.assertEqual(out["run_log_lines_skipped"], 2)
        self.assertEqual(out["cards_skipped_as_malformed"], 3)


class PreviewHardeningTests(TempBoard):
    def test_09_html_comment_opener_in_data_is_escaped(self):
        folder = self.board()
        append_row(folder, new_row("T096", "Comment <!-- <script> test", "note with <!-- <script> and </script> inside"))
        r = run(PREVIEW, "--data", folder, "--no-serve", "--out", self.tmp / "site", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = read(self.tmp / "site" / "index.html")
        self.assertNotIn("<!-- <script>", html)
        self.assertNotIn("<!-- <script", html.split("window.claude", 1)[0])

    def test_09_bad_port_is_refused_with_a_message(self):
        for bad in ("abc", "0", "99999"):
            r = run(PREVIEW, "--port", bad, cwd=self.tmp)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("--port", r.stdout + r.stderr)

    def test_09_about_must_be_an_https_link(self):
        r = run(PREVIEW, "--no-serve", "--out", self.tmp / "s1", "--about", "javascript:alert(1)", cwd=self.tmp)
        self.assertNotEqual(r.returncode, 0)
        r = run(PREVIEW, "--no-serve", "--out", self.tmp / "s2", "--about", 'https://example.com/a"><b onmouseover=1>&x', cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = read(self.tmp / "s2" / "index.html")
        self.assertNotIn('"><b onmouseover', html)
        self.assertIn("&quot;&gt;&lt;b onmouseover", html)

    def test_09_card_without_id_is_skipped(self):
        folder = self.board()
        write(folder / "state" / "confirm-queue" / "noid.json", json.dumps({"title": "no id"}))
        r = run(PREVIEW, "--data", folder, "--no-serve", "--out", self.tmp / "site", cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("noid.json", r.stderr)

    @unittest.skipUnless(os.name == "posix", "SIGTERM handling is checked on POSIX")
    def test_09_sigterm_removes_the_temp_folder(self):
        tmpdir = self.tmp / "tmpdir"
        tmpdir.mkdir()
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        e = env()
        e["TMPDIR"] = str(tmpdir)
        proc = subprocess.Popen([sys.executable, "-B", str(PREVIEW), "--port", str(port)], cwd=str(self.tmp), env=e,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
        try:
            line = proc.stdout.readline()
            self.assertIn("http://localhost:%d/" % port, line)
            self.assertTrue(list(tmpdir.glob("board-site-*")))
            proc.send_signal(signal.SIGTERM)
            proc.wait(timeout=20)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.stdout.close()
            proc.stderr.close()
        self.assertEqual([p.name for p in tmpdir.iterdir()], [])

    def test_09_load_sample_refuses_a_folder_with_meetings_or_a_brief(self):
        for name, make in (("meetings", lambda d: write(d / "meetings" / "mine.md", "x")), ("brief", lambda d: write(d / "state" / "brief-today.json", "{}"))):
            d = self.tmp / name
            d.mkdir()
            make(d)
            r = run(LOAD_SAMPLE, d, cwd=self.tmp)
            self.assertNotEqual(r.returncode, 0, name)
            self.assertFalse((d / "tasks.md").exists())

    def test_12_no_regex_lookbehind_in_the_page_or_the_preview(self):
        scripts = PreviewAndPageTests.js_scripts(None, read(PAGE)) + PreviewAndPageTests.js_scripts(None, read(PREVIEW).split('STUB = r"""', 1)[1].split('"""', 1)[0])
        self.assertGreater(len(scripts), 1)
        for body, _ in scripts:
            self.assertNotIn("(?<=", body)
            self.assertNotIn("(?<!", body)


class RankedRowTests(TempBoard):
    """Release 1.2.0: the fields Today, ranked reads, from the summaries through the export to the page."""

    def export_doc(self, folder, tid):
        r = run(SYNC, "export", cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return json.loads(read(folder / "board" / "out" / "docs" / (tid + ".json")))

    def test_13_export_carries_short_actor_size_blocks(self):
        folder = self.board()
        doc = self.export_doc(folder, "T004")
        self.assertEqual(doc["short"], "Usability test with Erin")
        self.assertEqual(doc["actor"], {"kind": "person", "who": "Erin Bennett"})
        self.assertEqual(doc["size"], "half")
        self.assertEqual(doc["blocks"], ["Erin Bennett"])

    def test_13_export_drops_values_that_break_their_rule(self):
        folder = self.board()
        path = folder / "summaries" / "T005.json"
        s = json.loads(read(path))
        s.update(short="x" * 41, actor={"kind": "person"}, size="a week", blocks="Erin Bennett")
        write(path, json.dumps(s))
        doc = self.export_doc(folder, "T005")
        self.assertEqual((doc["short"], doc["actor"], doc["size"], doc["blocks"]), ("", None, "", []))
        s.update(actor={"kind": "boss", "who": "Steve Walker"})
        write(path, json.dumps(s))
        self.assertIsNone(self.export_doc(folder, "T005")["actor"])

    def test_13_export_caps_names_and_blocks(self):
        folder = self.board()
        path = folder / "summaries" / "T005.json"
        s = json.loads(read(path))
        s.update(actor={"kind": "waiting", "who": "N" * 81}, blocks=["B" * 81] + ["Person %d" % i for i in range(12)])
        write(path, json.dumps(s))
        doc = self.export_doc(folder, "T005")
        self.assertIsNone(doc["actor"])                       # waiting needs a who; an over-long one is dropped
        self.assertEqual(doc["blocks"], ["Person %d" % i for i in range(8)])
        s.update(actor={"kind": "claude", "who": "N" * 81})
        write(path, json.dumps(s))
        self.assertEqual(self.export_doc(folder, "T005")["actor"], {"kind": "claude"})

    def test_13_closed_task_carries_only_short(self):
        folder = self.board()
        doc = self.export_doc(folder, "T008")
        self.assertNotIn(doc["status"], ("Not started", "In Progress"))
        self.assertEqual(doc["short"], "Move release notes in-app")
        self.assertEqual((doc["actor"], doc["size"], doc["blocks"]), (None, "", []))

    def test_13_plan_reads_a_board_doc_without_the_new_fields_as_equal_defaults(self):
        folder = self.board()
        run(SYNC, "export", cwd=folder)
        board_copy = self.tmp / "boardcopy"
        shutil.copytree(str(folder / "board" / "out" / "docs"), str(board_copy))
        for name in ("T009.json", "T004.json"):
            doc = json.loads(read(board_copy / name))
            for k in ("short", "actor", "size", "blocks"):
                doc.pop(k, None)
            write(board_copy / name, json.dumps(doc))
        r = run(SYNC, "plan", board_copy, cwd=folder)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        changed = r.stdout.split("changed:", 1)[1].split("\n", 1)[0]
        self.assertNotIn("T009", changed)   # no summary fields: the defaults match
        self.assertIn("T004", changed)      # its summary has them: the board copy needs them

    def test_13_sample_has_a_ranked_brief_short_titles_and_projects(self):
        state = REPO / "sample" / "state"
        brief = json.loads(read(state / "brief-today.json"))
        self.assertNotIn("deadlines", brief)
        refs = [x["ref"] for x in brief["ranked"]]
        self.assertEqual(len(refs), len(set(refs)))
        cards = {json.loads(read(p))["id"]: json.loads(read(p)) for p in (state / "confirm-queue").glob("*.json")}
        for x in brief["ranked"]:
            kind, ref = x["ref"].split(":", 1)
            self.assertTrue(x["why"] and x["rule"], x)
            if kind == "task":
                self.assertTrue((REPO / "sample" / "summaries" / (ref + ".json")).is_file(), ref)
            else:
                self.assertEqual(cards[ref]["state"], "open", ref)
        for c in cards.values():
            if c["state"] == "open":
                self.assertTrue(0 < len(c["short"]) <= 40, c["id"])
                self.assertIn(c["actor"]["kind"], ("alone", "claude", "person", "waiting"), c["id"])
        for p in (REPO / "sample" / "summaries").glob("T*.json"):
            short = json.loads(read(p)).get("short", "")
            self.assertLessEqual(len(short), 40, p.name)
        projects = json.loads(read(state / "projects.json"))
        cats = {l.split("|")[5].strip() for l in task_rows(REPO / "sample" / "tasks.md")}
        for pj in projects["projects"]:
            self.assertIn(pj["umbrella"], projects["umbrellas"])
            self.assertIn(pj["name"], cats)

    def test_13_preview_seeds_the_projects_document(self):
        out = self.tmp / "site"
        r = run(PREVIEW, "--no-serve", "--out", out, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = read(out / "index.html")
        self.assertIn('"meta"', html)
        self.assertIn("Booking product", html)


class GroupedCardTests(unittest.TestCase):
    """Release 1.3.0: grouped rows, sizes, the checklist card and revised cards, in the sample and on the page."""

    SIZES = ("quick", "2m", "3m", "5m", "15m", "1h", "half", "days")

    def open_cards(self):
        cards = [json.loads(read(p)) for p in (REPO / "sample" / "state" / "confirm-queue").glob("*.json")]
        return [c for c in cards if c["state"] == "open"]

    def test_14_sample_cards_cover_every_group_with_a_size(self):
        cards = self.open_cards()
        for c in cards:
            self.assertIn(c.get("size"), self.SIZES, c["id"])
        kinds = {c["actor"]["kind"] for c in cards}
        self.assertTrue({"alone", "claude", "person"} <= kinds, kinds)
        people = {c["actor"]["who"] for c in cards if c["actor"]["kind"] in ("person", "waiting")}
        self.assertGreaterEqual(len(people), 2, people)
        owner = json.loads(read(REPO / "sample" / "board.config.json")).get("owner", "")
        if owner:
            self.assertNotIn(owner, people)

    def test_14_sample_has_one_checklist_card_with_three_items(self):
        cks = [c for c in self.open_cards() if c.get("kind") == "checklist"]
        self.assertEqual(len(cks), 1)
        ck = cks[0]
        self.assertTrue(ck["id"].startswith("claude-approvals-"), ck["id"])
        self.assertEqual(ck["actor"], {"kind": "claude"})
        keys = [x["key"] for x in ck["items"]]
        self.assertEqual(len(keys), 3)
        self.assertEqual(len(keys), len(set(keys)))
        for x in ck["items"]:
            self.assertTrue(x["short"] and x["recommendation"], x)

    def test_14_sample_has_a_card_revised_after_a_comment(self):
        rev = [c for c in self.open_cards() if c.get("revisedAt") and c.get("yourComments")]
        self.assertTrue(rev)
        for c in rev:
            self.assertGreater(c["revisedAt"], c["createdAt"])
            self.assertEqual(c["comment"], "")
            for x in c["yourComments"]:
                self.assertTrue(x["text"] and x["at"], x)

    def test_14_sample_ranked_rows_have_subtitles(self):
        brief = json.loads(read(REPO / "sample" / "state" / "brief-today.json"))
        for x in brief["ranked"]:
            self.assertTrue(0 < len(x.get("sub", "")) <= 40, x)

    def test_14_page_has_groups_totals_and_the_checklist(self):
        page = read(PAGE)
        for marker in ('id="rankT"', "function groupOf(", "function groupHead(", "function checklistHtml(",
                       "data-apply=", "skipped", "yourComments", "revisedAt", 'STORE_KEY + ":groups"', "function cardParts("):
            self.assertIn(marker, page, marker)
        for size in self.SIZES:
            self.assertIn('%s: ' % (size if size.isalpha() else '"%s"' % size), page.split("const SIZE_MIN", 1)[1].split("\n", 1)[0], size)


class TeamsFilterTests(TempBoard):
    """Release 1.4.0: who a row belongs to, the teams and people filter, team grouping, and the sample's teams."""

    def people_match(self, harness):
        """Run the page's <people-match> block in node with `harness` after it; returns the JSON the harness prints."""
        page = read(PAGE)
        m = re.search(r"// <people-match>.*?\n(.*?)\n\s*// </people-match>", page, re.S)
        self.assertTrue(m, "the page has no <people-match> block")
        f = self.tmp / "pm.js"
        write(f, m.group(1) + "\n" + harness)
        r = subprocess.run([NODE, str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    @unittest.skipUnless(NODE, "node is not on PATH")
    def test_15_people_of_a_row(self):
        out = self.people_match(r"""
const task = { id: "T001", actor: { kind: "waiting", who: "Erin  Bennett " }, poc: "Dario Quillen", raci: "A, C: Rosa Lindqvist",
  notes: "RACI: A. With: Liam Ortiz (owe); Nadia Brennan (discuss). 2026-03-09 note: text." };
const card = { id: "c1", actor: { kind: "alone" }, person: "Steve Walker", relatedTask: "T001" };
const lone = { id: "c2", actor: { kind: "claude" } };
console.log(JSON.stringify({
  task: PM.namesOf(task), card: PM.namesOf(card, (id) => (id === "T001" ? task : null)), lone: PM.namesOf(lone, () => null),
  letters: PM.raciNames("R, A"), roles: PM.raciNames("Responsible, accountable; CONSULTED, Informed"), withLine: PM.withPeople(task.notes),
}));""")
        self.assertEqual(out["task"], ["Erin Bennett", "Dario Quillen", "Rosa Lindqvist", "Liam Ortiz", "Nadia Brennan"])
        self.assertEqual(out["card"], ["Steve Walker", "Erin Bennett", "Dario Quillen", "Rosa Lindqvist", "Liam Ortiz", "Nadia Brennan"])
        self.assertEqual(out["lone"], [])
        self.assertEqual(out["letters"], [])
        self.assertEqual(out["roles"], [], "spelled-out roles are not names")
        self.assertEqual(out["withLine"], [{"name": "Liam Ortiz", "kind": "owe"}, {"name": "Nadia Brennan", "kind": "discuss"}])

    @unittest.skipUnless(NODE, "node is not on PATH")
    def test_15_names_match_case_trim_and_first_name_rule(self):
        out = self.people_match(r"""
const teams = [
  { name: "Checkout", lead: "erin bennett", members: [" ERIN BENNETT", "Dario", "Sam"] },
  { name: "Data", members: ["Wenna Coldrey", "Erin Bennett"] },
  { name: "", members: ["Nobody Here"] }, { name: "checkout", members: ["Twice Named"] }, "not a team",
];
const rows = [
  { ref: "task:T1", names: ["Erin Bennett"] }, { ref: "task:T2", names: ["Dario Quillen"] },
  { ref: "card:a", names: ["Sam Okafor"] }, { ref: "card:b", names: ["Sam Quint"] },
  { ref: "card:c", names: ["Wenna Coldrey", "Megan Clark"] }, { ref: "card:d", names: ["megan"] }, { ref: "card:e", names: [] },
];
const ix = PM.index(rows, teams, "Megan Clark");
const t = (n) => ix.teams.find((x) => x.name === n);
console.log(JSON.stringify({
  teams: ix.teams.map((x) => [x.name, x.n, x.lead, [...x.keys].sort()]),
  rowKeys: Object.fromEntries([...ix.rowKeys]),
  people: [...ix.people.values()].map((p) => [p.name, p.n]).sort(),
  teamOfErin: ix.teamOf(ix.keysOf(["erin bennett"])), teamOfWenna: ix.teamOf(ix.keysOf(["Wenna Coldrey"])), teamOfGreg: ix.teamOf(ix.keysOf(["Greg Lewis"])),
  key: [ix.key("  dario  "), ix.key("Sam"), ix.key("Unknown")],
}));""")
        teams = {x[0]: x for x in out["teams"]}
        self.assertEqual(sorted(teams), ["Checkout", "Data"], "a nameless or repeated team is left out")
        # "Dario" stands for Dario Quillen (the only Dario seen); "Sam" stays a first name, because two people are called Sam.
        self.assertEqual(teams["Checkout"][3], ["dario quillen", "erin bennett", "sam"])
        self.assertEqual(teams["Checkout"][1], 2)
        self.assertEqual(teams["Checkout"][2], "Erin Bennett")
        self.assertEqual(teams["Data"][1], 2)
        self.assertEqual(out["rowKeys"]["card:c"], ["wenna coldrey"], "the owner is nobody's person")
        self.assertEqual(out["rowKeys"]["card:d"], [], "the owner's first name is the owner")
        self.assertEqual(out["rowKeys"]["card:e"], [])
        self.assertIn(["Sam Okafor", 1], out["people"])
        self.assertIn(["Sam", 0], out["people"])
        self.assertNotIn("Megan Clark", [p[0] for p in out["people"]])
        self.assertEqual([out["teamOfErin"], out["teamOfWenna"], out["teamOfGreg"]], [0, 1, -1], "first team in config order")
        self.assertEqual(out["key"], ["dario quillen", "sam", "unknown"])

    def test_15_page_has_the_filter_and_team_grouping(self):
        page = read(PAGE)
        for marker in ('id="peopleBar"', 'STORE_KEY + ":filter"', 'STORE_KEY + ":groupby"', "teams: []",
                       'data-groupby="team"', 'id="rankF"', 'id="rankHid"', "not tied to anyone", '"Other people"', "function rankGroupOf(",
                       "function curFilter(", "overflow-x: auto", 'data-sortcol=', "const foldSec", 'label: "Who · size"', 'details.group.fold'):
            self.assertTrue(marker in page, marker)
        # The filter is kept per viewer inside try/catch, and every page view reads it.
        for fn in ("function visibleBase(", "function renderPeople(", "function projInfo(", "function renderRanked("):
            self.assertTrue(fn in page, fn)
        self.assertIn("rankedShown()", page.split("ArrowDown", 1)[1].split("rankMoved(ref", 1)[0], "arrow keys move rows among the shown rows")

    def test_15_sample_teams_cover_open_rows(self):
        teams = json.loads(read(REPO / "sample" / "state" / "teams.json"))["teams"]
        self.assertTrue(2 <= len(teams) <= 3, teams)
        state = REPO / "sample" / "state"
        open_text = [l for l in task_rows(REPO / "sample" / "tasks.md") if l.split("|")[3].strip() not in ("Done", "Abandoned")]
        open_text += [read(p) for p in (state / "confirm-queue").glob("*.json") if json.loads(read(p))["state"] == "open"]
        for t in teams:
            self.assertTrue(t["name"] and t["members"], t)
            if t.get("lead"):
                self.assertIn(t["lead"], t["members"])
            hits = [x for x in open_text if any(m in x for m in t["members"])]
            self.assertGreaterEqual(len(hits), 2, t["name"])

    def test_15_sample_loader_and_preview_carry_the_teams(self):
        folder = self.board()
        self.assertTrue((folder / "state" / "teams.json").is_file())
        out = self.tmp / "site"
        r = run(PREVIEW, "--no-serve", "--out", out, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = read(out / "index.html")
        self.assertIn('"teams": {"teams"', html)
        self.assertIn("Clinic support", html)

    def test_15_teams_step_in_setup_and_docs(self):
        steps = json.loads(read(REPO / "sample" / "state" / "setup.json"))["steps"]
        teams = [x for x in steps if x["id"] == "teams"]
        self.assertEqual(len(teams), 1)
        self.assertEqual(teams[0]["kind"], "answer")
        self.assertIn("Full Name, Full Name", teams[0]["question"])
        self.assertIn("Teams (`teams`)", read(REPO / "setup.md"))
        self.assertIn("meta/teams", read(REPO / "docs" / "formats.md"))
        for name in ("board/brain-template.md", "job/job-template.md"):
            self.assertIn("meta/teams", read(REPO / name), name)


class DocsTests(unittest.TestCase):
    def test_05_every_placeholder_is_named_in_setup(self):
        setup = read(REPO / "setup.md")
        for name in ("job/job-template.md", "board/brain-template.md"):
            names = set(re.findall(r"\{\{([A-Z][A-Z0-9_]*)\}\}", read(REPO / name)))
            names.discard("PLACEHOLDER")  # the generic word used in the template's own comment
            self.assertTrue(names, name)
            missing = sorted(n for n in names if "{{%s}}" % n not in setup and n not in setup)
            self.assertEqual(missing, [], "%s: placeholders not named in setup.md" % name)

    def test_06_sample_json_parses(self):
        files = sorted((REPO / "sample").rglob("*.json"))
        self.assertGreater(len(files), 0)
        for f in files:
            with self.subTest(file=f.relative_to(REPO).as_posix()):
                json.loads(read(f))

    def test_06_relative_markdown_links_resolve(self):
        link = re.compile(r"(?<!\!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|!\[[^\]]*\]\(\s*<?([^)\s>]+)>?")
        md_files = [p for p in REPO.rglob("*.md") if ".git" not in p.relative_to(REPO).parts]
        self.assertGreater(len(md_files), 0)
        broken = []
        for md in md_files:
            text = re.sub(r"```.*?```", "", read(md), flags=re.S)
            text = re.sub(r"`[^`\n]*`", "", text)
            for m in link.finditer(text):
                target = m.group(1) or m.group(2)
                if re.match(r"^([a-z][a-z0-9+.-]*:|#|//)", target, re.I) or "{{" in target:
                    continue
                path = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if not path:
                    continue
                dest = (REPO / path.lstrip("/")) if path.startswith("/") else (md.parent / path)
                if not dest.exists():
                    broken.append("%s -> %s" % (md.relative_to(REPO).as_posix(), target))
        self.assertEqual(broken, [], "broken relative links")


if __name__ == "__main__":
    unittest.main()
