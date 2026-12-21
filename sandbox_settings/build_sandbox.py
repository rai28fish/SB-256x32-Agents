"""Build the sandbox image:  python sandbox_settings/build_sandbox.py"""

import pathlib
import ssl
import subprocess
import sys
import tempfile

DOCKERFILE = pathlib.Path(__file__).with_name("Dockerfile")
cmd = ["docker", "build", "-t", "sb-sandbox"]

with tempfile.TemporaryDirectory() as tmp:
    if sys.platform == "win32":
        # Antivirus that re-signs HTTPS is trusted by Windows but not by the
        # container, so lend pip the certificates Windows already trusts.
        pem = pathlib.Path(tmp) / "ca.pem"
        pem.write_text("".join(ssl.DER_cert_to_PEM_cert(c) for c, enc, _ in
                               ssl.enum_certificates("ROOT") if enc == "x509_asn"))
        cmd += ["--secret", f"id=extra_ca,src={pem}"]
    # "-" sends only the Dockerfile text, none of the files around it
    sys.exit(subprocess.run(cmd + ["-"], input=DOCKERFILE.read_bytes()).returncode)
