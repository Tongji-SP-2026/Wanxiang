"""Offline smoke test for the unchanged student CLI and the two model functions."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import copy
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import solution
from evaluate import load, INPUTS, DAY, HERE, OUT

ORIGINAL_DRIVER = "707fcc7cef9b00340715a107bdee42982b26ab0ae95f6ff0ac5e788cb762108d"
PUBLIC_DATA = "31688eb558c9122e65b9626cdd1c464d13d767d589b6823dc4428dcb6df8b30a"


def cli(folder, *args):
    # Only the original driver, the solution and the requested input CSVs are present.
    code = """
import runpy, sys
def offline(event, args):
    if event in {'socket.connect', 'socket.getaddrinfo', 'socket.sendto'}:
        raise RuntimeError('Unexpected network call')
sys.addaudithook(offline)
sys.argv[0] = 'run.py'
runpy.run_path('run.py', run_name='__main__')
"""
    return subprocess.check_output([sys.executable, "-B", "-c", code, *args],
                                   cwd=folder, text=True, timeout=90)


def simulate(folder, cases, expected):
    for kind, i in (("history", 1), ("forecast", 2)):
        table = pd.concat([row[i].assign(case_id=row[0]) for row in cases], ignore_index=True)
        table.to_csv(folder / (kind + ".csv"), index=False)
    cli(folder, ".", "out.csv")
    result = pd.read_csv(folder / "out.csv", parse_dates=["time"])
    assert result.columns.tolist() == ["case_id", "time", "prediction_mw"]
    assert len(result) == len(cases) * DAY
    for cid, _, fc in cases:
        d = result[result.case_id == cid]
        np.testing.assert_array_equal(d.time.to_numpy(), fc.time.to_numpy())
        np.testing.assert_allclose(d.prediction_mw, expected[cid], rtol=0, atol=1e-10)
    return result.sort_values(["case_id", "time"]).reset_index(drop=True)


def main():
    for name, digest in (("run.py", ORIGINAL_DRIVER), ("train.csv", PUBLIC_DATA)):
        assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    df, sites = load()
    solution.fit(df)  # The real evaluator will fit on the complete public file.
    # A separate, earlier cutoff leaves 12 non-overlapping 8-day cases per site.
    cutoff = pd.Timestamp("2025-09-27")
    train = df[df.time < cutoff].copy()
    before = train.copy(deep=True)
    model = solution.fit(train)
    pd.testing.assert_frame_equal(train, before, check_exact=True)

    def arrays(fitted):
        return [*fitted[0].values(), *fitted[1:]]

    original = copy.deepcopy(model)
    for a in arrays(model):
        a.setflags(write=False)
    cases, expected = [], {}
    for site, d in sites.items():
        rest = d[d.time >= cutoff]
        for j in range(12):
            block = rest.iloc[8*DAY*j:8*DAY*(j+1)]
            hist = block.iloc[:-DAY].copy()
            fc = block.iloc[-DAY:][INPUTS].copy()
            assert len(hist) == 672 and train.time.max() < hist.time.min() < fc.time.min()
            cid = f"{site}{j:02d}"
            copies = hist.copy(deep=True), fc.copy(deep=True)
            pred = solution.predict(model, hist, fc)
            pd.testing.assert_frame_equal(hist, copies[0], check_exact=True)
            pd.testing.assert_frame_equal(fc, copies[1], check_exact=True)
            assert pred.shape == (DAY,) and np.isfinite(pred).all()
            assert ((pred >= 0) & (pred <= fc.capacity_mw.to_numpy())).all()
            expected[cid] = pred.copy()
            cases.append((cid, hist, fc))
    for cid, hist, fc in reversed(cases):
        assert (solution.predict(model, hist, fc.assign(nwp_ghi=0.0)) == 0).all()
        value = solution.predict(model, hist.reset_index(drop=True), fc.reset_index(drop=True))
        np.testing.assert_array_equal(value, expected[cid])
    for a, b in zip(arrays(original), arrays(model)):
        np.testing.assert_array_equal(a, b)

    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for name in ("run.py", "solution.py", "train.csv"):
            shutil.copyfile(HERE / name, folder / name)
        output = cli(folder)
        print(output.strip())
        metrics = pd.read_csv(OUT / "metrics.csv")
        default = metrics[metrics.split == "default"].set_index("method")
        for tag, name in (("SeasonalNaive", "naive"), ("solution", "full")):
            assert f"{tag} validation nMAE = {default.loc[name, 'nmae']:.4f}%" in output
        train.to_csv(folder / "train.csv", index=False)
        first = simulate(folder, cases, expected)
        reverse = simulate(folder, list(reversed(cases)), expected)
        single = simulate(folder, [cases[23]], expected)
        pd.testing.assert_frame_equal(first, reverse, check_exact=True)
        subset = first[first.case_id == cases[23][0]].reset_index(drop=True)
        pd.testing.assert_frame_equal(subset, single, check_exact=True)
    print("PASS: original driver and data, full-year fit, 36 simulated cases / 3456 values,")
    print("ordered finite bounded output, isolated and reversed replay, unchanged inputs and model.")


if __name__ == "__main__":
    main()
