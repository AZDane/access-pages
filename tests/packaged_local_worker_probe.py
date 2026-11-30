"""Verify isolated local-HTTPS workers can import packaged shared modules."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys


RUNNER = Path("/usr/local/bin/app_runner.py")


def load_runner():
    spec = importlib.util.spec_from_file_location("packaged_app_runner", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = load_runner()
assert runner.RUNTIME_ENVIRONMENT["PYTHONPATH"] == "/app"

loader = r"""
import importlib.util
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location(path.stem, path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
"""

configuration = json.dumps({
    "hostname": "worker-probe.duckdns.org",
    "private_ip": "192.168.1.10",
    "host_port": 8443,
    "source_networks": ["192.168.1.0/24"],
    "acme_email": "worker-probe@example.invalid",
    "accept_lets_encrypt_terms": True,
})

for script, extra in (
    ("/usr/local/bin/local_provisioner.py", {}),
    ("/usr/local/bin/local_listener.py", {
        "LOCAL_GUEST_CONFIG_JSON": configuration,
    }),
):
    environment = {**runner.RUNTIME_ENVIRONMENT, **extra}
    subprocess.run(
        [sys.executable, "-c", loader, script],
        cwd="/tmp",
        env=environment,
        check=True,
    )
