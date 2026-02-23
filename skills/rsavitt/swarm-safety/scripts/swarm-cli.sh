#!/usr/bin/env bash
set -euo pipefail

# SWARM Safety - CLI wrapper
# Thin wrapper around python -m swarm

exec python3 -m swarm "$@"
