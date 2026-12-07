# Prime path enumeration experiments

The published measurements and the inputs needed to reproduce them are
included in this directory and its parent.

| File | Contents |
| --- | --- |
| [benchmark_results/cfg.jsonl](benchmark_results/cfg.jsonl) | Corrected Diblob measurements for 4,200 unique CFGs, with all cohort memberships |
| [benchmark_results/diamond.jsonl](benchmark_results/diamond.jsonl) | Corrected Diblob measurements for 31 diamond and extended-diamond cases |
| [benchmark_results/delay.jsonl](benchmark_results/delay.jsonl) | Recorded streaming runs with per-batch wall-clock times. The paper uses the first 10 eligible CFGs in the archived order |
| [benchmark_results/tables.tex](benchmark_results/tables.tex) | LaTeX tables generated from the published measurements |
| [benchmark_cohorts.tar.gz](benchmark_cohorts.tar.gz) | Exact archived cohort membership, baseline measurements, and streaming-case eligibility |
| [prime_path_benchmark_cfgs.json.gz](../prime_path_benchmark_cfgs.json.gz) | Exact CFG inputs extracted from the [full dataset](https://zenodo.org/records/17569752), with repository IDs resolved by [final_maps.json](../final_maps.json) |
| [examples/johnson_pruning.json](examples/johnson_pruning.json) | Input graph used in the [Johnson blocking and pruning example](examples/johnson_pruning.pdf) |

The measurements use the corrected Diblob implementation. The comparison
methods' measurements and stopping rules come from the original benchmark.
The historical scripts and logs are available in repository history at
`db74c9f`.

## Reproduce the measurements

Run from the repository root with Python 3 installed.

```sh
bash notebooks/experiments/prime_paths_papier/run_experiments.sh
```

The runner uses the included inputs. It runs one worker by default and
writes to `reproduced_results/`. Pass a different output directory as
the first argument if desired. Rerunning the same command with the same
settings resumes completed cases. `PYTHON` overrides the interpreter.

CFG and diamond runs measure elapsed wall-clock time with allocation
tracing enabled. Peak memory is the maximum traced Python allocation in
MiB. The delay run measures the first 10 eligible CFGs without allocation
tracing, up to 500 full batches of 100,000 paths per CFG. The runner uses
the archived graph construction for the extended-diamond family.

For a short check, write to a separate directory.

```sh
CASE_LIMIT=1 DELAY_BATCHES=1 DELAY_WALL_LIMIT=1 bash \
  notebooks/experiments/prime_paths_papier/run_experiments.sh /tmp/diblob-smoke
```

## Regenerate the tables from the published results

```sh
PYTHONPATH=src python3 notebooks/experiments/prime_paths_papier/make_tables.py \
  /tmp/diblob-tables.tex --delay-limit 10
```

Comparison speedups for Diblob in the CFG table use paired runs with the
original Ammann--Offutt method and matching prime-path counts.
