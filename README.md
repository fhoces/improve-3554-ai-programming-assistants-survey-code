# Improvement of "A Large-Scale Survey on the Usability of AI Programming Assistants: Successes and Challenges" (Liang, Yang and Myers)

ICSE 2024 (46th International Conference on Software Engineering), Lisbon, April 2024. Also arXiv 2303.17125.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from the survey answers, as exported by Qualtrics, to the shares of Table 2 of the paper (the reasons for using
and for not using AI programming assistants). The authors did not publish the answers, so the code has only run on made-up answers.
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2303.17125 (version 2), also in the ICSE 2024 proceedings.
- **The questionnaire** (the authors' supplemental materials, public): figshare, https://doi.org/10.6084/m9.figshare.22355017.v1, file
  "Survey Instrument.docx". Download it and put it in `improved/inputs/`. Its checksum is in `improved/inputs/SOURCES.tsv`. The same deposit holds
  three codebooks of the open answers, which this improvement does not use.
- **The survey answers**: held by the authors, not published.

## Running

Python 3 with python-docx. From `improved/`, with the questionnaire in `inputs/`:

    python3 test/test_all.py inputs        # 98 checks on made-up answers
    python3 test/plant_errors.py inputs    # 8 planted errors, each must be caught
    python3 code/run_all.py inputs out/run # with the answers as inputs/answers.csv; without them it lists the questionnaire and stops

The layout expected of the answers file and every choice the paper leaves open are in `improved/code/settings.json` and `improved/out/choices.tsv`.
