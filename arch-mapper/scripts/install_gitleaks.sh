#!/usr/bin/env bash
# Install the pinned gitleaks release into tools/bin without sudo.
set -euo pipefail

VERSION="${GITLEAKS_VERSION:-8.30.1}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${ROOT}/tools/bin/gitleaks"

if [ -x "${DEST}" ]; then
    echo "gitleaks: already installed at ${DEST} ($("${DEST}" version))"
    exit 0
fi

case "$(uname -m)" in
    x86_64|amd64) ARCH="x64" ;;
    aarch64|arm64) ARCH="arm64" ;;
    armv7l|armv6l) ARCH="armv6" ;;
    *) echo "gitleaks: unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

ASSET="gitleaks_${VERSION}_linux_${ARCH}.tar.gz"
CHECKSUMS="gitleaks_${VERSION}_checksums.txt"
BASE="https://github.com/gitleaks/gitleaks/releases/download/v${VERSION}"

tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT

echo "gitleaks: downloading ${ASSET}"
curl -fsSL "${BASE}/${ASSET}" -o "${tmpdir}/${ASSET}"
curl -fsSL "${BASE}/${CHECKSUMS}" -o "${tmpdir}/${CHECKSUMS}"

(
    cd "${tmpdir}"
    grep "  ${ASSET}\$" "${CHECKSUMS}" | sha256sum --check -
    tar -xzf "${ASSET}" gitleaks
)

mkdir -p "${ROOT}/tools/bin"
install -m 0755 "${tmpdir}/gitleaks" "${DEST}"
echo "gitleaks: installed $("${DEST}" version) at ${DEST}"
