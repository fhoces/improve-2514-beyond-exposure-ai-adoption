# Beyond Exposure (Lindenlaub, Oh, Rodriguez and Veldkamp, 2026): code written from the paper

The authors published no code and no data. Their data are confidential: the DiWaBe 2.0 employee survey of 2024 linked
to the IEB records, and the LIAB linked employer-employee data, both used on site or by remote execution at the
Research Data Centre (FDZ) of the German Federal Employment Agency at the IAB. This folder holds code written from the
paper (Cowles Foundation Discussion Paper 2532, 22 May 2026; NBER Working Paper 35271) for the chain behind Table 4,
ready to run on those data, plus one step run on public data and checked against the paper's tables.

## What each script does

- `code/table_f4.py`: Table F.4 typed by hand (the 37 O*NET leaf GWAs, their cluster among the nine tasks, the printed
  exposure) and the printed AI productivity of Table 5.
- `code/01_exposure.py` (public data): task exposure from the Eloundou et al. labels, averaged to DWAs, leaf GWAs and the
  nine clusters, and AI productivity Z_AI = 1/(1 - e_k). Writes `out/leaf_gwa_exposure.csv` and `out/task_zai.csv`
  (every variant). The chosen variant goes to `out/task_zai_chosen.csv` (columns k, zai).
- `code/02_task_weights.py` (public data, O*NET part): task weights alpha_ok at O*NET-SOC level from task importance,
  normalized within occupation (`out/task_weights_onet.csv`), and `map_to_kldb()`, which turns them into weights for
  German 3-digit KldB 2010 occupations given a crosswalk file (columns kldb3, soc).
- `code/03_wage_regression.py` (LIAB): the wage regression (9) and the task coefficients from system (10); the constant
  and the occupation prices log p_o as in Appendix E.1.
- `code/05_public_checks.py`: compares the output of 01 with Tables F.4 and 5, does the arithmetic on Table 4, and writes
  `out/checks.txt`.
- `code/04_model.py` (DiWaBe-IEB): worker productivity per wage, the adoption probability (5), occupation shares (6),
  the minimum-distance fit of the four specifications (Exposure, User Cost, Comparative Advantage, Full) and Table 4
  (R2, correlation, MAIC, MBIC), with the parameters and the predicted shares.
- `code/common.py`: the worker characteristics of the wage regression and the overhead-cost shifters.
- `test/make_data.py`, `test/run_tests.py`: made-up files drawn from the model with planted parameters, and the checks.
  Results are only "passed" or "failed", in `test/RESULT.txt`. The made-up sets are deleted at the end of each run.

## Input layout (one folder, CSV with a header; lines starting with # are skipped)

- `liab.csv` (LIAB, 2015 to 2019, one row per person and spell or year): pid, year, month, occ3 (KldB 2010 3-digit),
  logwage, female (0/1), educ (1 low, 2 mid, 3 high), age, exper (cumulative years employed in the data), ind2 (2-digit
  industry), logfirmsize, firmage, state.
- `history.csv`: pid, year, occ3, cum_years (years worked in occ3 up to that year), for task-specific experience.
- `alpha.csv`: occ3, alpha_1 .. alpha_9 (task weights, rows sum to one), from `02_task_weights.py` and a crosswalk.
- `diwabe.csv` (DiWaBe 2.0 linked to the IEB): pid, occ3, adopt (1 if AI is used at least sometimes for at least one
  task), weight (survey weight), female, educ, age, exper.
- `history_diwabe.csv`: pid, occ3, cum_years, up to the survey.
- The AI productivity file: columns k (1 to 9, in the task order of Table 5) and zai.

## How to run

    python3 code/01_exposure.py
    python3 code/05_public_checks.py
    python3 code/02_task_weights.py [--split equal|full]
    python3 code/03_wage_regression.py --data DIR [--method byocc|interacted]
    python3 code/04_model.py --data DIR --zai out/task_zai_chosen.csv [--starts 3] [--wage fitted|raw]
                             [--trunc lower|none] [--tss-mean omega|w] [--min-workers 1]
    python3 test/run_tests.py

Python 3 with pandas, numpy and scipy. Set `OMP_NUM_THREADS=1`: the fit is much slower with many threads. The wage regression holds the controls in a dense matrix; at LIAB size, run it on
the FDZ servers with enough memory or replace it by a fixed-effects package. The model fit takes minutes per
specification at the paper's size (about 6,100 workers, 129 occupations).

## Switches and the pages of the paper they rest on

Every choice the paper does not settle is in `out/choices.tsv` (choice, options, chosen, why, page). The main ones:
the wage step method (`--method`), the predicted wage (`--wage`), the truncation of the overhead cost (`--trunc`), the
weighted mean in the R2 denominator (`--tss-mean`), the occupation filter (`--min-workers`), how task importance is
shared among DWAs (`--split`). Page numbers are those of the Cowles PDF file.

## How to get every input

- Eloundou et al. labels: public, https://github.com/openai/GPTs-are-GPTs (data/full_labelset.tsv).
- O*NET 27.2: public, https://www.onetcenter.org/database.html (CC BY 4.0). Addresses and hashes in `inputs/SOURCES.tsv`.
- KldB 2010 to ISCO-08 key: from the German Federal Employment Agency (believed public, not checked); ISCO-08 to
  SOC: public tables of the US Bureau of Labor Statistics. Not fetched here.
- DiWaBe 2.0 linked to the IEB, and LIAB: confidential. Access is granted by the FDZ of the German Federal Employment
  Agency at the IAB (on site or remote execution); the paper says the 2024 wave will become available there later.

## What was checked

`out/checks.txt`: the exposure step against Table F.4 (23 of 37 leaves match) and Table 5 (8 of 9 values of AI
productivity within 4 percent; Technical Activities misses), and arithmetic on Table 4 (parameter counts 1, 9, 10, 15;
one R2 denominator). Table 4 itself cannot be computed without the confidential data.
