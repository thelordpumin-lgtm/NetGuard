FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install diagnostic tools required for authorized ICMP ping and Nmap port/host checks.
# Setting suid on ping allows the non-root `netguard` user to execute ICMP probes when
# container runtime capabilities permit CAP_NET_RAW; TCP/demo probes work without it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends iputils-ping nmap \
    && rm -rf /var/lib/apt/lists/* \
    && chmod u+s "$(command -v ping)"

RUN groupadd --system netguard \
    && useradd --system --gid netguard --create-home --home-dir /home/netguard netguard \
    && mkdir -p /data \
    && chown -R netguard:netguard /app /data

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=netguard:netguard app ./app

USER netguard

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4).status == 200 else 1)"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
