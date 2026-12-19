"""Sample iMac test containers and host memory/CPU; stop with Ctrl+C."""
import csv
import datetime
import json
import pathlib
import re
import subprocess
import sys
import time

if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", sys.argv[1]):
    raise SystemExit("Usage: python3 audio-tests/runner/monitor_linux.py RUN_ID")
run = sys.argv[1]
out = pathlib.Path(__file__).resolve().parents[1] / "results"
out.mkdir(exist_ok=True)
path = out / f"{run}-resources.csv"

def docker(*args):
    return subprocess.check_output(["docker", *args], text=True)

def cpu():
    values = list(map(int, pathlib.Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
    return sum(values), values[3] + values[4]

def available():
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024

previous = cpu()
with path.open("x", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["TimestampUtc", "RunId", "Container", "CpuPercent", "MemoryUsage",
                     "MemoryPercent", "HostCpuPercent", "HostAvailableMiB"])
    print(f"Writing {path}; Ctrl+C to stop.", flush=True)
    try:
        while True:
            ids = docker("ps", "--filter", "label=com.docker.compose.project=wookie-translator-test", "--format", "{{.ID}}").split()
            if not ids:
                time.sleep(1)
                continue
            rows = docker("stats", "--no-stream", "--format", "{{json .}}", *ids)
            now = cpu()
            delta = now[0] - previous[0]
            host = 100 * (1 - (now[1] - previous[1]) / delta) if delta else 0
            previous = now
            stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
            for line in rows.splitlines():
                item = json.loads(line)
                writer.writerow([stamp, run, item["Name"], item["CPUPerc"], item["MemUsage"],
                                 item["MemPerc"], round(host, 2), round(available(), 1)])
            file.flush()
            time.sleep(1)
    except KeyboardInterrupt:
        pass
