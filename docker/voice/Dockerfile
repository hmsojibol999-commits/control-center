# Render image plus the voice stack, so jobs that speak do not pip install it every time (about 1.5 minutes).
# Built by .github/workflows/build-render-image.yml (ghcr.io/<owner>/docuvideo-voice).
# Keep the versions the same as in .github/actions/setup-render (the slow fallback).
ARG BASE
FROM ${BASE}

RUN pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu \
    && pip install chatterbox-tts==0.1.7 faster-whisper "setuptools<81"
