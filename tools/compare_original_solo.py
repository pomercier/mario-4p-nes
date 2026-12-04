#!/usr/bin/env python3
"""Compare cold-boot solo controller replays of smb.nes and the four-player build."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(rom, layout):
    rom_sha = hashlib.sha256(rom.read_bytes()).hexdigest()
    if layout == "original" and rom_sha != "0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea":
        raise ValueError("Unexpected canonical smb.nes")
    inputs = (ROOT/"tests/original_solo.lua", ROOT/"tools/audit_runtime.py",
              Path(shutil.which("fceux")).resolve())
    sources = [hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs]
    key = hashlib.sha256(json.dumps([layout, rom_sha, sources]).encode()).hexdigest()
    tag = f"solo31_{layout}_{key[:16]}"
    out = ROOT/"audit/2026-11-12"/f"{tag}_1p_baseline"
    seal = out/"witness.json"
    if layout == "original" and seal.exists() and (out/"solo.csv").is_file():
        if json.loads(seal.read_text()) == {"key":key, "csv_sha256":hashlib.sha256((out/"solo.csv").read_bytes()).hexdigest()}:
            return out
    command = [sys.executable, str(ROOT/"tools/audit_runtime.py"), "--rom", str(rom),
               "--players", "1", "--script", str(ROOT/"tests/original_solo.lua"),
               "--tag", tag, "--timeout", "90"]
    subprocess.run(command, env=dict(os.environ, SOLO_LAYOUT=layout), check=True)
    if layout == "original":
        temporary = seal.with_suffix(".tmp")
        temporary.write_text(json.dumps({"key":key, "csv_sha256":hashlib.sha256((out/"solo.csv").read_bytes()).hexdigest()})+"\n")
        temporary.replace(seal)
    return out


def read_cases(path):
    cases = {}
    with (path / "solo.csv").open(newline="") as trace:
        for row in csv.DictReader(trace):
            rows = cases.setdefault(row.pop("case"), [])
            assert int(row["frame"]) == len(rows)
            for axis in ("x", "y"):
                origin = rows[0][axis] if rows else row[axis]
                row["delta_" + axis] = str(int(row[axis]) - int(origin))
            rows.append(row)
    return cases


def compare_rows(pairs, *, clock):
    samples = 0
    fields = {}
    for a, b in pairs:
        samples += 1
        for key in sorted(a.keys() - {"frame", "tick", "input"}):
            info = fields.setdefault(key, {"equal": 0, "first_difference": None,
                                           "last_difference": None})
            if a[key] == b[key]:
                info["equal"] += 1
                continue
            where = {clock: int(a[clock]), "original": a[key], "candidate": b[key]}
            if clock == "tick":
                where.update(original_frame=int(a["frame"]), candidate_frame=int(b["frame"]))
            if info["first_difference"] is None:
                info["first_difference"] = where
            info["last_difference"] = where
    return {"samples": samples, "fields": fields}


def tick_rows(rows):
    indexed = {0: rows[0]}
    previous = 0
    assert int(rows[0]["tick"]) == previous
    for row in rows[1:]:
        tick = int(row["tick"])
        if tick == previous:
            continue
        # With multiple ticks in one displayed frame only the final state is
        # available. Report the unsampled tick instead of fabricating a row.
        assert tick > previous
        indexed[tick] = row
        previous = tick
    return indexed


def compare(reference, candidate):
    original, coop = read_cases(reference), read_cases(candidate)
    assert original.keys() == coop.keys()
    results = {}
    for name, a in original.items():
        b = coop[name]
        assert [r["input"] for r in a] == [r["input"] for r in b], name
        frames = compare_rows(zip(a, b, strict=True), clock="frame")
        original_ticks, coop_ticks = tick_rows(a), tick_rows(b)
        shared = sorted(original_ticks.keys() & coop_ticks.keys())
        comparable = [i for i in shared if original_ticks[i]["input"] == coop_ticks[i]["input"]]
        frames["engine_ticks"] = {
            "original": int(a[-1]["tick"]),
            "candidate": int(b[-1]["tick"]),
            "original_unobserved": int(a[-1]["tick"]) + 1 - len(original_ticks),
            "candidate_unobserved": int(b[-1]["tick"]) + 1 - len(coop_ticks),
            "matched_input_ticks": len(comparable),
            "shared_ticks_with_different_inputs": len(shared) - len(comparable),
            "shared_ticks_at_different_frames": sum(
                original_ticks[i]["frame"] != coop_ticks[i]["frame"] for i in shared),
            "comparison": compare_rows(
                ((original_ticks[i], coop_ticks[i]) for i in comparable), clock="tick"),
        }
        results[name] = frames
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        original, candidate = pool.map(lambda args: run(*args),
                                        [(ROOT/"smb.nes","original"),(args.rom.resolve(),"candidate")])
    summary={"reference":json.loads((original/"run.json").read_text()),
             "candidate":json.loads((candidate/"run.json").read_text()),
             "traces":[str(original),str(candidate)],"cases":compare(original,candidate)}
    (args.out/"comparison.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(args.out/"comparison.json")


if __name__=="__main__":
    main()
