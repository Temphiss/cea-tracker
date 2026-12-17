import subprocess, sys


def test_seed_and_report(tmp_path):
    r = subprocess.run([sys.executable, "run_tracker.py", "--seed", "--report"], capture_output=True, text=True, check=True)
    assert "assets checked" in r.stdout
