# UAV Flight Log Analyzer

Project 4 (Days 12-13) - parses a real ArduPilot flight log and pulls out
attitude/altitude data, plots it, and computes a few basic stats.

I used `pymavlink` to read the `.bin` log directly (this is the same
library the actual ArduPilot devs use for log analysis, way easier than
trying to parse the binary format yourself). Log is a real flight from
one of our test builds, not a downloaded sample - included in this repo
under `logs/`.

## Hardware

- Pixhawk 6C Mini
- UNIRC 7 (RC receiver)
- Air 40A ESCs
- 5008 340KV motors
- PM06 power module

## What's in here

```
├── analyze_flight_log.py      main script, does the parsing + basic plots + metrics
├── crash_investigation.py     extra script, digs into why this flight crashed
├── logs/
│   └── 00000008.BIN           the actual log file
├── output/
│   ├── full_flight_plot.png
│   ├── crash_analysis.png
│   └── metrics.txt
├── requirements.txt
└── README.md
```

## How to run it

```
pip install -r requirements.txt
python analyze_flight_log.py
python crash_investigation.py
```

First one parses the whole log, prints the metrics, and makes the
roll/pitch/yaw + altitude plot. Second one is a more zoomed in look at
the last few seconds before the crash.

## Metrics (from this log)

```
flight_duration_s: 40.4
max_altitude_m: 1.88
min_altitude_m: -1.18
altitude_hold_std_dev_m: 0.75
```

Yeah I know these numbers look small, that's because this flight was
really short and ended in a crash, not because the script is wrong. Full
metrics output is in `output/metrics.txt`.

## Why this log actually crashed (bonus investigation)

So this wasn't just a random log I grabbed to satisfy the assignment,
it's from an actual crash we had, and honestly the same issue has now
happened on 3 different builds so I wanted to actually figure out what's
going on instead of just guessing.

Timeline from the log:
1. Flying fine in STABILIZE
2. Switched to ALT_HOLD
3. ~5.9s later the log has an ERR message: `GPS Glitch or Compass error`
   (this is the EKF_CHECK failing on bad innovation variance)
4. Log just stops ~1 second after that, ~6.9s after the mode switch -
   pretty sure this is just power dying on impact

Things I ruled out:
- **GPS** - stayed on a stable 3D fix the entire time (6 sats, HDOP
  1.87), so it wasn't a GPS dropout at least
- **Vibration** - checked the VIBE messages, all low and no clipping,
  so it's not a prop balance / mounting issue
- **Uncommanded flip** - checked actual roll/pitch against
  des_roll/des_pitch (the commanded values) and they track pretty
  closely, and RC stick input matches the attitude changes. So the FC
  was doing what the sticks told it right up until the error, this
  wasn't the aircraft randomly flipping on its own

What I think is actually going on:
- Pulled the PARM messages and `COMPASS_MOTCT` is 0, and `COMPASS_MOT_X/Y/Z`
  are all 0 too - so motor interference compensation for the compass was
  never set up
- Also `ARMING_CHECK = 0`, meaning literally none of the pre-arm safety
  checks were on, so if the compass was already unhappy it would still
  let us arm and fly
- PM06 carries the full battery current, and if it's mounted anywhere
  close to the compass, current draw during a maneuver could be
  disturbing the heading estimate, which would explain why this only
  seems to happen after switching into ALT_HOLD (relies on the EKF a lot
  more than STABILIZE does) and not in STABILIZE where we've never had
  this happen

Since this has happened 3 times now on different aircraft, my best guess
is it's this compass/interference thing rather than something specific
to one drone. Next things to actually try:

- turn ARMING_CHECK back on so a bad compass gets caught before takeoff
  instead of mid-flight
- actually run COMPASS_MOT calibration (fly circles at a few different
  throttle levels with it set to log current)
- check how far the compass is physically mounted from the PM06/ESC
  wiring

## Tools used
- pymavlink for reading the log
- pandas for handling the data
- matplotlib for the plots
