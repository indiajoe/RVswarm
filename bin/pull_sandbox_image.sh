#!/usr/bin/env bash
# Fetch the container image in which algorithm code runs (RUNBOOK section 10.3): Debian with the
# GCC compilers for C, C++ and Fortran, from the official Docker image `gcc`. Roar cannot build
# images (that needs root) but can pull them. The swarm's Python environment is mounted into the
# container read-only, so nothing is installed in the image. Run once, on a compute node: packing
# the image takes more memory than a login node allows (mksquashfs is killed there, exit status 137):
#   srun --account=sqm107_b --partition=sla-prio --cpus-per-task=4 --mem=16G --time=00:30:00 \
#        --pty bin/pull_sandbox_image.sh
#   bin/pull_sandbox_image.sh              -> /storage/work/$USER/rvswarm_images/gcc_13.5.0-bookworm.sif
#   bin/pull_sandbox_image.sh FILE.sif     -> elsewhere; then set RVSWARM_SANDBOX_IMAGE=FILE.sif in config/local.env
# If the pull runs out of space, point APPTAINER_TMPDIR at a larger directory (not on /scratch).
set -eu
TAG=13.5.0-bookworm
U="${USER:-$(id -un)}"
OUT="${1:-/storage/work/$U/rvswarm_images/gcc_$TAG.sif}"
if [ -e "$OUT" ]; then echo "$OUT already exists"; exit 0; fi
command -v apptainer >/dev/null 2>&1 || module load apptainer 2>/dev/null || true
command -v apptainer >/dev/null 2>&1 || { echo "apptainer not found on this host"; exit 1; }
mkdir -p "$(dirname "$OUT")"
# as ICDS recommends: Apptainer's cache in the work directory (home is small), temporary files in /tmp
export APPTAINER_CACHEDIR="${APPTAINER_CACHEDIR:-/storage/work/$U/.apptainer_cache}"
export APPTAINER_TMPDIR="${APPTAINER_TMPDIR:-${TMPDIR:-/tmp}}"
apptainer pull "$OUT" "docker://gcc:$TAG"
apptainer exec "$OUT" sh -c 'cc --version | head -1; c++ --version | head -1; gfortran --version | head -1'
sha256sum "$OUT"
echo "Image ready. Next: bin/check_cluster.sh"
