#!/bin/zsh
set -eu
cd -- "${0:A:h}"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests
python3 simulate.py
python3 build_demo.py
if command -v node >/dev/null; then
    node tests/rehearsal.test.js
    node tests/dashboard.test.js
else
    print 'Node is unavailable. The two simulated dashboard tests were skipped.'
fi
print 'Offline tests finished. No remote services were contacted.'
