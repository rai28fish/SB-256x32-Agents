"""Build the sandbox image: python sandbox_settings/build_sandbox.py"""

import pathlib
import ssl
import subprocess
import sys
import tempfile

DOCKERFILE = pathlib.Path(__file__).with_name("Dockerfile") ## Dockerfile root
cmd = ["docker", "build", "-t", "sb-sandbox"] 

with tempfile.TemporaryDirectory() as tmp: ## tmp folder deleted when "with" block ends
    if sys.platform == "win32":
        # Antivirus that re-signs HTTPS is trusted by Windows but not by the
        # container, so give Docker all the pip certificates (only for Windows)
        pem = pathlib.Path(tmp) / "ca.pem"
        pem.write_text("".join(ssl.DER_cert_to_PEM_cert(c) for c, enc, _ in
                               ssl.enum_certificates("ROOT") if enc == "x509_asn"))
        cmd += ["--secret", f"id=extra_ca,src={pem}"]



    dockerfile_text = DOCKERFILE.read_bytes()
    result = subprocess.run(cmd + ["-"], input=dockerfile_text) 
    sys.exit(result.returncode)


##basically, hands the dockerfile to docker & has docker build the image, but 
##doesn't create the container the agents use yet (installingg a game vs. launching it)