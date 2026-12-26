"""Run the published analysis end to end, in dependency order.

Each step is an ordinary module that can also be run on its own. The chain
reads the pinned snapshots in data/raw/ and writes everything under
data/derived/; the last step regenerates docs/results.md.

    uv run python -m rio_accessibility.pipeline              # every step
    uv run python -m rio_accessibility.pipeline --from approaches
    uv run python -m rio_accessibility.pipeline --list
"""

import argparse
import subprocess
import sys
import time

# (module, extra arguments, what it produces)
STEPS = [
    ("population", [], "population cells for the 22 municipalities"),
    ("cases", [], "case units (official neighbourhood groupings)"),
    ("screen", [], "water-quality status of every beach, 2023-2025"),
    ("destinations", [], "beach inventory and outlines"),
    ("regional_network", [], "metropolitan walking network"),
    ("approaches", [], "approach points on every beach"),
    ("metro_walk", [], "walking estimate"),
    ("drive_network", [], "metropolitan driving network"),
    ("metro_drive", [], "driving estimate"),
    ("rail_gtfs", [], "assumed rail and ferry timetables"),
    ("metro_transit", [], "transit estimate (Rio residents)"),
    ("reference_layers", [], "map reference layers"),
    ("figures", [], "figures (SVG and PNG)"),
    ("report", [], "docs/results.md"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", help="start at this step")
    parser.add_argument("--list", action="store_true", help="list the steps and exit")
    args = parser.parse_args()
    names = [name for name, _, _ in STEPS]
    if args.list:
        for i, (name, _, what) in enumerate(STEPS, 1):
            print(f"{i:2}. {name:<17} {what}")
        return
    if args.start and args.start not in names:
        parser.error(f"unknown step {args.start!r}; choose from {', '.join(names)}")
    steps = STEPS[names.index(args.start):] if args.start else STEPS
    for name, extra, what in steps:
        print(f"==> {name}: {what}", flush=True)
        began = time.monotonic()
        result = subprocess.run([sys.executable, "-m", f"rio_accessibility.{name}", *extra],
                                stdout=subprocess.DEVNULL)
        if result.returncode:
            sys.exit(f"step {name} failed with exit code {result.returncode}")
        print(f"    done in {time.monotonic() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
