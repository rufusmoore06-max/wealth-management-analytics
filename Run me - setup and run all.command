#!/bin/bash
# Double-click this file in Finder. It opens Terminal and:
#   1. finds Python on this Mac
#   2. creates a private Python environment in .venv (first run only)
#   3. installs the packages in requirements.txt
#   4. downloads real prices and runs all six projects + the tests
# Everything it prints is also saved to setup_log.txt.

cd "$(dirname "$0")" || exit 1
exec > >(tee setup_log.txt) 2>&1
echo "Started $(date)"

PY=""
for cand in python3.13 python3.12 python3.11 python3.10 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if command -v "$cand" >/dev/null 2>&1; then PY="$(command -v "$cand")"; break; fi
done
if [ -z "$PY" ]; then
  if xcode-select -p >/dev/null 2>&1; then
    PY="/usr/bin/python3"
  else
    echo "Python isn't installed yet. A window will ask to install Apple's command line"
    echo "developer tools: click Install, wait for it to finish, then double-click this file again."
    xcode-select --install
    echo "STATUS: NEEDS_PYTHON"
    exit 1
  fi
fi
echo "Using $PY ($("$PY" --version 2>&1))"

if [ ! -x .venv/bin/python ]; then
  echo "Creating .venv ..."
  "$PY" -m venv .venv || { echo "STATUS: VENV_FAILED"; exit 1; }
fi
source .venv/bin/activate
echo "Installing packages (takes a minute or two the first time) ..."
python -m pip install --upgrade pip -q
python -m pip install -r requirements.txt -q || { echo "STATUS: INSTALL_FAILED"; exit 1; }

echo "Running all six projects with live prices ..."
rm -f data/prices_*.csv
python run_all.py
RC=$?
if [ $RC -ne 0 ]; then
  echo "STATUS: FAILED (see the error above)"
elif grep -q "SAMPLE data" setup_log.txt; then
  echo "STATUS: DONE_BUT_SAMPLE_DATA"
else
  echo "STATUS: DONE"
fi
echo "Finished $(date). You can close this window."
