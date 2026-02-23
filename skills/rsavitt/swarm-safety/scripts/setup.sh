#!/usr/bin/env bash
set -euo pipefail

# SWARM Safety - setup script
# Installs the swarm-safety package with runtime dependencies

if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
  echo "Error: pip is not installed. Please install Python 3.10+ and pip first."
  exit 1
fi

PIP_CMD="pip"
if ! command -v pip &> /dev/null; then
  PIP_CMD="pip3"
fi

echo "Installing swarm-safety[runtime]>=1.7.0 ..."
$PIP_CMD install "swarm-safety[runtime]>=1.7.0"

echo "swarm-safety installed successfully."
echo "Run 'swarm list' to see available scenarios."
