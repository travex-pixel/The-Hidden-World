"""House-style checker: counts the "sounds like AI" tells in a script against per-segment caps.

Usage: python -m copycat.tells <project> [<project> ...]

Exits non-zero when any cap is exceeded. Narration-only patterns look at NARRATOR beats; word-level
patterns (canon, nobody, first time) look at every beat. Cross-project checks (repeated similes, the
phrase "a very long time") run over all the projects given on the command line.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# speakers whose formal, uncontracted speech is characterisation
FORMAL = {"KURAMA", "OROCHIMARU", "HIRUZEN", "HAKU", "GAARA", "KABUTO", "ITACHI", "DANZO", "NEJI", "PAIN", "SASORI",
          "NAGATO", "KONAN", "MASKED_MAN", "KAKUZU"}
NARR_UNCONTRACTED_CAP = 3

I = re.I
CANON = re.compile(r"canon", I)
FIRST_TIME = re.compile(r"\bfor the first time\b", I)
NOBODY = re.compile(r"\bnobody\b", I)
SCREEN = re.compile(r"(?<!across the )(?<!at the )(?<!behind the )\bcounter(?![ -]?offer)|in the corner|corner of the screen|on[- ]screen|the screen|scoreboard|odometer|the ticker", I)
THE_COUNT = re.compile(r"\bthe count\b", I)
META_HARD = re.compile(r"this video|the video|part (one|two|1|2)\b|next video|subscribe|this episode", I)
VIEWER = re.compile(r"by the end of this|if you're still here|next time|you'll (see|hear|meet)|stay with me|stick around", I)
SIMILE = re.compile(r"\blike (a|an|the|he|she|it|they|someone|sheet|water|rain|stabbing|his|her|some|we)\b|\bas if\b|\bas though\b", I)
INTENS = re.compile(r"\b(simply|exactly|actually|truly|quite|genuinely|very|literally|absolutely)\b", I)
BOY_WHO = re.compile(r"\b(a|the|one) (boy|child|kid|creature|girl|man|thing|\w+ year old) who\b", I)
APHORISM = re.compile(r"\bthat(?:'s| is) (?:the )?(?:whole|all|enough|a speech)\b|\band that(?:'s| is) (?:it|enough)\b|\bnobody has to\b|"
                      r"\bis a speech\b|\bthat is all\b|\bit is enough\b|\bthe whole (offer|plan|point)\b|\bthat'?s the (point|difference)\b", I)
LIST3 = re.compile(r"\b(every|each|all|a|an|the|one|two)\b [^,.!?]{1,32}, \1 [^,.!?]{1,32}, (?:and )?\1 ", I)
COY = re.compile(r"\bsomething (very |really )?(large|big|old|huge|vast)\b|\bholds something\b|\bsomething that (isn't|is not)\b|\bisn't contempt\b|"
                 r"\bsomething (stirs|shifts|changes)\b", I)
AVOID = re.compile(r"\bin that moment\b|\blittle did\b|\bwhat happens next\b|\bthe truth is\b|\bit'?s worth\b|\btestament\b|\bsomehow\b|"
                   r"\bof course\b|\bbeat of silence\b|\beverything changes\b", I)
VERY_LONG = re.compile(r"\ba very long time\b", I)

NEG = re.compile(r"\b(doesn't|does not|didn't|did not|isn't|is not|won't|will not|can't|cannot|don't|do not|never|wasn't|was not|aren't)\b", I)
SUBJ = re.compile(r"^(He|She|It|They|[A-Z][a-z]+(?: [A-Z][a-z]+)?) ")
NEXT = re.compile(r"^(He|She|It|They|His|Her) ")
NEG_EARLY = re.compile(r"^(?:[^\s,]+,? ){1,4}?(doesn't|does not|didn't|did not|isn't|is not|won't|will not|can't|cannot|don't|do not|never|wasn't|was not|aren't|hasn't|has not)\b", re.I)
NOT_FRAG = re.compile(r"^Not\b")
ISNT_A = re.compile(r"^(It|That|This|He|She)(?:'s not| isn't| is not| wasn't| was not)\b", I)
IS_B = re.compile(r"^(It|That|This|He|She)(?:'s| is| was)\b", I)

UNCON = re.compile(r"\b(does not|did not|do not|is not|are not|was not|were not|cannot|can not|will not|would not|could not|"
                   r"should not|has not|have not|had not|let us|"
                   r"(?:it|he|she|that|there|here|what|who|where|how) is(?= \w)|(?:they|we|you) are(?= \w)|"
                   r"i am(?= \w)|i will|i would|i have(?= \w)|we will|you will|he will|she will|they will)\b", I)


def sentences(t):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]


def load(project):
    return json.loads((ROOT / "projects" / project / "script.json").read_text())


def beats(s):
    for ch in s["chapters"]:
        for b in ch["beats"]:
            yield b


# ---- insert phrase hooks ----------------------------------------------------------------------
ROSTER_HOOKS = {"mk_uzuki": "Above it, Uzuki", "mk_yakushi": "Below it, Yakushi", "brk": "Exactly one name fits",
                "hl_oct10": "October tenth", "hl_auth": "Authorized by the Fourth Hokage"}


def hook_phrases(ins):
    """Phrases of the beat text an insert is keyed to: the items this beat reveals/animates, plus the roster's built ins."""
    live = set(ins.get("animate") or []) | set(ins.get("reveal") or [])
    out = []
    say = ins.get("say")
    if isinstance(say, str):
        out.append(say)
    elif isinstance(say, dict):
        out.extend(v for k, v in say.items() if isinstance(v, str) and v != "x" and (not live or k in live))
    for i, r in enumerate(ins.get("rows") or []):
        if isinstance(r, dict) and isinstance(r.get("say"), str) and r["say"] != "x" and f"r{i + 1}" in live:
            out.append(r["say"])
    for i, f in enumerate(ins.get("fields") or []):
        if isinstance(f, list) and len(f) > 2 and isinstance(f[2], str) and f"f{i + 1}" in live:
            out.append(f[2])
    for i, f in enumerate(ins.get("steps") or []):
        if isinstance(f, list) and len(f) > 1 and isinstance(f[1], str) and f"st{i + 1}" in live:
            out.append(f[1])
    if ins.get("type") == "roster":
        out.extend(ROSTER_HOOKS[n] for n in (ins.get("animate") or []) if n in ROSTER_HOOKS)
    return out


def norm(x):
    return re.sub(r"[^a-z0-9 ]+", "", x.lower())


def hook_ok(text, ph):
    return ph.lower() in text.lower() or norm(ph) in norm(text)


# ---- counting ---------------------------------------------------------------------------------
def count(s):
    c = Counter()
    notes = {}
    narr_beats = nflow = nopen = 0
    for b in beats(s):
        t, sp = b["text"], b["speaker"]
        c["canon"] += len(CANON.findall(t))
        c["first_time"] += len(FIRST_TIME.findall(t))
        c["nobody"] += len(NOBODY.findall(t))
        c["very_long_time"] += len(VERY_LONG.findall(t))
        if b.get("stamp"):
            c["stamps"] += 1
        if b.get("insert"):
            for ph in hook_phrases(b["insert"]):
                if not hook_ok(t, ph):
                    c["broken_hooks"] += 1
                    notes.setdefault("broken_hooks", []).append(f"{b['id']}: {ph!r}")
        if sp in FORMAL:
            pass
        elif sp == "NARRATOR":
            c["uncontracted_narration"] += len(UNCON.findall(t))
        else:
            n = len(UNCON.findall(t))
            c["uncontracted_characters"] += n
            if n:
                notes.setdefault("uncontracted_characters", []).append(f"{b['id']} {sp}")
        if sp != "NARRATOR":
            continue
        narr_beats += 1
        c["screen_narration"] += len(SCREEN.findall(t))
        c["the_count"] += len(THE_COUNT.findall(t))
        c["meta_words"] += len(META_HARD.findall(t))
        c["viewer_address"] += len(VIEWER.findall(t))
        c["similes"] += len(SIMILE.findall(t))
        c["intensifiers"] += len(INTENS.findall(t))
        c["boy_who"] += len(BOY_WHO.findall(t))
        c["aphorism_closers"] += len(APHORISM.findall(t))
        c["list_of_three"] += len(LIST3.findall(t))
        c["coy_indirection"] += len(COY.findall(t))
        c["avoid_words"] += len(AVOID.findall(t))
        ss = sentences(t)
        for a, bb in zip(ss, ss[1:]):
            sm = SUBJ.match(a)
            if sm and len(a.split()) <= 10 and NEG_EARLY.match(a) and (NEXT.match(bb) or bb.startswith(sm.group(1) + " ")) and not NEG.search(bb):
                c["contrast_pairs"] += 1
            if ISNT_A.match(a) and IS_B.match(bb):
                c["not_x_fragments"] += 1
        prev = False  # a run of "Not demon. Not that boy. His name." is one move
        for x in ss:
            m = bool(NOT_FRAG.match(x))
            c["not_x_fragments"] += m and not prev
            prev = m
        if any(len(x.split()) >= 14 for x in ss):
            nflow += 1
        if re.match(r"(Naruto|Then|He)\b", t):
            nopen += 1
    notes["flow_share"] = nflow / max(1, narr_beats)
    notes["opener_share"] = nopen / max(1, narr_beats)
    return c, notes


CAPS = [  # (key, label, cap)
    ("canon", "canon (any form)", 0),
    ("stamps", "stamps present", 0),
    ("first_time", "'for the first time'", 1),
    ("nobody", "'nobody'", 4),
    ("contrast_pairs", "contrast pairs 'He doesn't X. He Y.'", 2),
    ("not_x_fragments", "'Not X.' / 'It isn't X. It's Y.'", 1),
    ("screen_narration", "narrating the screen/counter", 0),
    ("the_count", "'the count' spoken", 1),
    ("meta_words", "this video / Part One / Part Two", 0),
    ("viewer_address", "viewer address (by the end of this / next time / if you're still here)", 1),
    ("similes", "similes (like a / as if)", 2),
    ("intensifiers", "intensifiers/hedges", 2),
    ("boy_who", "'a boy who' framing", 1),
    ("aphorism_closers", "aphorism / button closers", 1),
    ("list_of_three", "lists of three (anaphora)", 1),
    ("coy_indirection", "coy indirection", 0),
    ("avoid_words", "avoid words (in that moment, somehow, of course...)", 0),
    ("very_long_time", "'a very long time'", 1),
    ("uncontracted_narration", "uncontracted narration", NARR_UNCONTRACTED_CAP),
    ("uncontracted_characters", "uncontracted contracting-speakers", 0),
    ("broken_hooks", "broken insert phrase hooks", 0),
]
FLOW_MIN, OPENER_MAX = 0.30, 0.45


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    bad = 0
    sims = {}
    vlt_total = 0
    for p in argv:
        s = load(p)
        c, notes = count(s)
        print(f"\n== {p}")
        for key, label, cap in CAPS:
            n = c[key]
            flag = "  <-- OVER" if n > cap else ""
            bad += n > cap
            print(f"  {label:<68} {n:>3} / {cap}{flag}")
            if flag and notes.get(key):
                for x in notes[key][:8]:
                    print(f"      {x}")
        fl, op = notes["flow_share"], notes["opener_share"]
        print(f"  {'narrator beats with a long flowing sentence (>=14 words)':<68} {fl:>4.0%} / min {FLOW_MIN:.0%}{'  <-- UNDER' if fl < FLOW_MIN else ''}")
        print(f"  {'narrator beats opening Naruto/Then/He':<68} {op:>4.0%} / max {OPENER_MAX:.0%}{'  <-- OVER' if op > OPENER_MAX else ''}")
        bad += (fl < FLOW_MIN) + (op > OPENER_MAX)
        vlt_total += c["very_long_time"]
        for b in beats(s):
            if b["speaker"] == "NARRATOR":
                for m in re.finditer(r"like (?:a|an|the) \w+(?: \w+)?|sheet music|as if [a-z ]{0,20}", b["text"], I):
                    sims.setdefault(m.group(0).lower(), []).append(f"{p}:{b['id']}")
    if len(argv) > 1:
        print("\n== across projects")
        if vlt_total > 1:
            print(f"  'a very long time' used {vlt_total} times across the video, cap 1  <-- OVER")
            bad += 1
        for k, v in sims.items():
            if len(v) > 1:
                print(f"  same simile twice: {k!r} at {', '.join(v)}  <-- OVER")
                bad += 1
    print("\nOK" if not bad else f"\n{bad} cap(s) exceeded")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
