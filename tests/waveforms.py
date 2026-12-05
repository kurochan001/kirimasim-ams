# Copyright (c) 2026 The kirimasim-ams Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Compare native doubles in FST against the C session at the same ticks."""
import argparse
import math
import re
import subprocess
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def run(command):
    return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, check=True, timeout=45).stdout


def emitted(points, delta):
    kept = []
    for tick, value in points:
        if not kept or (value != kept[-1][1] and
                        (delta is None or abs(value - kept[-1][1]) > delta)):
            kept.append((tick, value))
    return kept


def direct_points(command):
    points = {"source": [], "cap": []}
    for tick, node, value in re.findall(r"^point (\d+) (source|cap) (\S+)$", run(command), re.M):
        points[node].append((int(tick), float.fromhex(value)))
    return points


def real_trace(reader, path, node):
    data = run([reader, path, "wave_" + node])
    return [(int(t), float.fromhex(v)) for t, v in (line.split() for line in data.splitlines())]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plugin", "kirimasim", "reader", "reference", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    deck = TESTS / "wave.cir"
    points = direct_points([args.reference, deck])
    assert len(points["source"]) == len(points["cap"]) == 11
    # This exact binary edge makes equality and both neighbors independently observable.
    assert points["source"][2] == (2000, .375) and points["source"][0] == (0, .125)
    base = [args.kirimasim, "--vpi=" + str(args.plugin.resolve()), TESTS / "wave.sv",
            "+ams_scope=top", "+ams_netlist=" + str(deck), "+ams_stats"]
    mappings = ["+ams_probe=SOURCE:wave_source", "+ams_probe=cap:wave_cap", "+ams_probe=0:wave_ref"]
    # 250m and 250mV must read as 0.25 to the last bit: the doubles one ulp
    # either side of it give other traces.
    for i, (delta, text) in enumerate([(None, None), (0, None), (math.nextafter(.25, 0), None), (.25, None),
                                       (math.nextafter(.25, 1), None), (10, None), (.25, "250m"),
                                       (.25, "250mV")]):
        path = args.output / f"rc-{i}.fst"
        path.unlink(missing_ok=True)
        options = [] if delta is None else [f"+ams_delta={text or delta}"]
        log = run([*base, "--wave=" + str(path), *mappings, *options])
        assert "kirimasim-ams: error" not in log and "syncs=10 retakes=2 late=0" in log, log
        for node, samples in points.items():
            actual = real_trace(args.reader, path, node)
            expected = emitted(samples, delta)
            assert actual == expected, (node, delta, actual, expected)
        assert run([args.reader, path, "wave_ref"]).splitlines() == ["0 0x0p+0"]
        assert run([args.reader, path, "marker"]).splitlines() == ["0 0", "2500 1", "6500 0"]
    path = args.output / "early.fst"
    path.unlink(missing_ok=True)
    log = run([*base, "--wave=" + str(path), *mappings, "+finish_early"])
    assert "syncs=2 retakes=1 late=0" in log, log
    for node, samples in direct_points([args.reference, deck, "--early"]).items():
        assert samples[-1][0] == 1777
        assert real_trace(args.reader, path, node) == samples
    for options, diagnostic in [
        (["+ams_probe=missing:wave_cap"], "unknown analog probe node"),
        (["+ams_probe=cap:marker"], "requires a real variable"),
        (["+ams_probe=source:wave_cap", "+ams_probe=cap:WAVE_CAP"], "multiple voltage probes"),
        (["+ams_probe=cap"], "supply +ams_probe"),
        (["+ams_delta=-.01"], "finite nonnegative voltage"),
        (["+ams_delta=nan"], "finite nonnegative voltage"),
    ]:
        assert diagnostic in run([*base, *options]), (options, diagnostic)
    print("FST matched C-session doubles, digital transitions and eight voltage-filter settings.")


if __name__ == "__main__":
    main()
