"""Start an independent, local-only judge demo. Requires Python 3 and Docker Compose."""
import argparse
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent
COMPOSE = ["docker", "compose", "-p", "garden-tile-oci-demo", "-f", "compose.yaml"]


def compose(*args, **kwargs):
    subprocess.run(COMPOSE + list(args), cwd=ROOT, check=True,
                   env=dict(os.environ, GARDEN_PORT="18081", OPENAI_API_KEY=""), **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop"], nargs="?", default="start")
    parser.add_argument("--emulated", action="store_true", help="Emulate ARM64 on x86 Docker Desktop")
    args = parser.parse_args()
    if args.action == "start" and not args.emulated:
        # Docker Desktop may have cached ARM images from a previous emulation run.
        arch = subprocess.check_output(
            ["docker", "info", "--format", "{{.Architecture}}"], text=True
        ).strip()
        native = {"x86_64": "amd64", "aarch64": "arm64"}.get(arch, arch)
        os.environ["DOCKER_DEFAULT_PLATFORM"] = f"linux/{native}"
        if native == "amd64":
            COMPOSE.extend(["-f", "compose.demo.yaml"])
    if args.emulated:
        COMPOSE.extend(["-f", "compose.arm64.yaml", "-f", "compose.emulation.yaml"])
    if args.action == "stop":
        compose("down")
        return
    compose("up", "--wait", "--wait-timeout", "2400")
    compose("exec", "-T", "core", "python", "manage.py", "shell",
            input=(ROOT / "infra/seed_demo.py").read_bytes())
    print("Open http://127.0.0.1:18081/login")
    print("Gardener: demo@example.com   Password: Balcony!2026")
    print("Use nursery@example.com or events@example.com in the business or organisation portal.")


if __name__ == "__main__":
    main()
