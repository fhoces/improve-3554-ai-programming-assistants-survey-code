"""From the survey answers to the shares of Table 2 of Liang, Yang and Myers (ICSE 2024).

Usage: python3 code/run_all.py <inputs folder> [<output folder>] [<settings file>]
The inputs folder must hold the authors' questionnaire (Survey Instrument.docx, figshare 10.6084/m9.figshare.22355017)
and the answers as a Qualtrics CSV export with numeric codes (answers.csv). The answers are not public: this code was
only ever run on made-up answers.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from instrument import read_instrument, find_row, scale_codes, choice_code  # noqa: E402


def load_settings(path):
    with open(path) as f:
        return json.load(f)


def read_answers(path, skip):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit("STOP: the answers file is empty")
    names = rows[0]
    data = rows[1 + skip:]
    return [dict(zip(names, r)) for r in data], names


def code_of(value):
    value = (value or "").strip()
    if value == "":
        return None
    return int(float(value))


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    inputs = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "out")
    settings = load_settings(sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "settings.json"))
    os.makedirs(out, exist_ok=True)

    inst_path = os.path.join(inputs, settings["instrument_file"])
    if not os.path.exists(inst_path):
        raise SystemExit(f"STOP: the questionnaire is missing: {settings['instrument_file']} in the inputs folder")
    qs, order = read_instrument(inst_path)

    # 1. The questionnaire as a table: every question, row and scale point with its export code.
    with open(os.path.join(out, "instrument_items.tsv"), "w") as f:
        f.write("question\tkind\tcode\ttext\n")
        for q in order:
            f.write(f"{q}\tquestion\t\t{qs[q]['text'][:200]}\n")
            for t, c in qs[q]["scale"]:
                f.write(f"{q}\tscale\t{c}\t{t}\n")
            for t, c in qs[q]["rows"]:
                f.write(f"{q}\trow\t{c}\t{t}\n")
            for t, c in qs[q]["choices"]:
                f.write(f"{q}\tchoice\t{c}\t{t}\n")

    ans_path = os.path.join(inputs, settings["answers_file"])
    if not os.path.exists(ans_path):
        raise SystemExit(f"STOP: no answers file ({settings['answers_file']}) in the inputs folder. The authors did not "
                         "publish their answers; the questionnaire table is written to instrument_items.tsv.")
    rows, names = read_answers(ans_path, settings["C7_header_rows_below_names"])
    col = lambda q, r: settings["C7_column_pattern"].format(question=q, row=r)

    # 2. Screening to the responses (C1).
    s1 = settings["C1_screening"]
    log = [f"answers read\t{len(rows)}"]
    kept = []
    for r in rows:
        if s1["drop_preview"] and r.get("DistributionChannel", "") == s1["preview_channel_value"]:
            continue
        ok = all(code_of(r.get(q)) == choice_code(qs[q], s1["consent_label"]) for q in s1["consent_questions"])
        if not ok:
            continue
        if s1["require_finished"] and code_of(r.get("Finished")) != 1:
            continue
        kept.append(r)
    log.append(f"responses kept by the screening (C1)\t{len(kept)}")

    # 3. Users: any counted row of the usage question at least monthly (C2, C3).
    s2 = settings["C2_C3_users"]
    uq = qs[s2["usage_question"]]
    urows = [c for t, c in uq["rows"] if s2["usage_rows"] == "all" or not t.startswith("Other")]
    ucodes = set(scale_codes(uq, s2["user_scale_label_prefixes"]))
    for c in urows:
        if col(uq["id"], c) not in names:
            raise SystemExit(f"STOP: column {col(uq['id'], c)} is missing from the answers")
    users = [r for r in kept if any(code_of(r.get(col(uq["id"], c))) in ucodes for c in urows)]
    nonusers = [r for r in kept if not any(code_of(r.get(col(uq["id"], c))) in ucodes for c in urows)]
    log.append(f"users at least monthly (C2, C3)\t{len(users)}")
    log.append(f"other responses (panel B base)\t{len(nonusers)}")

    # 4. Shares of Table 2 (C4, C5, C6).
    t2 = settings["table2_items"]
    mode = settings["C5_denominator"]["mode"]
    res = [("item", "question", "row_code", "base", "n_base", "n_answered", "n_important", "share_important",
            "n_bottom", "share_bottom_diagnostic", "row_text")]
    for panel, base_rows, label in (("A", users, "users"), ("B", nonusers, "non-users")):
        q = qs[t2[panel + "_question"]]
        imp = set(scale_codes(q, settings["C4_important"]["label_prefixes_exact"], exact=True))
        bot = set(scale_codes(q, settings["C6_right_number"]["label_prefixes_exact"], exact=True))
        for item, prefix in t2[panel].items():
            text, rc = find_row(q, prefix)
            c = col(q["id"], rc)
            if c not in names:
                raise SystemExit(f"STOP: column {c} ({item}) is missing from the answers")
            vals = [code_of(r.get(c)) for r in base_rows]
            answered = [v for v in vals if v is not None]
            n_imp = sum(v in imp for v in answered)
            n_bot = sum(v in bot for v in answered)
            den = len(answered) if mode == "answered" else len(vals)
            share = n_imp / den if den else float("nan")
            sbot = n_bot / den if den else float("nan")
            res.append((item, q["id"], rc, label, len(vals), len(answered), n_imp, f"{share:.4f}", n_bot,
                        f"{sbot:.4f}", text))
    with open(os.path.join(out, "table2_shares.tsv"), "w") as f:
        for r in res:
            f.write("\t".join(str(x) for x in r) + "\n")
    with open(os.path.join(out, "counts.tsv"), "w") as f:
        f.write("step\tcount\n" + "\n".join(log) + "\n")
    print("\n".join(log))
    for r in res[1:3]:
        print(f"{r[0]}: {float(r[7]) * 100:.1f} percent important ({r[6]} of {r[5] if mode == 'answered' else r[4]})")


if __name__ == "__main__":
    main()
