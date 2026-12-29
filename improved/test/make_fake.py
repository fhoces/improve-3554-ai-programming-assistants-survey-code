"""Made-up answers laid out as a Qualtrics CSV export of the authors' questionnaire. NOT the authors' data.

Usage: python3 test/make_fake.py <questionnaire.docx> <output folder> [seed]
Writes answers.csv (three header rows, numeric codes, blanks where a person skipped) and truth.json.
The truth is counted from how each made-up person was built (their role), not with the rules of code/run_all.py.
Sizes follow the paper: 410 responses after screening, plus 10 survey previews and 10 refusals of consent.
"""
import csv
import json
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "code"))
from instrument import read_instrument  # noqa: E402  (layout only: question ids, row codes, scale codes)

META = ["StartDate", "EndDate", "Status", "Progress", "Duration (in seconds)", "Finished", "RecordedDate",
        "ResponseId", "DistributionChannel", "UserLanguage"]


def main():
    inst, outdir = sys.argv[1], sys.argv[2]
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 3554
    rng = random.Random(seed)
    qs, order = read_instrument(inst)
    os.makedirs(outdir, exist_ok=True)

    # Columns in the order of the questionnaire.
    cols, texts = [], []
    for q in order:
        Q = qs[q]
        if Q["rows"]:
            for t, c in Q["rows"]:
                cols.append(f"{q}_{c}")
                texts.append(f"{Q['text']} - {t}")
        elif Q["choices"] or q != "Q1":
            cols.append(q)
            texts.append(Q["text"])
    names = META + cols

    q5 = qs["Q5"]
    tools = [c for t, c in q5["rows"]]
    other = [c for t, c in q5["rows"] if t.startswith("Other")][0]
    named = [c for c in tools if c != other]
    sc5 = {t.split(" (")[0].split(".")[0]: c for t, c in q5["scale"]}
    monthly = [sc5["Always"], sc5["Often"], sc5["Sometimes"], sc5["Rarely"]]
    gaveup = [c for t, c in q5["scale"] if t.startswith("I have tried")][0]
    dontknow = [c for t, c in q5["scale"] if t.startswith("I don't know")][0]
    yes = [c for t, c in qs["Q2"]["choices"] if t == "Yes"][0]
    no = [c for t, c in qs["Q2"]["choices"] if t == "No"][0]

    # Each made-up item has its own chance of a top-two answer, so that swapped items give different shares.
    p_top = {}
    for q in ("Q11", "Q6"):
        for i, (t, c) in enumerate(qs[q]["rows"]):
            p_top[(q, c)] = 0.15 + 0.7 * ((i * 37) % 11) / 10

    def matrix_answers(q, rec, p_skip=0.08):
        for t, c in qs[q]["rows"]:
            if rng.random() < p_skip:
                continue
            if rng.random() < p_top[(q, c)]:
                rec[f"{q}_{c}"] = rng.choice([1, 2])
            else:
                rec[f"{q}_{c}"] = rng.choice([3, 4, 5])

    people = []
    roles = (["user"] * 290 + ["user_rarely_only"] * 15 + ["user_other_only"] * 10 + ["gaveup"] * 35 +
             ["dontknow"] * 50 + ["blank_usage"] * 10 + ["preview"] * 10 + ["refused"] * 10)
    rng.shuffle(roles)
    for i, role in enumerate(roles):
        rec = {"Status": 0 if role != "preview" else 1, "ResponseId": f"R_fake{i:04d}",
               "DistributionChannel": "preview" if role == "preview" else "anonymous", "UserLanguage": "EN",
               "StartDate": "2023-01-15 10:00:00", "EndDate": "2023-01-15 10:15:00",
               "RecordedDate": "2023-01-15 10:15:00", "Duration (in seconds)": rng.randint(300, 1800)}
        if role == "refused":
            rec.update({"Q2": yes, "Q3": yes, "Q4": no, "Progress": 5, "Finished": 1})
            people.append((role, rec))
            continue
        rec.update({"Q2": yes, "Q3": yes, "Q4": yes, "Progress": 100, "Finished": 1 if rng.random() > 0.1 else 0})
        if role in ("user", "preview"):
            for c in tools:
                rec[f"Q5_{c}"] = rng.choice(monthly + [gaveup, dontknow, dontknow])
            rec[f"Q5_{rng.choice(named)}"] = rng.choice(monthly)
        elif role == "user_rarely_only":
            for c in tools:
                rec[f"Q5_{c}"] = rng.choice([gaveup, dontknow])
            rec[f"Q5_{rng.choice(named)}"] = sc5["Rarely"]
        elif role == "user_other_only":
            for c in tools:
                rec[f"Q5_{c}"] = dontknow
            rec[f"Q5_{other}"] = rng.choice(monthly)
        elif role == "gaveup":
            for c in tools:
                rec[f"Q5_{c}"] = rng.choice([gaveup, dontknow])
            rec[f"Q5_{rng.choice(tools)}"] = gaveup
        elif role == "dontknow":
            for c in tools:
                if rng.random() > 0.1:
                    rec[f"Q5_{c}"] = dontknow
        if role.startswith("user"):
            matrix_answers("Q11", rec)
        elif role == "preview":
            for t, c in qs["Q11"]["rows"]:
                rec[f"Q11_{c}"] = 5
        else:
            matrix_answers("Q6", rec)
        people.append((role, rec))

    with open(os.path.join(outdir, "answers.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(names)
        w.writerow(META + texts)
        w.writerow(META + [json.dumps({"ImportId": c}) for c in cols])
        for role, rec in people:
            w.writerow([rec.get(n, "") for n in names])

    # Truth, counted from the roles.
    kept = [(r, x) for r, x in people if r not in ("preview", "refused")]
    users = [x for r, x in kept if r.startswith("user")]
    non = [x for r, x in kept if not r.startswith("user")]
    truth = {"answers read": len(people), "kept": len(kept), "users": len(users), "nonusers": len(non),
             "users_named_rows_only": len([1 for r, x in kept if r in ("user", "user_rarely_only")]),
             "items": {}}
    for q, base in (("Q11", users), ("Q6", non)):
        for t, c in qs[q]["rows"]:
            vals = [x.get(f"{q}_{c}") for x in base]
            ans = [v for v in vals if v is not None]
            top = sum(v in (1, 2) for v in ans)
            truth["items"][f"{q}_{c}"] = {"n_base": len(vals), "n_answered": len(ans), "n_important": top,
                                          "share_answered": round(top / len(ans), 4),
                                          "share_all": round(top / len(vals), 4)}
    with open(os.path.join(outdir, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print(f"made-up answers: {len(people)} rows, {len(kept)} kept, {len(users)} users")


if __name__ == "__main__":
    main()
