# syntax=docker/dockerfile:1

FROM ubuntu:24.04 AS genetico
RUN apt-get update \
    && apt-get install -y --no-install-recommends g++ make \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY genetico/Makefile genetico/genetico.cpp ./
RUN make genetico

FROM minizinc/minizinc:2.10.0-noble
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    SOLVER_DIR=/srv/solver \
    GENETICO_BIN=/srv/genetico/genetico \
    DATOS_DUMP=/srv/datos/dump.sql \
    DJANGO_STATIC_ROOT=/srv/staticfiles
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv libstdc++6 curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
RUN groupadd --system espectro && useradd --system --gid espectro --create-home --home-dir /home/espectro espectro
WORKDIR /srv
COPY --chown=espectro:espectro app/ app/
COPY --chown=espectro:espectro solver/ solver/
COPY --chown=espectro:espectro datos/dump.sql datos/dump.sql
COPY --from=genetico --chown=espectro:espectro /src/genetico genetico/genetico
COPY docker/arranque.sh /usr/local/bin/arranque.sh
RUN chmod 755 /usr/local/bin/arranque.sh && mkdir -p /srv/staticfiles && chown espectro:espectro /srv/staticfiles
USER espectro
WORKDIR /srv/app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
    CMD curl -fsS http://127.0.0.1:8000/ > /dev/null || exit 1
ENTRYPOINT ["/usr/local/bin/arranque.sh"]
CMD ["gunicorn", "espectro.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "300"]
