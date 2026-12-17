#!/bin/zsh
set -eu
cd -- "${0:A:h}"
umask 077
python3 configure.py || read -r '?Press Return to close.'
