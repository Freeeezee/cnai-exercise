import argparse
import os
import subprocess
import sys
import time
import urllib.request


def metriken(url: str, api_key: str) -> dict[str, float]:
    req = urllib.request.Request(f"{url}/metrics", headers={"Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=5) as r:
        text = r.read().decode()
    werte = {}
    for zeile in text.splitlines():
        if zeile and not zeile.startswith("#"):
            name, wert = zeile.rsplit(" ", 1)
            werte[name] = float(wert)
    return werte


def cpu_usec(deployment: str) -> int:
    aus = subprocess.run(
        ["kubectl", "exec", deployment, "--", "cat", "/sys/fs/cgroup/cpu.stat"],
        capture_output=True, text=True, check=True,
    ).stdout
    for zeile in aus.splitlines():
        if zeile.startswith("usage_usec "):
            return int(zeile.split()[1])
    raise RuntimeError("usage_usec fehlt in cpu.stat")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", default=os.environ.get("MESSEN_URL", "http://localhost:8080"))
    p.add_argument("--api-key", default=os.environ.get("LLM_API_KEY", ""))
    p.add_argument("--deployment", default="deployment/modell")
    p.add_argument("--intervall", type=float, default=1.0)
    args = p.parse_args()

    print("zeit\tprocessing\tdeferred\tcpu_kerne", flush=True)
    start = naechste = letzt_t = time.monotonic()
    letzt_cpu = cpu_usec(args.deployment)
    try:
        while True:
            naechste += args.intervall
            time.sleep(max(0.0, naechste - time.monotonic()))
            m = metriken(args.url, args.api_key)
            cpu, t = cpu_usec(args.deployment), time.monotonic()
            kerne = (cpu - letzt_cpu) / 1e6 / (t - letzt_t)
            print(f"{t - start:.1f}\t{m.get('llamacpp:requests_processing', 0):.0f}\t"
                  f"{m.get('llamacpp:requests_deferred', 0):.0f}\t{kerne:.2f}", flush=True)
            letzt_cpu, letzt_t = cpu, t
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
