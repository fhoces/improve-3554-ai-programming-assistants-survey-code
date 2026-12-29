# Improvement report: usability survey of AI programming assistants

| | |
|---|---|
| Study | A Large-Scale Survey on the Usability of AI Programming Assistants: Successes and Challenges |
| Authors | Jenny T. Liang, Chenyang Yang and Brad A. Myers, 2024 (ICSE 2024) |
| Version used | arXiv 2303.17125 version 2 (17 September 2023), in the ICSE 2024 layout: https://arxiv.org/abs/2303.17125 |
| Census score before | 3 of 7: method described in detail; the authors publish the questionnaire and three codebooks, and no answers and no code |
| Census score after | 4 of 7: code from the paper and the authors' questionnaire, from the survey answers to the shares of Table 2; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 4.01 dollars at API list prices: 2.05 for the searches, the code and its checks and 1.96 for the second check and this repository |

## 1. Summary
The authors published their questionnaire and three codebooks, but not the survey answers and not the code that turns the answers into the shares of their Table 2.
This improvement adds that code: it reads the authors' questionnaire file for every question name, row and scale code, and computes the share of participants who rate each reason as important, from answers laid out as a Qualtrics export of that questionnaire.
The answers are not public, so the code has only run on made-up answers; it shows that the method is complete enough to code, not that the printed shares come out of the authors' data.

## 2. What the authors published
- The paper says that the survey instrument and codebooks are in its supplemental materials (Section 9, the conclusion, and reference 37).
- figshare deposit 10.6084/m9.figshare.22355017, version 1, published 17 September 2023: four files, the survey instrument (Word) and three codebooks (Excel). No answers, no code. Checked through the figshare interface on 28 December 2026: one version, the same four files.
- Searched again on 28 December 2026 for the answers: figshare search, Zenodo, DataCite (which covers Dryad, Harvard Dataverse, openICPSR, Mendeley Data and figshare), GitHub repositories by title words, and the first author's GitHub account (two repositories, neither about this survey). Nothing found.
- The publisher's page (dl.acm.org) refuses automated access, so a supplement listed there was not seen.

## 3. What was improved
`code/instrument.py` reads the authors' questionnaire file and lists every question with its rows and scale points and the codes Qualtrics uses in its exports. No question wording or code is typed into our code.

`code/run_all.py` takes a folder with the questionnaire and an answers file. It keeps the responses that passed the consent items and are not survey previews, marks as users those who use any assistant at least monthly (Always, Often, Sometimes or Rarely on the usage question), and computes, for each reason of Table 2, the share who answered Very important or Important. Panel A (reasons for using) is computed on users, panel B (reasons for not using) on the others. It writes the counts at each step, the shares with their counts, and the questionnaire as a table. Without an answers file it writes the questionnaire table and stops with a message.

`code/settings.json` holds every choice the paper leaves open, each with its place in the paper.

`test/` holds a generator of made-up answers in the same layout (430 rows: 410 responses, 10 previews and 10 refusals of consent, with blanks), the tests, and a script that plants errors.

## 4. How it was checked
- 98 checks on made-up answers whose true counts come from how each made-up person was built, not from the rules of our code: the counts at each step (430 read, 410 kept, the users, the others), and for each of the 15 items the number who answered, the number who rated it important and the share, under the default denominator and under the switch "all in the base". All passed.
- Each item found by the code sits in the questionnaire file as "text (code)", read without our parser; each item is matched to a keyword of Table 2 read apart from the settings.
- Eight planted errors, each caught by the tests: a reversed scale, only "Very important" counted, "tried but gave up" counted as use, users taken from one row of the usage question, M1 and M2 swapped, previews kept, refusals of consent kept, blanks in the denominator. The swap of M1 and M2 was not caught by the first version of the tests; the keyword check was added for it.
- The whole run was repeated from a clean copy in a new folder: the same outputs, byte for byte.
- A second check by a separate agent, which wrote its own rule from the paper and the questionnaire before reading the code and ran it on the same made-up answers: the same counts and shares (M1 132 of 291, M2 45 of 294), under the default and under each switch. It planted two errors of its own, both caught: "at least monthly" read as weekly or more, and a user with any blank reason dropped from every share. Not covered by the tests: the switch "finished only", and answer codes outside the five scale points.

## 5. What it does not do
- It does not reproduce 86 percent or 76 percent. The authors' answers are not public, and made-up answers prove nothing about the printed shares.
- The base of the main output is not all 410 respondents. By Section 4.2 the shares of panel A are among participants who use an assistant at least monthly, a number the paper does not print.
- It does not rebuild the coded answers to open questions (Sections 4.3, 4.4 and 6), Table 1, or Tables 3 and 4.
- It does not define the right-hand italic number of Table 2. It is computed as the share in the bottom two points, as a diagnostic only.

## 6. Choices the paper does not state
Details in `out/choices.tsv` and `code/settings.json`.
- Screening to the 410 responses: consent Yes to all three consent items and not a preview. Alternatives: also require a finished survey; no screening.
- Which tools count for "at least monthly": all six rows of the usage question, Other included (Table 1 lists a write-in tool). Alternative: the five named tools.
- Important: the top two of five points, as Section 3.3 says.
- Denominator: those who answered the item, because every question was optional. Alternative: everyone in the base.
- Layout of the answers: a Qualtrics export with numeric codes, three header rows and matrix columns named question_row code. Both are settings.

## 7. How to get the data
- The questionnaire: figshare, https://doi.org/10.6084/m9.figshare.22355017.v1, file "Survey Instrument.docx" (sha256 in `inputs/SOURCES.tsv`). Free, no sign-in.
- The answers: held by the authors and not published. The consent form says that de-identified data may be shared with other researchers. Not requested in this improvement.

## 8. How to run it
Python 3.11 with python-docx 1.2.0. From the folder `improved/`, with the questionnaire downloaded from figshare into a folder of inputs (here `inputs/`):
- `python3 code/run_all.py inputs [output folder]`: without the answers it writes the questionnaire as a table and stops with a message; with the answers as `inputs/answers.csv` it writes the counts and the shares.
- `python3 test/test_all.py inputs` (98 checks on made-up answers)
- `python3 test/plant_errors.py inputs` (8 planted errors)

## 9. Files
- `improved/code/`: instrument.py, run_all.py, settings.json.
- `improved/test/`: make_fake.py, test_all.py, plant_errors.py.
- `improved/out/`: checks.txt, choices.tsv, planted.txt, and the counts of a run on made-up answers (`made-up-run/`), marked as such. The table of shares and the table of the questionnaire are left out because they repeat the authors' wording; running the code writes them.
- `improved/inputs/SOURCES.tsv`: where the questionnaire comes from, with its checksum. Nothing of the authors is copied here.
