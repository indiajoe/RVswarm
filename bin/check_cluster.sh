#!/usr/bin/env bash
# Check the set-up on the cluster before evaluations are submitted (RUNBOOK section 4.2): Python,
# SLURM, this swarm's data set and store, and the container that confines algorithm code. Run it
# on a login node. bin/submit_eval.sh submits nothing until it has passed.
#   bin/check_cluster.sh
source "$(dirname "$0")/_common.sh"
exec "$PY" -m harness.cluster_check "$@"
