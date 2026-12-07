"""Replay the cohorts used in paper.tex from the original experiment archive."""

import argparse
from contextlib import contextmanager
import gzip
from itertools import islice
import json
import multiprocessing
from pathlib import Path
import signal
import tarfile
import time
import tracemalloc

from diblob.algorithms import PrimePathGenerator
from diblob.digraph_manager import DigraphManager
from diblob.generators import generate_diamond
from diblob.side_algorithms import ammann_offutt_prime_paths, generate_prime_paths, get_prime_paths


CFG_GROUPS = ("less_than_5000", "15_50", "51_100", "101_200", "201_1000", "2_the_best")
BENCHMARK_DIR = Path(__file__).resolve().parent
DEFAULT_ARCHIVE = BENCHMARK_DIR / "benchmark_cohorts.tar.gz"
DEFAULT_DATASET = BENCHMARK_DIR.parent / "prime_path_benchmark_cfgs.json.gz"
DIAMOND_GROUPS = ("diamond", "diamond_extended")
DELAY_GROUP = "1001_2000"
JOHNSON = "jonson_based_approach"
REFERENCE = "amman_offutt_speedup"
ORIGINAL = "amman_offutt_original"
SCC = "scc_based_approach"
BATCH_SIZE = 100_000
TIMEOUTS = {
    "less_than_5000": (600, 16),
    "15_50": (600, 16),
    "51_100": (1800, 16),
    "101_200": (3600, 8),
    "201_1000": (7200, 4),
}


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def read_archive(path, groups):
    with tarfile.open(path) as archive:
        members = {Path(member.name).stem: member for member in archive
                   if member.name.endswith(".jsonl")}
        return {group: [json.loads(line) for line in archive.extractfile(members[group])]
                for group in groups}


def graph_key(row, function_field, repositories):
    return (
        row["filename"], row[function_field], row["num_nodes"], row["num_edges"],
        tuple(repositories),
    )


def archived_batch_count(row):
    return row.get("archived_batches", len(row.get("exp_result_time", [])))


def find_graphs(dataset, wanted):
    maps = json.loads(dataset.with_name("final_maps.json").read_bytes())
    graphs = {}
    open_dataset = gzip.open if dataset.suffix == ".gz" else open
    with open_dataset(dataset, "rt", encoding="utf-8") as stream:
        dataset_rows = json.load(stream)
    for row in dataset_rows:
        key = graph_key(row, "name", maps[row["repo_name"]])
        if key in wanted:
            graph = row["graph"]
            if key in graphs and graphs[key] != graph:
                raise ValueError(f"Ambiguous CFG: {key}")
            graphs[key] = graph
    if missing := wanted - graphs.keys():
        raise ValueError(f"Missing CFGs: {missing}")
    return graphs


def diamond_graph(group, size):
    graph = generate_diamond(k=size, start_label="B0")
    if group == "diamond_extended":
        # Match the archived benchmark's lexicographic choice of vertex.
        graph[max(graph)].extend(["B0", "T0"])
        graph["S0"] = ["B0"]
        graph["T0"] = []
    return graph


class WallBudgetExceeded(Exception):
    pass


def stop_measurement(_signum, _frame):
    raise WallBudgetExceeded


@contextmanager
def wall_budget(seconds):
    if not seconds:
        yield
        return
    previous_handler = signal.signal(signal.SIGALRM, stop_measurement)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)


def prime_paths(graph, method):
    if method == JOHNSON:
        return PrimePathGenerator(DigraphManager({"G0": graph})).get_prime_paths()
    if method == SCC:
        targets = {target for neighbors in graph.values() for target in neighbors}
        return generate_prime_paths(graph, [node for node in graph if node not in targets])
    graph_input = {"nodes": graph.keys(), "edges": graph}
    if method == REFERENCE:
        return ammann_offutt_prime_paths(graph_input)
    return get_prime_paths(graph_input)


def count_and_measure(graph, measure_memory, method=JOHNSON, timeout=0):
    if measure_memory:
        tracemalloc.start()
    start = time.perf_counter()
    try:
        try:
            with wall_budget(timeout):
                count = sum(1 for _ in prime_paths(graph, method))
        except WallBudgetExceeded:
            count = None
        duration = time.perf_counter() - start
        peak = tracemalloc.get_traced_memory()[1] / 1024**2 if measure_memory else None
        return {"after": count, "wall_seconds": duration, "peak_mib": peak}
    finally:
        if measure_memory:
            tracemalloc.stop()


def print_measurement(method, measurement):
    count = measurement["after"]
    outcome = f"{count:,} prime paths" if count is not None else "timeout"
    peak = measurement["peak_mib"]
    memory = f", {peak:.2f} MiB peak" if peak is not None else ""
    print(f"  {method}: {outcome}, {measurement['wall_seconds']:.2f} s elapsed{memory}", flush=True)


def compare_case(graph, entries, duration, measure_memory):
    measurements = {}
    for entry in entries:
        group = entry["group"]
        methods = (REFERENCE, ORIGINAL, SCC)
        if group in DIAMOND_GROUPS:
            timeout = 5 * 3600
        elif group == "2_the_best":
            timeout = 600 + 3 * duration
            methods = (REFERENCE,)
        else:
            floor, multiplier = TIMEOUTS[group]
            timeout = max(floor, multiplier * duration)

        comparisons = {}
        for method in methods:
            key = method, timeout
            if key not in measurements:
                print(f"  {method}: running (limit {timeout:.0f} s elapsed)", flush=True)
                measurements[key] = count_and_measure(graph, measure_memory, method, timeout)
                print_measurement(method, measurements[key])
            comparisons[method] = dict(measurements[key], timeout_wall_seconds=timeout)
        entry["comparisons"] = comparisons


def measure_delay(graph, batches, wall_limit):
    intervals = []
    count = 0
    paths = None
    status = "batch limit"
    init_start = time.perf_counter()
    start = None
    try:
        with wall_budget(wall_limit):
            paths = prime_paths(graph, JOHNSON)
            start = checkpoint = time.perf_counter()
            for batch in range(1, batches + 1):
                for _ in islice(paths, BATCH_SIZE):
                    count += 1
                if count < batch * BATCH_SIZE:
                    status = "exhausted"
                    break
                now = time.perf_counter()
                intervals.append(now - checkpoint)
                checkpoint = now
    except WallBudgetExceeded:
        status = "wall limit"
    finally:
        finish = time.perf_counter()
        if paths is not None:
            paths.close()
    if start is None:
        start = finish
    return {"after": count, "intervals": intervals, "init_wall_seconds": start - init_start,
            "wall_seconds": finish - start, "status": status}


def run_case(job):
    case, graph_json, memory, delay_batches, delay_wall_limit, compare = job
    try:
        graph = json.loads(graph_json)
        if case["cases"][0]["group"] == DELAY_GROUP:
            result = measure_delay(graph, delay_batches, delay_wall_limit)
        else:
            entry = case["cases"][0]
            name = case.get("function_name", f"size {case.get('diamond_size')}")
            print(f"{entry['group']} #{entry['line']} — {name}", flush=True)
            result = count_and_measure(graph, memory)
            print_measurement(JOHNSON, result)
            if compare:
                compare_case(graph, case["cases"], result["wall_seconds"], memory)
    except Exception as error:
        return case, None, repr(error)
    return case, result, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cfg", "diamond", "delay"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--limit", type=int, help="Run the first N cases for a smoke test")
    parser.add_argument("--compare", action="store_true", help="Rerun the comparison algorithms")
    parser.add_argument("--memory", action="store_true", help="Measure peak traced Python allocations")
    parser.add_argument("--delay-batches", type=int, default=500,
                        help="Maximum number of 100,000-output batches per delay case")
    parser.add_argument("--delay-wall-limit", type=float, default=0,
                        help="Elapsed seconds per delay case (0 means unlimited)")
    args = parser.parse_args()
    if args.delay_batches < 1 or args.workers < 1:
        parser.error("--delay-batches and --workers must be positive")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.mode == "delay" and args.memory:
        parser.error("--memory is unavailable for delay measurements")
    if args.delay_wall_limit < 0:
        parser.error("--delay-wall-limit must be nonnegative")
    if (args.delay_wall_limit or args.compare) and not hasattr(signal, "ITIMER_REAL"):
        parser.error("Elapsed time limits require a platform with ITIMER_REAL")
    if args.compare and args.mode not in ("cfg", "diamond"):
        parser.error("--compare is available for cfg and diamond only")

    selected = {"cfg": CFG_GROUPS, "diamond": DIAMOND_GROUPS, "delay": (DELAY_GROUP,)}
    groups = read_archive(args.archive, selected[args.mode])

    cases = {}
    for group, records in groups.items():
        for index, row in enumerate(records, 1):
            if group == DELAY_GROUP:
                archived_batches = archived_batch_count(row)
                if not archived_batches:
                    continue
                metadata = {"archived_batches": archived_batches}
            else:
                reference = row.get(REFERENCE, {}).get("num_prime_paths")
                metadata = {"reference": reference}
            if group in DIAMOND_GROUPS:
                size = row["diamond_size"]
                key = (group, size)
                metadata["diamond_size"] = size
            else:
                key = graph_key(row, "function_name", row["repo_name"])
                metadata.update({field: row[field] for field in
                                 ("filename", "function_name", "num_nodes", "num_edges", "repo_name")})
            case = cases.setdefault(key, dict(metadata, cases=[]))
            entry = {"group": group, "line": index}
            if group != DELAY_GROUP:
                entry["reference"] = reference
            case["cases"].append(entry)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    configuration = {"mode": args.mode, "clock": "wall", "memory": args.memory, "delay_batches": args.delay_batches}
    if args.compare:
        configuration["compare"] = True
    if args.mode == "delay":
        configuration["delay_wall_limit"] = args.delay_wall_limit
    recorded = rows(args.output) if args.output.exists() else []
    for row in recorded:
        previous = row["configuration"].copy()
        if not args.compare:
            # Diblob was measured before the comparison methods in the same worker.
            previous.pop("compare", None)
        if previous != configuration:
            raise ValueError("Existing output was produced with a different measurement configuration")
    done = {(entry["group"], entry["line"]) for row in recorded for entry in row["cases"]}
    if args.limit is not None:
        cases = dict(islice(cases.items(), args.limit))
    cases = {key: case for key, case in cases.items()
             if (case["cases"][0]["group"], case["cases"][0]["line"]) not in done}
    if args.mode == "diamond":
        inputs = {key: json.dumps(diamond_graph(*key)) for key in cases}
    else:
        inputs = find_graphs(args.dataset, cases.keys()) if cases else {}
    print(f"{len(recorded)} completed, {len(cases)} to run", flush=True)

    if not cases:
        return
    jobs = ((case, inputs[key], args.memory, args.delay_batches, args.delay_wall_limit, args.compare)
            for key, case in cases.items())
    failed = 0
    with args.output.open("a") as out, multiprocessing.get_context("spawn").Pool(args.workers) as pool:
        results = pool.imap_unordered(run_case, jobs)
        for number, (case, result, error) in enumerate(results, len(recorded) + 1):
            if error is not None:
                failed += 1
                print(f"Failed {case['cases']}: {error}", flush=True)
                continue
            print(json.dumps(dict(case, **result, configuration=configuration)), file=out, flush=True)
            if args.mode != "cfg" or number % 100 == 0:
                entry = case["cases"][0]
                print(f"{number}/{len(recorded) + len(cases)} "
                      f"{entry['group']} #{entry['line']}: {result['after']:,} prime paths",
                      flush=True)
    if failed:
        raise SystemExit(f"{failed} measurements failed and can be retried")


if __name__ == "__main__":
    main()
