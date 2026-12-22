# The sandbox behind both models' shell tools: the same for both. It is built with no
# access to this repository's files, so nothing from here can end up inside it:
#
#   python sandbox_settings/build_sandbox.py

# temporary sandbox for downloading python and other resources
FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS tools

# install OSS cad suite & extract yosys specifically 
ADD --checksum=sha256:51d4d46f5133e8a0d970cf363b96698843fd8a9d3c774e5f0a26f07f98221d00 \
    https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-12-19/oss-cad-suite-linux-x64-20261219.tgz /tmp/oss.tgz
RUN mkdir /out && tar -xzf /tmp/oss.tgz -C /out --wildcards \
    'oss-cad-suite/bin/yosys*' 'oss-cad-suite/libexec/yosys*' 'oss-cad-suite/lib/*' \
    'oss-cad-suite/share/yosys/*' 'oss-cad-suite/etc/*' 'oss-cad-suite/VERSION' 

# the real sandbox, starting with python installation
FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
# extra_ca is only used on a laptop whose antivirus re-signs HTTPS. It is a build secret: available to this one step, never stored in the image.
# installs amaranth & numpy
RUN --mount=type=secret,id=extra_ca \
    cat "$(python -c 'from pip._vendor import certifi; print(certifi.where())')" > /tmp/ca.pem \
 && if [ -f /run/secrets/extra_ca ]; then cat /run/secrets/extra_ca >> /tmp/ca.pem; fi \
 && PIP_CERT=/tmp/ca.pem pip install --no-cache-dir amaranth==0.5.9 numpy==2.5.2 \
 && rm /tmp/ca.pem
#oss cad suite from the previous temporary sandbox
COPY --from=tools /out/oss-cad-suite /opt/oss-cad-suite
# A link to a wrapper script would break its relative paths, so agents can just type "yosys" instead of full path
RUN printf '#!/bin/sh\nexec /opt/oss-cad-suite/bin/yosys "$@"\n' > /usr/local/bin/yosys \
 && chmod +x /usr/local/bin/yosys && yosys -V
ENV PYTHONDONTWRITEBYTECODE=1 HOME=/work TMPDIR=/tmp
#run as a normal user instead of an admin

USER 1000:1000
# /work sets the starting/home folder. temporary files go in /tmp
WORKDIR /work
CMD ["sh", "-c", "while true; do sleep 5; done"]
