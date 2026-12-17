#!/bin/zsh
cd -- "${0:A:h}"
umask 077
python3 app.py --open || read -r '?Press Return to close.'
