#!/usr/bin/env bash
# Download the futures archive (about 700 MB) at the exact commit used in the study.
set -euo pipefail
SHA=bbf5cf823e16be1cca27493a94099eb8cf33f6e7
mkdir -p data && cd data
git clone --filter=blob:none --no-checkout https://github.com/robcarver17/pysystemtrade.git
cd pysystemtrade
git sparse-checkout set data/futures
git checkout "$SHA"
