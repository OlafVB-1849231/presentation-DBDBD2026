"""Summarize the comparison ranges: python timings_analysis/summarize_improvement_ranges.py."""

import ast
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def seconds(value):
    try:
        result = Decimal(value.strip().removesuffix('s').strip())
    except (InvalidOperation, AttributeError):
        return None
    return result if result.is_finite() and result > 0 else None


def main():
    # Read the chart configuration without importing plotting dependencies.
    tree = ast.parse((ROOT / 'plot_timings.py').read_text())
    configs = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'COMPARISONS'
                           for t in node.targets))
    lines = [
        'Runtime improvement ranges across optimization comparisons',
        '=========================================================',
        '',
        'Direction: reference -> candidate, matching COMPARISONS in plot_timings.py.',
        'Absolute improvement (seconds saved) = reference - candidate.',
        'Relative improvement (runtime reduction %) = 100 * (reference - candidate) / reference.',
        'Speedup = reference / candidate. Positive savings and speedup > 1 favor the candidate.',
        'Negative improvements are slowdowns. Minimum means smallest improvement, including regressions.',
        'Absolute and relative extrema are selected independently; they may be different datasets.',
        'Only paired, positive, finite runtimes from the same CSV row / Run are included.',
        'Values are reported timings, without aggregation or repeat-level uncertainty.',
        'Seconds are shown to 3 decimals; percentages and speedups to 6 decimals.',
        '',
    ]
    for config in configs:
        source = 'timingsHashTC.csv' if config['folder'] == 'hashtc_to_aaj_parttc' else 'timings.csv'
        with (ROOT / source).open(newline='') as handle:
            raw = list(csv.DictReader(handle))
        pairs = []
        for row in raw:
            ref, candidate = (seconds(row[column]) for column in (config['reference'], config['candidate']))
            if ref is None or candidate is None:
                continue
            saved = ref - candidate
            pairs.append(dict(dataset=row['Benchmarks'].removeprefix('TC on '), run=row['Run'],
                              reference=ref, candidate=candidate, absolute=saved,
                              relative=100 * saved / ref, speedup=ref / candidate))
        if not pairs:
            raise ValueError(f"No valid pairs for {config['folder']}")
        lines += [config['folder'], '-' * len(config['folder']),
                  f"Source: {source}",
                  f"Reference: {config['reference']}", f"Candidate: {config['candidate']}",
                  f"Valid pairs: {len(pairs)}; excluded: {len(raw) - len(pairs)}"]
        for metric, label, unit, precision in [('absolute', 'Absolute improvement', ' s', 3),
                                              ('relative', 'Relative improvement', '%', 6),
                                              ('speedup', 'Speedup', 'x', 6)]:
            lo = min(p[metric] for p in pairs)
            hi = max(p[metric] for p in pairs)
            lines.append(f'{label} range: {lo:.{precision}f}{unit} to {hi:.{precision}f}{unit}')
            for name, value in [('Smallest', lo), ('Largest', hi)]:
                for pair in pairs:
                    if pair[metric] == value:
                        lines.append(f"  {name}: {pair['dataset']} = {value:.{precision}f}{unit}; "
                                     f"reference {pair['reference']:.3f} s -> candidate {pair['candidate']:.3f} s; "
                                     f"Run {pair['run']}")
        lines.append('')
    output = ROOT / 'improvement_ranges.txt'
    output.write_text('\n'.join(lines) + '\n')
    print(output)


if __name__ == '__main__':
    main()
