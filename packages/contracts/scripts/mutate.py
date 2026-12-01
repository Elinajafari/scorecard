"""Mutation pass: break every defence on purpose, confirm a test notices.

Passing tests prove nothing on their own. Each entry below is a small edit to
the contract that removes a defence. The suite must fail for every one of them,
and this script records WHICH test caught it, so the table in the README is
measured rather than claimed.

    python scripts/mutate.py            # run them all, print what caught what
    python scripts/mutate.py --md       # emit the markdown table for the README

An escaping mutation is a finding, not a nuisance: either a missing test, or a
later defence strict enough that an earlier test can no longer fail. The script
exits non-zero if anything escapes, and refuses to run on a red baseline. A find
string that is missing, or matches more than once, is a failure of the harness,
never a skip, so refactoring cannot quietly turn a row off.
"""

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).absolute().parent.parent
TARGET = "scorecard.py"

FENCE = '    return str(raw).replace("<", "(").replace(">", ")").replace("[", "(").replace("]", ")")'

MUTATIONS = [
    # -- the criteria
    ("a card may have any number of criteria", '    if len(items) < MIN_CRITERIA or len(items) > MAX_CRITERIA:', "    if False:"),
    ("a criterion may be any length", "        if not bounded(c, MIN_CRITERION, MAX_CRITERION):", "        if False:"),
    ("a criterion may be written twice", "        if k in seen:", "        if False:"),
    ("two criteria that differ only in case are different", "        k = c.lower()", "        k = c"),
    ("the criteria are not checked", '        if problem != "":', "        if False:"),
    ("the criteria are stored in another order", 'criteria="\\n".join(items)', 'criteria="\\n".join(sorted(items))'),

    # -- reading the answer
    ("an option past the list is accepted", "    if k < 0 or k >= n:\n        return \"\"", "    if k < 0:\n        return \"\""),
    ("an answer in words is read as a number", '    if s == "" or any(ch not in "0123456789" for ch in s) or len(s) > 2:', '    if s == "":'),

    # -- the two orders, per criterion
    ("the second pass is asked in the forward order", "        rev, _ = ask(title, c, page, REVERSED)", "        rev, _ = ask(title, c, page, FORWARD)"),
    ("the reversed order is not reversed", "REVERSED = [NO, YES]", "REVERSED = [YES, NO]"),
    ("a disagreement between the orders meets the criterion", "    return forward if forward == reverse else NO", "    return forward if forward == reverse else YES"),
    ("a disagreement between the orders keeps the forward label", "    return forward if forward == reverse else NO", "    return forward"),
    ("an answer is not read back through its order", "    return order[int(choice)]", "    return FORWARD[int(choice)]"),
    ("the criteria are read in another order than written", "    for c in items:\n        fwd, why", "    for c in reversed(items):\n        fwd, why"),

    # -- reading the model
    ("an unusable answer is not retried", "    for _ in range(2):\n        raw = gl.nondet.exec_prompt(", "    for _ in range(1):\n        raw = gl.nondet.exec_prompt("),
    ("an unusable answer is read as meeting the criterion", '    raise gl.vm.UserError(f"{ERR_LLM} the model named neither option")', '    return YES, ""'),
    ("an answer that is not an object crashes the block", "        if isinstance(raw, dict):\n            choice", "        if True:\n            choice"),

    # -- the fetch
    ("a fetch error is swallowed and read as an empty page", '    except Exception:\n        raise gl.vm.UserError(f"{ERR_FETCH} the page could not be read")', '    except Exception:\n        text = ""'),
    ("a short or empty page is still judged", "    if len(body.strip()) < MIN_PAGE:", "    if False:"),
    ("the page is never actually fetched", "        text = gl.nondet.web.render(url)", "        text = url"),
    ("the page is fetched once for each criterion", "    page = fetch(url)\n    labels = []", "    labels = []"),

    # -- the validator
    ("the validator agrees with an error", "                return False\n            theirs", "                return True\n            theirs"),
    ("the validator skips the structural check", "            if not labels_sound(proposed, n):\n                return False", "            if False:\n                return False"),
    ("the validator agrees with anything sound", '            return scorecard_agrees(mine["labels"], proposed, n)', "            return True"),
    ("the validator agrees when its own fetch or model fails", "            except gl.vm.UserError:\n                return False", "            except gl.vm.UserError:\n                return True"),
    ("agreement ignores soundness", "    return labels_sound(mine, n) and labels_sound(theirs, n) and str(mine) == str(theirs)", "    return str(mine) == str(theirs)"),
    ("a label string of the wrong length is sound", "    return len(parts) == int(n) and all(p in LABELS for p in parts)", "    return all(p in LABELS for p in parts)"),
    ("a label the contract does not know is sound", "    return len(parts) == int(n) and all(p in LABELS for p in parts)", "    return len(parts) == int(n)"),

    # -- the count and the division
    ("the agreed labels are not checked again", "        if not labels_sound(labels, n):\n            raise", "        if False:\n            raise"),
    ("a criterion that is not met is counted", '    return str(labels).split(",").count(YES)', '    return len(str(labels).split(","))'),
    ("a criterion that is met is not counted", '    return str(labels).split(",").count(YES)', '    return str(labels).split(",").count(NO)'),
    ("the worker gets the share rounded up", "    worker = f * m // t", "    worker = (f * m + t - 1) // t"),
    ("the worker gets everything", "    worker = f * m // t", "    worker = f"),
    ("the funder keeps more than the rest", "    return worker, f - worker", "    return worker, f - worker - 1"),
    ("the division uses the wrong total", "    worker = f * m // t", "    worker = f * m // (t + 1)"),
    ("the worker is not paid", "        self._send(c.worker, to_worker)", "        pass"),
    ("the funder is not paid the rest", "        self._send(c.funder, to_funder)", "        pass"),
    ("the worker is paid to the funder", "        self._send(c.worker, to_worker)", "        self._send(c.funder, to_worker)"),
    ("the card is not marked scored", "        c.status = SCORED", "        pass"),
    ("the labels are not recorded", "        c.labels = labels", "        pass"),
    ("the count met is not recorded", "        c.met = u256(met)", "        pass"),
    ("the address is not recorded", "        c.url = link", "        pass"),
    ("what the worker was paid is not recorded", "        c.paid_worker = u256(to_worker)", "        pass"),
    ("what the funder was paid is not recorded", "        c.paid_funder = u256(to_funder)", "        pass"),
    ("the scoring time is not recorded", "        c.settled_at = u256(self._now())", "        pass"),
    ("a leader's reason is stored as sent", "c.why = sanitise_reason(res.get(\"because\", \"\"))", "c.why = str(res.get(\"because\", \"\"))"),
    ("a leader's reason is stored uncapped", '    return " ".join("".join(out).split())[:limit]', '    return " ".join("".join(out).split())'),

    # -- the free refusals
    ("anyone may submit", "        if gl.message.sender_address != c.worker:\n            raise", "        if False:\n            raise"),
    ("a submission is taken on a card that is not open",
     '        if str(c.status) != OPEN:\n            raise gl.vm.UserError(f"{ERR_EXPECTED} this card is {c.status}; only an open one takes a submission")',
     '        if False:\n            raise gl.vm.UserError(f"{ERR_EXPECTED} this card is {c.status}; only an open one takes a submission")'),
    ("submissions never close", "        if self._now() > int(c.deadline):", "        if False:"),
    ("the work's address is not checked", "        if not bounded(link, MIN_URL, MAX_URL) or not is_http_url(link):", "        if False:"),

    # -- settle
    ("a card settles while it can still be submitted to", "        if now <= int(c.deadline):\n            raise", "        if False:\n            raise"),
    ("a scored or refunded card settles again",
     '        if str(c.status) != OPEN:\n            raise gl.vm.UserError(f"{ERR_EXPECTED} this card is {c.status}; nothing to settle")',
     '        if False:\n            raise gl.vm.UserError(f"{ERR_EXPECTED} this card is {c.status}; nothing to settle")'),
    ("settle returns less than the fee", "        self._send(c.funder, int(c.fee))", "        self._send(c.funder, int(c.fee) - 1)"),
    ("settle pays the worker", "        self._send(c.funder, int(c.fee))", "        self._send(c.worker, int(c.fee))"),
    ("settle is not recorded", "        c.status = REFUNDED", "        pass"),

    # -- money
    ("a fee below one wei a criterion is accepted", "        if fee < len(items) or fee > MAX_AMOUNT:", "        if fee > MAX_AMOUNT:"),
    ("the held counter is not raised", "        self.held = u256(int(self.held) + fee)", "        pass"),
    ("a payout beyond what is held is sent", "        if amount > int(self.held):", "        if False:"),
    ("the held counter is not lowered", "        self.held = u256(int(self.held) - amount)", "        pass"),

    # -- opening
    ("the worker need not look like an address", "        if not looks_like_address(worker):", "        if False:"),
    ("the funder may name itself as the worker", "        if who == gl.message.sender_address:\n            raise", "        if False:\n            raise"),
    ("the window is unbounded", "        if w < MIN_WINDOW or w > MAX_WINDOW:", "        if False:"),
    ("the window does not set the clock", "deadline=u256(now + w)", "deadline=u256(now + MAX_WINDOW)"),
    ("the title is unbounded", "        if not bounded(t, MIN_TITLE, MAX_TITLE):", "        if False:"),
    ("an address with angle brackets is accepted", '    if rest == "" or any(ch in s for ch in " <>\\"\'`\\\\"):', '    if rest == "":'),
    ("a host without a dot is accepted", '    return "." in host and not host.startswith(".") and not host.endswith(".")', "    return True"),

    # -- the prompt boundary
    ("the fence is removed", FENCE, "    return str(raw)"),
    ("the fence leaves square brackets", FENCE, '    return str(raw).replace("<", "(").replace(">", ")")'),
    ("the page reaches the prompt unfenced", "{fence(page[:MAX_SHOWN])}", "{page[:MAX_SHOWN]}"),
    ("the criterion reaches the prompt unfenced", "{fence(criterion)}", "{criterion}"),
    ("the title reaches the prompt unfenced", "{fence(title)}", "{title}"),
    ("a whole page, however long, reaches the prompt", "{fence(page[:MAX_SHOWN])}", "{fence(page)}"),
    ("the prompt gives credit for what a page might have said", "Do not judge whether the page is good in general, and do not give credit for\nwhat the page might have said.", "Be generous."),
    ("control characters are stored", '            out.append(" ")\n        else:', "            out.append(ch)\n        else:"),
]

PYTEST = [sys.executable, "-m", "pytest", "tests", "-x", "-q", "--no-header", "-p", "no:cacheprovider"]


def copy_repo(tmp):
    dst = pathlib.Path(tmp) / "pkg"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(
        "__pycache__", ".pytest_cache", ".git", "node_modules", "*.pyc"))
    return dst


def run_one(label, find, replace):
    with tempfile.TemporaryDirectory() as tmp:
        dst = copy_repo(tmp)
        target = dst / TARGET
        src = target.read_text(encoding="utf-8")
        hits = src.count(find)
        if hits == 0:
            return "PATTERN NOT FOUND", None
        if hits > 1:
            return "PATTERN NOT UNIQUE", None
        target.write_text(src.replace(find, replace, 1), encoding="utf-8", newline="\n")
        proc = subprocess.run(PYTEST, cwd=dst, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode == 0:
            return "ESCAPED", None
        text = proc.stdout + proc.stderr
        m = re.search(r"^(?:FAILED|ERROR) (\S+?)::(\S+?)(?:\[|\s|$)", text, re.M)
        if m:
            return "caught", m.group(2).split("::")[-1]
        m = re.search(r"^E\s+(\w*(?:Error|Exception))", text, re.M)
        if m:
            return "caught", m.group(1) + " at import"
        return "caught", "unnamed failure"


def baseline_is_green():
    with tempfile.TemporaryDirectory() as tmp:
        dst = copy_repo(tmp)
        proc = subprocess.run(PYTEST, cwd=dst, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return proc.returncode == 0, (proc.stdout + proc.stderr)[-2000:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", action="store_true", help="emit the README table")
    args = ap.parse_args()

    green, tail = baseline_is_green()
    if not green:
        print("the unmutated suite is not green; every mutation would look caught:\n" + tail, file=sys.stderr)
        return 2

    rows, escaped = [], []
    for label, find, replace in MUTATIONS:
        status, test = run_one(label, find, replace)
        if status == "caught":
            rows.append((label, test))
            if not args.md:
                print("  caught   %-70s %s" % (label, test), flush=True)
        else:
            escaped.append((label, status))
            print("  %-8s %s" % (status, label), file=sys.stderr, flush=True)

    if args.md:
        print("| Mutation | Caught by |")
        print("|---|---|")
        for label, test in rows:
            print("| %s | `%s` |" % (label, test))
    else:
        print()
        print("  %d mutations, %d caught, %d escaped" % (len(MUTATIONS), len(rows), len(escaped)))
    return 1 if escaped else 0


if __name__ == "__main__":
    sys.exit(main())
