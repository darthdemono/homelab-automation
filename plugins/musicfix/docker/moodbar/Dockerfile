# moodbar generator for musicFix.
#
# The classic GStreamer `moodbar` tool was dropped from Debian/Ubuntu (it never
# left gstreamer 0.10), so instead of resurrecting that toolchain we compute the
# identical on-disk format ourselves: 1000 RGB triplets (3000 bytes) that
# Clementine / Amarok / Strawberry read as the coloured seek-bar.
#
# Decode is via ffmpeg to raw PCM; the spectral -> RGB mapping is numpy. A
# worklist runner keeps one container alive for the whole 11k-file job.
FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Regenerate with: uv pip compile --generate-hashes --python-version 3.11 requirements.in
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt

COPY run.py /opt/run.py
ENTRYPOINT ["python3", "/opt/run.py"]
