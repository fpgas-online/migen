#!/usr/bin/env bash
# Release the distribution on PyPI and push the current version tag. A failed release can be rerun harmlessly.
# With --test, upload to TestPyPI instead and do not tag; this works from any commit.
# Requires PYPI_API_TOKEN to be set.

set -euo pipefail

export TWINE_USERNAME=__token__
export TWINE_PASSWORD="${PYPI_API_TOKEN:?}"

die() { echo "$0: $*" >&2; exit 1; }

index=https://pypi.org
repository=pypi
tag=yes
if [ "${1:-}" = --test ]; then
    index=https://test.pypi.org
    repository=testpypi
    tag=no
    shift
fi
[ $# -eq 0 ] || die "usage: $0 [--test]"

cd "$(git rev-parse --show-toplevel)"
rm -rf dist
version=$(sed -n 's/^version = "\(.*\)"$/\1/p' pyproject.toml)
[ -n "$version" ] || die "no version in pyproject.toml"

python3 -m build
python3 -m twine check --strict dist/*

if python3 -c "import sys, urllib.request; urllib.request.urlopen(sys.argv[1])" "$index/pypi/migen/$version/json" 2> /dev/null; then
    echo "Upload skipped: v$version is already on $index"
else
    python3 -m twine upload --repository $repository dist/*
fi

if [ $tag = yes ]; then
    if git ls-remote --exit-code origin "refs/tags/$version" > /dev/null; then
        echo "Tag $version already exists"
    else
        git push origin "HEAD:refs/tags/$version"
    fi
fi
