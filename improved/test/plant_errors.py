"""Plant errors of the kinds the paper invites in a copy of code/ and check that test_all.py fails on each.
Usage: python3 test/plant_errors.py <inputs folder>. Exit code 0 when every planted error is caught.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "code")


def settings_change(fn):
    def apply(d):
        p = os.path.join(d, "settings.json")
        s = json.load(open(p))
        fn(s)
        json.dump(s, open(p, "w"))
    return apply


def code_change(old, new):
    def apply(d):
        p = os.path.join(d, "run_all.py")
        s = open(p).read()
        assert old in s, old
        open(p, "w").write(s.replace(old, new, 1))
    return apply


PLANTS = {
    "reversed scale (bottom two counted as important)":
        settings_change(lambda s: s["C4_important"].update(label_prefixes_exact=["Slightly important",
                                                                                   "Not important at all"])),
    "only 'Very important' counted":
        settings_change(lambda s: s["C4_important"].update(label_prefixes_exact=["Very important"])),
    "'tried but gave up' counted as a user":
        settings_change(lambda s: s["C2_C3_users"].update(
            user_scale_label_prefixes=["Always", "Often", "Sometimes", "Rarely", "I have tried"])),
    "users from one row of the usage question only":
        code_change('urows = [c for t, c in uq["rows"]', 'urows = [c for t, c in uq["rows"][:1]'),
    "M1 and M2 swapped":
        settings_change(lambda s: s["table2_items"]["A"].update(M1="To finish my programming tasks faster",
                                                                M2="To have an autocomplete")),
    "previews kept":
        settings_change(lambda s: s["C1_screening"].update(drop_preview=False)),
    "refusals of consent kept":
        settings_change(lambda s: s["C1_screening"].update(consent_questions=["Q2"])),
    "blanks in the denominator although the switch says answered":
        code_change('den = len(answered) if mode == "answered" else len(vals)', 'den = len(vals)'),
}


def main():
    inputs = sys.argv[1]
    caught = 0
    for name, apply in PLANTS.items():
        d = tempfile.mkdtemp(prefix="plant3554_")
        try:
            cd = os.path.join(d, "code")
            shutil.copytree(CODE, cd, ignore=shutil.ignore_patterns("__pycache__"))
            apply(cd)
            p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "test_all.py"), inputs, cd],
                               capture_output=True, text=True)
            ok = p.returncode != 0
            caught += ok
            print(f"{'caught' if ok else 'NOT CAUGHT'}\t{name}\t{p.stdout.splitlines()[0] if p.stdout else ''}")
        finally:
            shutil.rmtree(d, ignore_errors=True)
    print(f"{caught} of {len(PLANTS)} planted errors caught")
    sys.exit(0 if caught == len(PLANTS) else 1)


if __name__ == "__main__":
    main()
