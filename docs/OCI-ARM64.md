# Garden Tile on OCI Ampere

Run commands from the garden_tile_oci checkout. The original Garden_tile checkout and its volumes stay separate. The OCI development project uses garden-tile-oci and the production project uses garden-tile-oci-production. Do not reuse a project name with -p or COMPOSE_PROJECT_NAME. No production secrets, certificates or database files are copied.

## Native ARM64 and local emulation

Use a Linux ARM64 host with Docker Engine, Compose v2.24.4 or newer and Python 3. Docker Desktop can emulate ARM64 on x86 machines. Check that linux/arm64 appears in docker buildx inspect before using emulation. Emulated builds and first-time database setup can take much longer. Use the target VM for performance measurements.

On this x86 Docker Desktop environment the ARM Redis binary reported a kernel safety warning and stopped. The Windows example uses a local-only override to run Redis on x86 and the other services under ARM emulation. Keep the safety check enabled. On native Ampere use the Linux commands without the emulation file or the --emulated flag. If Redis reports the same warning there, update the host kernel before proceeding.

The following commands start the isolated development stack. On Windows PowerShell set the Compose files with the first line. The variable only affects the current shell.

~~~powershell
$env:COMPOSE_FILE = 'compose.yaml;compose.arm64.yaml;compose.emulation.yaml'
docker compose config --quiet
docker compose build
docker compose up -d --wait --wait-timeout 2400
python tests/arm64_check.py --emulated
Get-Content -Raw tests/location_check.py | docker compose exec -T location python manage.py shell
~~~

On a Linux shell, use the following commands.

~~~sh
export COMPOSE_FILE=compose.yaml:compose.arm64.yaml
docker compose config --quiet
docker compose build
docker compose up -d --wait --wait-timeout 2400
python3 tests/arm64_check.py
docker compose exec -T location python manage.py shell < tests/location_check.py
~~~

Open http://localhost:18080/login locally. From a workstation, use an SSH tunnel for a remote development instance. Keep the development gateway on loopback. Use docker compose down to stop while preserving volumes. Clear COMPOSE_FILE before switching folders or opening another project in this shell. Use Remove-Item Env:COMPOSE_FILE in PowerShell or unset COMPOSE_FILE in a Linux shell.

## Production

Follow [Production setup](Production.md) for DNS, secrets, TLS and access restrictions. On an Ampere VM the standard production build targets ARM64 natively. For explicit platform selection append -f compose.arm64.yaml after -f compose.production.yaml on every production command. Confirm docker compose config --quiet using the same files and production environment. Use the production certificate and HTTPS checks instead of the development gateway smoke test.

## Verification scope

Use --quick to omit the additional pip and GDAL import checks during emulation. This still verifies the running service architectures, the PostGIS distance calculation and the development gateway. The local Docker Desktop run used twelve ARM64 services and x86 Redis. Run the Linux checks without --emulated or --quick on Ampere before a public release. Previous performance figures in copied reports apply to the original workstation build.

## Image choices

- The upstream [PostGIS image](https://github.com/postgis/docker-postgis) used by the original project targets AMD64. This copy builds PostgreSQL 16 with the matching PostGIS 3 packages from the [PostgreSQL Debian repository](https://www.postgresql.org/download/linux/debian/). Both SQL initialisers enable the extension. Start with a fresh volume. Migrate existing data using a tested logical backup and restore.
- The Django and FastAPI images install Python packages inside their target Linux image. Location also installs GDAL. The verification script checks image architectures, Python dependency consistency, GIS loading and a database distance calculation.
- The frontend build runs on the builder architecture using the lockfile. Only static output goes into the target Nginx image. Docker documents this pattern in its [multi-platform build guide](https://docs.docker.com/build/building/multi-platform/).
- Browser automation and the original workstation performance measurements in the copied documentation are independent of a native Ampere capacity test.
