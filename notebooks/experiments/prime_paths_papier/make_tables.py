"""Generate LaTeX tables from the completed prime-path reruns."""

import argparse
from collections import defaultdict
from pathlib import Path
import re
from statistics import mean, median, quantiles

from rerun import (
    BATCH_SIZE, CFG_GROUPS, DEFAULT_ARCHIVE, DELAY_GROUP, DIAMOND_GROUPS,
    ORIGINAL, archived_batch_count, read_archive, rows,
)


def table(label, caption, alignment, header, records, total):
    result = [
        r"\begin{table}[!ht]", r"\centering", r"\small",
        rf"\caption{{{caption}}}", rf"\label{{{label}}}",
        rf"\begin{{tabular}}{{{alignment}}}", r"\toprule",
        " & ".join(header) + r" \\", r"\midrule",
    ]
    result.extend(" & ".join(map(str, record)) + r" \\" for record in records)
    result.extend([r"\midrule", " & ".join(total) + r" \\",
                   r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    return "\n".join(result)


def by_group(records):
    result = defaultdict(dict)
    for record in records:
        if record["configuration"].get("clock") != "wall":
            raise ValueError("Tables require wall-clock results from the current runner")
        for case in record["cases"]:
            group, line = case["group"], case["line"]
            if line in result[group]:
                raise ValueError(f"Duplicate row {group}:{line}")
            result[group][line] = dict(record, **case)
    return result


def format_number(value, decimals=2):
    return f"{value:.{decimals}f}" if value is not None else "--"


def archive_style(table_text, caption):
    # Recompute the boldface after replacing the Diblob measurements.
    table_text = re.sub(r"\\textbf\{([0-9.]+)\}", r"\1", table_text)
    return re.sub(r"\\caption\{[^}]*\}", lambda _: rf"\caption{{{caption}}}", table_text, count=1)


def bold_minima(cells):
    values = {i: float(cell) for i, cell in enumerate(cells) if cell not in ("-", "--")}
    best = min(values.values(), default=None)
    return [rf"\textbf{{{cell}}}" if i in values and values[i] == best else cell
            for i, cell in enumerate(cells)]


def update_cfg_table(template, cfg, archive):
    rows_for_our_approach = iter(CFG_GROUPS)

    def update_row(_):
        group = next(rows_for_our_approach)
        measurements = cfg[group]
        completed = [row for row in measurements.values() if row["after"] is not None]
        times = [row["wall_seconds"] for row in completed]
        memory = [row["peak_mib"] for row in completed if row["peak_mib"] is not None]
        if len(memory) != len(completed):
            raise ValueError(f"{group} has measurements without allocation tracing")
        speedups = []
        for line, row in measurements.items():
            baseline = archive[group][line - 1].get(ORIGINAL, {})
            if row["after"] is not None and row["after"] == baseline.get("num_prime_paths"):
                speedups.append(baseline["time"] / row["wall_seconds"])
        values = (
            mean(times) if times else None, median(times) if times else None,
            mean(memory) if memory else None, median(memory) if memory else None,
            mean(speedups) if speedups else None, median(speedups) if speedups else None,
        )
        cells = [format_number(value) for value in values] + [str(len(measurements) - len(completed))]
        return "Our approach & " + " & ".join(cells) + r" \\"

    caption = ("CFG benchmark. Our approach was remeasured on the archived inputs. "
               "The other measurements and timeouts are archived. Speedup for our approach "
               "uses paired runs with the original Ammann--Offutt and matching counts.")
    result, count = re.subn(r"^Our approach &[^\n]*", update_row, archive_style(template, caption), flags=re.M)
    if count != len(CFG_GROUPS):
        raise ValueError("CFG table does not match the archived cohorts")

    def highlight_group(match):
        group_rows = [[cell.strip() for cell in line.removesuffix(r"\\").split("&")]
                      for line in match[0].splitlines()]
        for column in range(1, 5):
            highlighted = bold_minima([row[column] for row in group_rows])
            for row, cell in zip(group_rows, highlighted):
                row[column] = cell
        return "\n".join(" & ".join(row) + r" \\" for row in group_rows) + "\n"

    return re.sub(r"^(?:(?:Ammann-Offutt|Impr\. Ammann-Offutt|Fazli|Our approach)[^\n]*\n)+",
                  highlight_group, result, flags=re.M)


def update_diamond_table(template, group, measurements):
    by_size = {row["diamond_size"]: row for row in measurements.values()}

    def update_row(match):
        row = by_size[int(match[1])]
        if row["peak_mib"] is None:
            raise ValueError(f"{group} size {match[1]} has no allocation measurement")
        cells = [format_number(row["wall_seconds"], 4), format_number(row["peak_mib"], 4)]
        cells.extend(cell.strip() for cell in match[2].removesuffix(r"\\").split("&"))
        cells[::2] = bold_minima(cells[::2])
        cells[1::2] = bold_minima(cells[1::2])
        return " & ".join([match[1], *cells]) + r" \\"

    name = "$D_n$" if group == "diamond" else r"extended $D_n$"
    caption = (f"Enumeration on {name}. Our approach was remeasured. "
               "The other measurements and 5-hour timeout are archived.")
    result, count = re.subn(r"^(\d+)\s*&[^&\n]*&[^&\n]*& ([^\n]*)",
                            update_row, archive_style(template, caption), flags=re.M)
    if count != len(by_size):
        raise ValueError(f"The {group} table does not match the archived sizes")
    return result


def delay_display_name(row):
    name = row["function_name"].split("(", 1)[0].split()[-1].lstrip("*&")
    name = name.removesuffix("::TestBody").removesuffix("_Test")
    name = re.sub(r"^____C_A_T_C_H____T_E_S_T____(\d+)$", r"Catch test \1", name)
    name = name.replace("_", r"\_\allowbreak ").replace("~", r"\textasciitilde{}")
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", lambda _: r"\allowbreak{}", name)
    project = Path(row["repo_name"][0]).stem
    return rf"{project} \newline \texttt{{{name}}}"


def format_elapsed(seconds):
    hours, seconds = divmod(round(seconds), 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}"


def delay_table(completed, archive):
    limits = {(row["configuration"]["delay_batches"], row["configuration"]["delay_wall_limit"])
              for row in completed.values()}
    if len(limits) > 1:
        raise ValueError("The delay table requires one measurement configuration")
    batch_limit, wall_limit = next(iter(limits), (500, 0))
    path_limit = batch_limit * BATCH_SIZE
    show_paths = any(row["after"] != path_limit for row in completed.values())
    metric_columns = 4 + show_paths
    records = []
    total_paths = 0
    total_seconds = 0
    for number, (line, archived_row) in enumerate(archive.items(), 1):
        if line not in completed:
            pending = rf"\multicolumn{{{metric_columns}}}{{l}}{{Pending}}"
            records.append((number, delay_display_name(archived_row), pending))
            continue
        row = completed[line]
        durations = row["intervals"]
        elapsed = row["init_wall_seconds"] + row["wall_seconds"]
        total_paths += row["after"]
        total_seconds += elapsed
        total_display = format_elapsed(elapsed)
        if row["status"] == "wall limit":
            total_display += r"\textsuperscript{*}"
        first = row["init_wall_seconds"] + durations[0] if durations else None
        p50 = median(durations) if durations else None
        p95 = quantiles(durations, n=20, method="inclusive")[-1] if len(durations) > 1 else p50
        path_count = (f"{row['after']:,}",) if show_paths else ()
        records.append((number, delay_display_name(row), *path_count, format_number(first),
                        total_display, format_number(p50), format_number(p95)))
    note = rf" \textsuperscript{{*}}Reached the {wall_limit:g} s wall-clock limit." if wall_limit else ""
    cohort = f"{len(archive)} CFGs"
    output = f"The limit was {path_limit / 1e6:g} million prime paths per CFG. "
    if len(completed) < len(archive):
        cohort += f" ({len(completed)} measured)"
    elif not show_paths:
        output = (f"Each CFG emitted {path_limit / 1e6:g} million prime paths, "
                  f"for a total of {total_paths / 1e6:g} million. ")
    paths_header = ("Prime paths",) if show_paths else ()
    paths_total = (rf"\textbf{{{total_paths:,}}}",) if show_paths else ()
    total = ("", r"\textbf{Total}", *paths_total, "--", rf"\textbf{{{format_elapsed(total_seconds)}}}", "--", "--")
    return table(
        "tab:delay_stats",
        f"Streaming enumeration on {cohort}. " + output +
        "First is the elapsed time to the first 100,000 paths. First and Total include initialization. "
        "p50 and p95 summarize full-batch durations." + note,
        r"@{}rp{0.32\linewidth}" + "r" * metric_columns + r"@{}",
        ("No.", "Project and function", *paths_header, "First (s)", "Total (h:m:s)", "p50 (s)", "p95 (s)"),
        records, total,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--results", type=Path, default=Path(__file__).with_name("benchmark_results"))
    parser.add_argument("--delay", default="delay.jsonl")
    parser.add_argument("--delay-limit", type=int,
                        help="Use only the first N eligible CFGs in the archived delay series")
    parser.add_argument("--allow-pending-delay", action="store_true",
                        help="Mark unfinished delay cases as pending")
    args = parser.parse_args()
    archive = read_archive(args.archive, (*CFG_GROUPS, *DIAMOND_GROUPS, DELAY_GROUP))
    cfg = by_group(rows(args.results / "cfg.jsonl"))
    diamond = by_group(rows(args.results / "diamond.jsonl"))
    delay_path = args.results / args.delay
    delay_records = [] if args.allow_pending_delay and not delay_path.exists() else rows(delay_path)
    delay = by_group(delay_records)[DELAY_GROUP]
    expected_delay = {line: row for line, row in enumerate(archive[DELAY_GROUP], 1)
                      if archived_batch_count(row)}
    for group in CFG_GROUPS:
        if cfg[group].keys() != set(range(1, len(archive[group]) + 1)):
            raise ValueError(f"Incomplete CFG measurements for {group}")
    for group in DIAMOND_GROUPS:
        if diamond[group].keys() != set(range(1, len(archive[group]) + 1)):
            raise ValueError(f"Incomplete diamond measurements for {group}")
    if delay.keys() - expected_delay.keys():
        raise ValueError("Unexpected rows in the inter-output delay measurements")
    if args.delay_limit is not None:
        if not 1 <= args.delay_limit <= len(expected_delay):
            parser.error("--delay-limit must fit the number of eligible delay cases")
        expected_delay = dict(list(expected_delay.items())[:args.delay_limit])
        delay = {line: row for line, row in delay.items() if line in expected_delay}
    if not args.allow_pending_delay and delay.keys() != expected_delay.keys():
        raise ValueError("Incomplete inter-output delay measurements")

    templates = re.findall(r"\\begin\{table\}.*?\\end\{table\}",
                           Path(__file__).with_name("baseline_tables.tex").read_text(), re.S)
    cfg_template, diamond_template, extended_template = templates
    tables = [
        update_cfg_table(cfg_template, cfg, archive),
        update_diamond_table(diamond_template, "diamond", diamond["diamond"]),
        update_diamond_table(extended_template, "diamond_extended", diamond["diamond_extended"]),
        delay_table(delay, expected_delay),
    ]
    args.output.write_text("% Generated by make_tables.py.\n\n" + "\n\n".join(tables) + "\n")


if __name__ == "__main__":
    main()
