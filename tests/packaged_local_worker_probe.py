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

# Exercise the real service identities under both ordinary DAC and the
# packaged AppArmor profile. The admin must publish the QR projection while
# the listener can only read it; unrelated guest processes cannot read it.
runner._prepare_guest_service_socket()
runner._prepare_local_guest_permissions()
registry_path = str(runner.LOCAL_QR_ROUTES)
identifier = "A" * 32
subprocess.run(
    [sys.executable, "-c", "from qr_registry import QRRegistry; import sys; "
     "QRRegistry(sys.argv[1]).publish([sys.argv[2]])", registry_path, identifier],
    user=2100, group=2000, extra_groups=[], check=True,
)
subprocess.run(
    [sys.executable, "-c", "from qr_registry import QRRegistry; import sys; "
     "assert QRRegistry(sys.argv[1]).allows(sys.argv[2])", registry_path, identifier],
    user=2110, group=2110, extra_groups=[], check=True,
)
subprocess.run(
    [sys.executable, "-c", "from qr_registry import QRRegistry; import sys; "
     "assert not QRRegistry(sys.argv[1]).read()", registry_path],
    user=2101, group=2101, extra_groups=[], check=True,
)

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
