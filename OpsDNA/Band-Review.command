#!/bin/zsh
cd -- "${0:A:h}"
print 'Use View handover in OpsDNA. Copy the brief only after checking the contents.'
print 'Nothing is posted automatically. Use a private Band room with a reviewer you trust.'
if [[ -d /Applications/Band.app || -d "$HOME/Applications/Band.app" ]]; then
  open -a Band
else
  open https://docs.band.ai/band-desktop/install
fi
