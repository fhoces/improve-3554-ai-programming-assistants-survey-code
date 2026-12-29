"""Read the authors' questionnaire (a Qualtrics export to Word) into a table of questions, rows and scale points.

Each question starts with a paragraph "Q<n> <text>". A matrix question is followed by a table whose first row holds
the scale points ("Very important (1)", ...) and whose other rows hold the statements ("To finish ... (6)").
A single-choice question is followed by paragraphs "Yes  (1)". The number in brackets is the code Qualtrics uses in
its exports. Nothing here is typed from the questionnaire: all names and codes come from the file.
"""
import re
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

CODE = re.compile(r"^(.*?)\s*\((\d+)\)\s*$")
QSTART = re.compile(r"^(Q\d+)\s+(.*)$", re.S)


def clean(text):
    return " ".join(text.replace("\u2019", "'").replace("\u2018", "'").split())


def split_code(text):
    m = CODE.match(clean(text))
    if not m:
        return None
    return m.group(1).strip(), int(m.group(2))


def read_instrument(path):
    d = docx.Document(path)
    questions = {}
    order = []
    cur = None
    for child in d.element.body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            text = Paragraph(child, d).text.strip()
            if not text:
                continue
            m = QSTART.match(text)
            if m:
                cur = {"id": m.group(1), "text": clean(m.group(2)), "scale": [], "rows": [], "choices": []}
                questions[cur["id"]] = cur
                order.append(cur["id"])
            elif cur is not None and not cur["rows"]:
                sc = split_code(text)
                if sc:
                    cur["choices"].append(sc)
        elif tag == "tbl" and cur is not None:
            tb = Table(child, d)
            rows = []
            for r in tb.rows:
                cells, seen = [], []
                for c in r.cells:
                    if not seen or seen[-1] is not c._tc:
                        seen.append(c._tc)
                        cells.append(clean(c.text))
                rows.append(cells)
            if not rows:
                continue
            header = [split_code(x) for x in rows[0][1:] if x]
            if header and all(header) and not cur["scale"]:
                cur["scale"] = header
                for r in rows[1:]:
                    sc = split_code(r[0]) if r and r[0] else None
                    if sc:
                        cur["rows"].append(sc)
    return questions, order


def find_row(question, prefix):
    hits = [(t, c) for t, c in question["rows"] if t.startswith(clean(prefix))]
    if len(hits) != 1:
        raise SystemExit(f"STOP: '{prefix}' matches {len(hits)} rows of {question['id']}, expected exactly 1")
    return hits[0]


def scale_codes(question, prefixes, exact=False):
    out = []
    for p in prefixes:
        hits = [c for t, c in question["scale"] if (t == p if exact else t.startswith(p))]
        if len(hits) != 1:
            raise SystemExit(f"STOP: scale label '{p}' matches {len(hits)} points of {question['id']}")
        out.append(hits[0])
    return out


def choice_code(question, label):
    hits = [c for t, c in question["choices"] if t == label]
    if len(hits) != 1:
        raise SystemExit(f"STOP: choice '{label}' matches {len(hits)} choices of {question['id']}")
    return hits[0]
