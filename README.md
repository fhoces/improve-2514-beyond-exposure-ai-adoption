# Improvement of "Beyond Exposure: Predicting AI Adoption Based on Comparative Advantage" (Lindenlaub, Oh, Rodríguez and Veldkamp)

Cowles Foundation Discussion Paper 2532, May 22, 2026 (also NBER Working Paper 35271).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for every step behind Table 4, with checks on public data and tests on made-up files. Everything is in `improved/`. It
holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://cowles.yale.edu/sites/default/files/2026-06/d2532.pdf. The authors published no code and no data for it. Section 2 of the
  report lists the places searched.
- **Exposure labels** (Eloundou and others, public): https://github.com/openai/GPTs-are-GPTs, file `data/full_labelset.tsv`.
- **O*NET 27.2** (public, CC BY 4.0): https://www.onetcenter.org/dl_files/database/db_27_2_text.zip.
- **DiWaBe 2.0 survey, IEB employment records and LIAB**: confidential, through the Research Data Centre (FDZ) of the German Federal Employment
  Agency, on application.

## Running

Python 3 with pandas, numpy and scipy. From `improved/`, with the two public files in `inputs/`:

    python3 code/01_exposure.py            # exposure and AI productivity by task
    python3 code/05_public_checks.py       # comparison with the paper's Tables F.4 and 5
    OMP_NUM_THREADS=1 python3 test/run_tests.py   # made-up files, about three minutes

The steps that need the confidential records are in `improved/README.md`.
