"""Tests of code/run_all.py on made-up answers. Usage: python3 test/test_all.py <inputs folder> [<code folder>]

The inputs folder holds the authors' questionnaire. The code folder defaults to ../code; the planted-error script
passes a changed copy. Exit code 0 when every check passes. Writes out/checks.txt when run on the real code folder.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE2_KEYWORD = {"M1": "keystrokes", "M2": "faster", "M3": "remember", "M4": "starting points", "M5": "edge case",
                  "M6": "requirements", "M7": "control", "M8": "debugging", "M9": "helpful", "M10": "access",
                  "M11": "proprietary", "M12": "intellectual property", "M13": "distracting", "M14": "understand",
                  "M15": "open-source"}


def raw_docx_text(path):
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    xml = re.sub(r"</w:p>", "\n", xml)
    txt = re.sub(r"<[^>]+>", "", xml)
    return " ".join(txt.replace("\u2019", "'").replace("&amp;", "&").replace("&apos;", "'").split())


def run(code_dir, inputs, out, settings):
    return subprocess.run([sys.executable, "-I", os.path.join(code_dir, "run_all.py"), inputs, out, settings],
                          capture_output=True, text=True)


def read_tsv(path):
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main():
    inputs = sys.argv[1]
    code_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "code")
    real = len(sys.argv) <= 2
    with open(os.path.join(code_dir, "settings.json")) as f:
        settings = json.load(f)
    inst = os.path.join(inputs, settings["instrument_file"])
    checks = []

    def check(name, ours, want):
        checks.append((name, ours, want, ours == want))

    tmp = tempfile.mkdtemp(prefix="t3554_")
    try:
        # 1. A clear stop when the answers are missing.
        only = os.path.join(tmp, "only_questionnaire")
        os.makedirs(only)
        shutil.copy(inst, only)
        p = run(code_dir, only, os.path.join(tmp, "o0"), os.path.join(code_dir, "settings.json"))
        check("stops with a message when answers are missing", (p.returncode != 0, "STOP" in p.stderr), (True, True))

        # 2. The Table 2 items found by the code sit in the questionnaire as "<text> (<code>)", read without the parser.
        raw = raw_docx_text(inst)
        fake = os.path.join(tmp, "fake")
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "make_fake.py"), inst, fake], check=True,
                       capture_output=True)
        shutil.copy(inst, fake)
        truth = json.load(open(os.path.join(fake, "truth.json")))
        out = os.path.join(tmp, "o1")
        p = run(code_dir, fake, out, os.path.join(code_dir, "settings.json"))
        if p.returncode != 0:
            check("run on made-up answers", p.stderr.strip()[-200:], "exit 0")
        else:
            rows = read_tsv(os.path.join(out, "table2_shares.tsv"))
            for r in rows:
                check(f"{r['item']} text and code together in the questionnaire",
                      f"{r['row_text']} ({r['row_code']})" in raw, True)
            # One keyword per item from Table 2 of the paper, read apart from the prefixes in settings.json.
            for r in rows:
                kw = TABLE2_KEYWORD[r["item"]]
                check(f"{r['item']} is the item about '{kw}'", kw in r["row_text"], True)
            check("Q11 'Very important' is code 1 and 'Important' code 2 in the questionnaire",
                  "Very important (1) Important (2)" in raw, True)
            counts = {r["step"]: int(r["count"]) for r in read_tsv(os.path.join(out, "counts.tsv"))}
            check("answers read", counts["answers read"], truth["answers read"])
            check("responses kept by the screening (C1)", counts["responses kept by the screening (C1)"], truth["kept"])
            check("users at least monthly", counts["users at least monthly (C2, C3)"], truth["users"])
            check("panel B base", counts["other responses (panel B base)"], truth["nonusers"])
            for r in rows:
                t = truth["items"][f"{r['question']}_{r['row_code']}"]
                check(f"{r['item']} answered", int(r["n_answered"]), t["n_answered"])
                check(f"{r['item']} important", int(r["n_important"]), t["n_important"])
                check(f"{r['item']} share (answered)", round(float(r["share_important"]), 4), t["share_answered"])

            # 3. The switches move the numbers as they should.
            s2 = json.loads(json.dumps(settings))
            s2["C5_denominator"]["mode"] = "all"
            s2["C2_C3_users"]["usage_rows"] = "named"
            sp = os.path.join(tmp, "s2.json")
            json.dump(s2, open(sp, "w"))
            out2 = os.path.join(tmp, "o2")
            p2 = run(code_dir, fake, out2, sp)
            if p2.returncode != 0:
                check("run with switches", p2.stderr.strip()[-200:], "exit 0")
            else:
                c2 = {r["step"]: int(r["count"]) for r in read_tsv(os.path.join(out2, "counts.tsv"))}
                check("switch named rows: users", c2["users at least monthly (C2, C3)"],
                      truth["users_named_rows_only"])
                r2 = read_tsv(os.path.join(out2, "table2_shares.tsv"))
                m1 = r2[0]
                s3 = json.loads(json.dumps(settings))
                s3["C5_denominator"]["mode"] = "all"
                json.dump(s3, open(sp, "w"))
                out3 = os.path.join(tmp, "o3")
                run(code_dir, fake, out3, sp)
                for r in read_tsv(os.path.join(out3, "table2_shares.tsv")):
                    t = truth["items"][f"{r['question']}_{r['row_code']}"]
                    check(f"{r['item']} share (all, switch C5)", round(float(r["share_important"]), 4), t["share_all"])
                check("switch named rows changes M1's base", int(m1["n_base"]) < truth["users"], True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [c for c in checks if not c[3]]
    lines = [f"{'passed' if ok else 'FAILED'}\t{name}\tours={ours}\twant={want}" for name, ours, want, ok in checks]
    if real:
        os.makedirs(os.path.join(HERE, "..", "out"), exist_ok=True)
        with open(os.path.join(HERE, "..", "out", "checks.txt"), "w") as f:
            f.write("Checks on made-up answers (not the authors' data)\n" + "\n".join(lines) + "\n")
    print(f"{len(checks) - len(failed)} of {len(checks)} checks passed")
    for l in lines:
        if l.startswith("FAILED"):
            print(l)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
