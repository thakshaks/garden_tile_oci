FROM postgres:16-bookworm

# Use PostgreSQL's Debian packages for the build target architecture.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       postgresql-16-postgis-3 postgresql-16-postgis-3-scripts \
    && test -f /usr/share/postgresql/16/extension/postgis.control \
    && rm -rf /var/lib/apt/lists/*
