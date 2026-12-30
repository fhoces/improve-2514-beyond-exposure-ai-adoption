# Improvement report: Beyond Exposure: Predicting AI Adoption Based on Comparative Advantage

| | |
|---|---|
| Study | Beyond Exposure: Predicting AI Adoption Based on Comparative Advantage |
| Authors | Ilse Lindenlaub, Ryungha Oh, María Alejandra Rodríguez and Laura Veldkamp, 2026 |
| Version used | Cowles Foundation Discussion Paper 2532, May 22, 2026, https://cowles.yale.edu/sites/default/files/2026-06/d2532.pdf (also NBER Working Paper 35271). Page numbers below are those of the PDF file |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written by the census project, not run on the authors' data; mark "our code" |
| Date | 18 December 2026 (searches, code, checks); 21 December 2026 (second run, three corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second run, corrections, report), under the census project's improvement protocol |
| Cost | 13.19 dollars at API list prices: 10.03 for the plan, code and checks of 18 December and 3.16 for the second check. The estimate before the work was 6 to 13 dollars |

## 1. Summary
The paper builds an index of AI adoption by occupation from German survey and wage records. Its full model accounts for
56 percent of the variation in adoption across occupations (R2 of 0.561, Table 4, page 33; the abstract says 60%),
against 14 percent for a model with AI exposure alone. The authors published no code, and the records are confidential.
This work adds Python code for every step behind Table 4, which moves the study from 2 to 3 of 6: code now exists,
though Table 4 cannot be computed without the records.

## 2. What the authors published
The paper only. Places searched on 18 December 2026:

- GitHub: searches on the title, on phrases of it and on each author's name. One author's website repository holds the
  paper's PDF and no code. Nothing else for this paper.
- Two authors' websites (Lindenlaub, Rodríguez): the paper, with no code or data.
- Zenodo, Harvard Dataverse and OSF: no deposit of these authors for this paper.
- The Cowles Foundation and Becker Friedman Institute pages of the paper: the PDF only.
- Not searched, because the site refused the script or failed: openICPSR, one author's Columbia University page, the CEPR
  and VoxEU pages, and the NBER page of the paper (an earlier saved copy of the NBER page lists no materials).

## 3. What was improved
- **AI productivity by task** (`code/01_exposure.py`, `code/table_f4.py`). Averages the public exposure labels of
  Eloundou et al. (2024) over the O*NET work activities and the paper's nine tasks, and turns them into AI productivity,
  1/(1 - exposure). This step runs on real public data.
- **Task weights** (`code/02_task_weights.py`). The weight of each task in each US occupation, from O*NET importance
  ratings, and a function that carries the weights to German occupations given a crosswalk file.
- **Wage step** (`code/03_wage_regression.py`). The wage regression, equation (9), and the productivity of each worker
  characteristic in each task, equation (10) (page 25 and Appendix E.1).
- **Adoption model** (`code/04_model.py`). The adoption probability, equation (5), the shares by occupation, the
  minimum-distance fit of the four models, and Table 4: R2, correlation, AIC and BIC.
- **Checks** (`code/05_public_checks.py` and `test/`), described in section 4.

## 4. How it was checked
The census project's agents ran the checks on 18 December and again on 21 December 2026, in a fresh copy. The files computed
from public data came out identical.

- **Exposure of 37 work activities, against Table F.4 (page 72): partial.** 23 of 37 match, meaning a gap of at most
  0.005. The largest gap is 0.048. The rank correlation is 0.99. The cause of the misses is not known. The authors may
  have used another O*NET release, which was not tested.
- **AI productivity of the nine tasks, against Table 5 (page 35): 8 of 9 within 4 percent.** Technical Activities misses.
  The way to average activities into tasks is not printed. Three ways were listed before the run, and the one closest to
  this column was kept, so part of the agreement comes from that selection.

| Task | Ours | Printed | Gap |
|---|---|---|---|
| Information Input | 1.654 | 1.657 | -0.2% |
| Identifying Objects | 1.306 | 1.314 | -0.6% |
| Information Processing | 2.100 | 2.112 | -0.6% |
| Reasoning/Decision | 2.137 | 2.140 | -0.1% |
| Manual Work Activities | 1.038 | 1.038 | 0.0% |
| Technical Activities | 2.439 | 2.711 | -10.0% |
| Communicating and Interacting | 1.530 | 1.544 | -0.9% |
| Coordinating/Developing | 1.485 | 1.481 | +0.3% |
| Administering | 1.809 | 1.767 | +2.3% |

- **Arithmetic on Table 4: agrees.** The gap between the printed AIC and BIC implies 1, 9, 10 and 15 parameters, as in
  the code. The four rows imply one common denominator of R2 (about 5,936), as in the code. The minimized objective of the
  second model comes out at 3,121, the number printed in Table F.5. This tests the paper's numbers against each other. It
  is not a run on the authors' data.
- **Execution on made-up data: passed, 28 of 28 checks.** The chain runs from start to end at the paper's sample size. The parameters
  used to make up the data come back. No number from the made-up files is kept.

The second look on 21 December found three errors, all corrected. None changes a number computed from public data:

- The default wage step gave each occupation its own industry, state and year effects. Equation (9) has effects common to
  all occupations. The old version made an occupation's intercept depend on which industries it had. A new test, with
  industries that differ by occupation, failed before the correction and passes after it.
- The count for Table F.4 was given as 21 of 37. Two activities with gaps of 0.0048 had been counted as misses. The
  counts now come from a script, and a test covers the rule.
- One made-up check, the run with the alternative switches, was on file as passed and failed in a fresh copy. The model
  script did not create the output folder it was given. It now does.

## 5. What it does not do
- It does not reproduce Table 4 or the other estimates of the paper. The wage step and the adoption model were run on
  made-up files only.
- It gives no US estimate. The adoption and wage data are German. Only the exposure labels and task weights are for US
  occupations.
- It does not include the standard errors of Table 5, the individual-level estimation (Appendix F.2), the robustness
  tables, or the exercises of Section 5.
- It does not build the crosswalk from US to German occupations.

## 6. Choices the paper does not state
All 31 are in `out/choices.tsv`, with the page of the paper and the reason. The ones that matter most:

- Exposure labels: those given by GPT-4. The human labels match 1 of 37 values of Table F.4.
- Averaging activities into the nine tasks: over all pairs of a job task and a detailed activity.
- Predicted wage: the sum of the task productivities and the occupation price. Switch: `--wage raw`.
- Wage records: used as supplied. The paper gives the years and no other sample rule, and does not mention top-coding.
- Survey weights: used at the scale supplied. The scale changes AIC and BIC, and not R2 or the estimates.
- Overhead cost: normal, cut below at zero. Switch: `--trunc none`.
- Occupations: all are kept. The rule that gives the paper's 129 occupations is not printed. Switch: `--min-workers`.

## 7. How to get the data
- **Exposure labels** (Eloundou et al.): public, https://github.com/openai/GPTs-are-GPTs, file `data/full_labelset.tsv`.
- **O*NET 27.2**: public, https://www.onetcenter.org/dl_files/database/db_27_2_text.zip (CC BY 4.0). Unzip it so that the
  folder is `inputs/onet/db_27_2_text/`. `inputs/SOURCES.tsv` has the checksums of both files.
- **DiWaBe 2.0 survey, linked to the IEB employment records**: confidential. The paper says the 2024 wave will become
  available through the Research Data Centre (FDZ) of the German Federal Employment Agency (page 14).
- **LIAB, linked employer-employee data**: provided by the same centre, on application (page 15).
- **Crosswalk from German to US occupations**: the paper names the route, KldB 2010 to ISCO-08 to SOC, and no file.

Only the two public files were obtained. The repository holds no input data.

Whoever runs the code on the records can compare with Table 4. The main output matches if the R2 of the full model is
within 10 percent of 0.561 (the census match rule since 29 December 2026; 4 percent when this was written) and the four models keep their order.

## 8. How to run it
Python 3 with pandas, numpy and scipy. Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4 and scipy 1.13.1.

From the folder `improved/`:

```
python3 code/01_exposure.py
python3 code/05_public_checks.py
python3 code/02_task_weights.py
python3 code/03_wage_regression.py --data DIR
python3 code/04_model.py --data DIR --zai out/task_zai_chosen.csv
python3 test/run_tests.py
```

The first three need the two public files. The next two need the confidential records, in the layout of `README.md`. The
last needs no confidential data and takes about three minutes with `OMP_NUM_THREADS=1` set, and much longer without it.

## 9. Files
- The authors published no code or data, so there are no original materials to point to but the paper.
- improved/ (the files of this work): `README.md`; `code/`, the scripts; `out/`, the choices, the checks, and the exposure
  and task weights computed from public data; `test/`, the made-up data, the tests and their result; `inputs/SOURCES.tsv`,
  the addresses and checksums of the public files.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. The rules for a match stated in this file are those in force when it was written (within 4 percent, and in some cases rounding to the printed digits). Under the new rule the level of this study, 3 of 6, does not change. Of the nine values of Table 5, Technical Activities lies 10.03 percent below the printed value (2.439 against 2.711), just outside the new threshold; the other eight are within 4 percent. The rest of the chain has run only on made-up records, so the level does not rest on these numbers.
