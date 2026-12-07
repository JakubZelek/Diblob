#!/usr/bin/env bash
set -euo pipefail

bench_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo_root=$(cd "$bench_dir/../../.." && pwd)
output_dir=${1:-"$bench_dir/reproduced_results"}
mkdir -p "$output_dir"
output_dir=$(cd "$output_dir" && pwd)
cd "$repo_root"

python_bin=${PYTHON:-"$repo_root/.venv/bin/python"}
if [[ -z "${PYTHON:-}" && ! -x "$python_bin" ]]; then
    python_bin=python3
fi
export PYTHONPATH="$repo_root/src${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONHASHSEED=${PYTHONHASHSEED:-0}

workers=${WORKERS:-1}
cfg_workers=${CFG_WORKERS:-$workers}
archive=${ARCHIVE:-"$bench_dir/benchmark_cohorts.tar.gz"}
dataset=${DATASET:-"$bench_dir/../prime_path_benchmark_cfgs.json.gz"}
run_args=(--archive "$archive" --dataset "$dataset")
case_args=("${run_args[@]}")
if [[ -n "${CASE_LIMIT:-}" ]]; then
    case_args+=(--limit "$CASE_LIMIT")
fi

printf '%s\n' 'Measuring Diblob on CFGs'
"$python_bin" "$bench_dir/rerun.py" cfg "$output_dir/cfg.jsonl" "${case_args[@]}" \
    --workers "$cfg_workers" --memory
printf '%s\n' 'Measuring Diblob on diamond graphs'
"$python_bin" "$bench_dir/rerun.py" diamond "$output_dir/diamond.jsonl" "${case_args[@]}" \
    --workers "$workers" --memory
printf '%s\n' 'Starting inter-output delay measurements'
"$python_bin" "$bench_dir/rerun.py" delay "$output_dir/delay.jsonl" "${run_args[@]}" \
    --workers "$workers" --limit "${CASE_LIMIT:-10}" --delay-batches "${DELAY_BATCHES:-500}" \
    --delay-wall-limit "${DELAY_WALL_LIMIT:-0}"
if [[ -z "${CASE_LIMIT:-}" ]]; then
    printf '%s\n' 'Generating LaTeX tables'
    "$python_bin" "$bench_dir/make_tables.py" "$output_dir/tables.tex" \
        --archive "$archive" --results "$output_dir" --delay-limit 10
fi
printf '%s\n' "Results saved in $output_dir"
