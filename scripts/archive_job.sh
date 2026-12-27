#!/bin/zsh
# The background job that saves each Copernicus ocean forecast (see scripts/copernicus_archive.py).
#   scripts/archive_job.sh install   set it up (three quick looks a day; one download per new forecast)
#   scripts/archive_job.sh status    is it on, what has it saved
#   scripts/archive_job.sh remove    switch it off and delete the job; the saved forecasts stay
# Everything lives in ~/.local/share/picopast, because macOS can keep background jobs out of ~/Desktop.
set -e
LABEL=com.picopast.copernicus-archive
HOME_DIR=$HOME/.local/share/picopast
PLIST=$HOME/Library/LaunchAgents/$LABEL.plist
HERE=${0:A:h}

case "$1" in
  install)
    mkdir -p $HOME_DIR $HOME/Library/LaunchAgents
    if [[ ! -x $HOME_DIR/venv/bin/python ]]; then
      python3 -m venv $HOME_DIR/venv
      $HOME_DIR/venv/bin/pip install -q "copernicusmarine==2.5.3"
    fi
    cp $HERE/copernicus_archive.py $HOME_DIR/copernicus_archive.py
    cat > $PLIST <<XML
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$HOME_DIR/venv/bin/python</string><string>$HOME_DIR/copernicus_archive.py</string></array>
  <key>WorkingDirectory</key><string>$HOME_DIR</string>
  <key>StartCalendarInterval</key><array>
    <dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>30</integer></dict>
    <dict><key>Hour</key><integer>15</integer><key>Minute</key><integer>30</integer></dict>
    <dict><key>Hour</key><integer>21</integer><key>Minute</key><integer>30</integer></dict></array>
  <key>ProcessType</key><string>Background</string>
  <key>StandardOutPath</key><string>$HOME_DIR/archive.log</string>
  <key>StandardErrorPath</key><string>$HOME_DIR/archive_errors.log</string>
</dict></plist>
XML
    launchctl bootout gui/$UID/$LABEL 2>/dev/null || true
    launchctl bootstrap gui/$UID $PLIST
    echo "installed; first run now"
    launchctl kickstart gui/$UID/$LABEL ;;
  status)
    launchctl print gui/$UID/$LABEL 2>/dev/null | grep -E "state =|last exit code" || echo "not installed"
    tail -n 5 $HOME_DIR/archive.log 2>/dev/null || true
    echo "saved: $(find $HOME_DIR/copernicus_forecasts -name '*.nc' 2>/dev/null | wc -l | tr -d ' ') forecasts in $HOME_DIR/copernicus_forecasts" ;;
  remove)
    launchctl bootout gui/$UID/$LABEL 2>/dev/null || true
    rm -f $PLIST
    echo "job removed; saved forecasts stay in $HOME_DIR/copernicus_forecasts" ;;
  *) echo "use: $0 install | status | remove"; exit 2 ;;
esac
