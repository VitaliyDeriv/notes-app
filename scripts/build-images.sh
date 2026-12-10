#!/usr/bin/env bash
# Збирає образи обох сервісів у версіях 1.0.0 і 1.1.0 та завантажує їх у minikube.
# Використання: ./scripts/build-images.sh [версія ...]   (за замовчуванням 1.0.0 1.1.0)
set -euo pipefail

cd "$(dirname "$0")/.."
if [ "$#" -eq 0 ]; then
  set -- 1.0.0 1.1.0
fi

for version in "$@"; do
  for service in notes-api gateway; do
    echo ">>> building ${service}:${version}"
    docker build \
      --build-arg "APP_VERSION=${version}" \
      -t "${service}:${version}" \
      "services/${service}"
    if command -v minikube >/dev/null 2>&1 && minikube status >/dev/null 2>&1; then
      echo ">>> loading ${service}:${version} into minikube"
      minikube image load "${service}:${version}"
    fi
  done
done

echo "Done. Images:"
docker images --format '{{.Repository}}:{{.Tag}}' | grep -E '^(notes-api|gateway):' | sort
