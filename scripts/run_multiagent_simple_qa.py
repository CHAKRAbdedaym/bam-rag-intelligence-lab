"""Validation logicielle locale : services réels, Gemini simulé, nettoyage des processus QA."""

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = dict(
    os.environ,
    MULTIAGENT_QUEUE="bam-multiagent-qa",
    OMP_NUM_THREADS="2",
    HF_HUB_OFFLINE="1",
)
processes = []
try:
    for name in ["server", "worker"]:
        with (root / "experiments/multiagent" / ("simple-qa-" + name + ".log")).open(
            "w"
        ) as log:
            processes.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        str(root / "scripts" / ("multiagent_qa_" + name + ".py")),
                    ],
                    cwd=root,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
            )
    for _ in range(60):
        try:
            with urllib.request.urlopen(
                "http://127.0.0.1:8001/api/v1/health", timeout=2
            ) as response:
                if response.status == 200:
                    break
        except OSError:
            time.sleep(0.5)
    else:
        raise RuntimeError("API QA indisponible")
    subprocess.run(
        [sys.executable, str(root / "scripts/browser_multiagent_check.py")],
        cwd=root,
        env=env,
        check=True,
        timeout=600,
    )
finally:
    for process in reversed(processes):
        process.terminate()
    for process in processes:
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
