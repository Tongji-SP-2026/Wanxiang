"""Run the unmodified route B examples with the current interpreter."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

Q1 = Path(__file__).resolve().parents[1]
EE = Q1.parents[1] / "packages" / "energy-expert"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-only", action="store_true", help="reuse outputs/q1")
    args = parser.parse_args()
    env = dict(os.environ, PYTHONPATH=str(EE), PYTHONUTF8="1", MPLBACKEND="Agg",
               MPLCONFIGDIR=str(EE / "outputs" / "mpl"), OPENBLAS_NUM_THREADS="1",
               OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")

    def run(*cmd):
        print("+ python", *cmd, flush=True)
        subprocess.run([sys.executable, *cmd], cwd=EE, env=env, check=True)

    if not args.check_only:
        run("examples/quickstart.py")
        run("examples/pvod_models_pipeline.py", "dataset/PVOD/station00.csv",
            "--models", "SeasonalNaive", "AutoRidge", "--h", "96", "--step", "96",
            "--season-length", "96", "--context", "672", "--num-samples", "3",
            "--top-k", "2", "--plot", "--plot-seed", "42", "--output", "outputs/q1")
    run("../../coursework/q1/src/check.py")


if __name__ == "__main__":
    main()
