#!/bin/zsh
# The background job that makes the second live forecast and puts it on GitHub (see scripts/forecast_job.py).
#   scripts/forecast_job.sh install   copy what it needs and switch it on: 1 to 8 January 2027, four times a day until it is done
#   scripts/forecast_job.sh status    is it on, what did it say
#   scripts/forecast_job.sh remove    switch it off and delete its copy of the project
# Everything lives in ~/.local/share/picopast, because macOS can keep background jobs out of ~/Desktop. The copies are made with
# "cp -c", which takes no extra disk space.
set -e
LABEL=com.picopast.second-forecast
HOME_DIR=$HOME/.local/share/picopast/forecast_job
COPY=$HOME_DIR/project
PLIST=$HOME/Library/LaunchAgents/$LABEL.plist
HERE=${0:A:h:h}
NEEDED=(data/raw/viirs_noaa20_{rrs,par}{,_nrt} data/raw/oisst/oisst_v2.1_box_2026.nc data/interim/reconstruct/training_{noaa20,snpp}_operational.parquet
  data/interim/climate/cells_peuk_no_sst_snpp.nc data/interim/habitat/now/{cells_noaa20.nc,stand_in.json,forecast_now.json} data/interim/habitat/sst_8D.nc
  data/interim/habitat/zone_history_model_h{1,2}.txt data/interim/storms/storm_table.parquet data/interim/moana/operational/8D/moana_20240305.nc data/raw/cmc_sst/20240303120000-CMC-L4_GHRSST-SSTfnd-CMC0.1deg-GLOB-v02.0-fv03.0.box.nc)

case "$1" in
  install)
    if [[ -n $(git -C $HERE status --porcelain -- src config scripts) ]]; then echo "commit src, config and scripts first"; exit 1; fi
    if [[ $(git -C $HERE rev-parse HEAD) != $(git -C $HERE rev-parse origin/main) ]]; then echo "push first: the job starts from GitHub's main"; exit 1; fi
    launchctl bootout gui/$UID/$LABEL 2>/dev/null || true
    rm -rf $HOME_DIR
    mkdir -p $HOME_DIR $HOME/Library/LaunchAgents
    git clone -q $HERE $COPY
    git -C $COPY remote set-url origin $(git -C $HERE remote get-url origin)
    for k in user.name user.email; do git -C $COPY config $k "$(git -C $HERE config $k)"; done
    cp -cR $HERE/.venv $COPY/.venv
    echo "$COPY/src" > $COPY/.venv/lib/python3.11/site-packages/_editable_impl_picopast.pth
    for f in $NEEDED; do
      mkdir -p $COPY/${f:h}
      cp -cR $HERE/$f $COPY/$f
    done
    cp $HERE/scripts/forecast_job.py $HOME_DIR/forecast_job.py
    {
      cat <<XML
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$COPY/.venv/bin/python</string><string>$HOME_DIR/forecast_job.py</string></array>
  <key>WorkingDirectory</key><string>$HOME_DIR</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>StartCalendarInterval</key><array>
XML
      for d in 1 2 3 4 5 6 7 8; do for h in 9 13 17 21; do
        echo "    <dict><key>Month</key><integer>1</integer><key>Day</key><integer>$d</integer><key>Hour</key><integer>$h</integer><key>Minute</key><integer>40</integer></dict>"
      done; done
      cat <<XML
  </array>
  <key>StandardOutPath</key><string>$HOME_DIR/job.log</string>
  <key>StandardErrorPath</key><string>$HOME_DIR/job_errors.log</string>
</dict></plist>
XML
    } > $PLIST
    plutil -lint -s $PLIST
    launchctl bootstrap gui/$UID $PLIST
    echo "installed: it tries at 9:40, 13:40, 17:40 and 21:40 from 1 to 8 January 2027, and at every login, until the forecast is on GitHub" ;;
  status)
    launchctl print gui/$UID/$LABEL 2>/dev/null | grep -E "state =|last exit code" || echo "not switched on (done, or never installed)"
    tail -n 5 $HOME_DIR/job.log 2>/dev/null || true ;;
  remove)
    launchctl bootout gui/$UID/$LABEL 2>/dev/null || true
    rm -f $PLIST
    rm -rf $HOME_DIR
    echo "job and its copy removed" ;;
  *) echo "use: $0 install | status | remove"; exit 2 ;;
esac
