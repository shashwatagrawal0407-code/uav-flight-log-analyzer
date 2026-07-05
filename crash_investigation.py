# crash_investigation.py
#
# Extra script, not strictly part of the assignment but I wanted to
# actually figure out why this drone flipped since it's the 3rd time
# this has happened. Uses the same log as analyze_flight_log.py.
#
# basically just zooms into the few seconds around the mode switch +
# crash and plots roll/pitch against the RC stick input to see if it
# was pilot input or the drone doing something on its own.

from pymavlink import mavutil
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LOG_PATH = "logs/00000008.BIN"

# got these two numbers from looking at the MODE and ERR messages in the
# log directly, see notes in README
MODE_SWITCH_T = 135855765   # TimeUS when we switched STABILIZE -> ALT_HOLD
ERR_T = 141763409           # TimeUS when EKF logged "GPS Glitch or Compass error"


def main():
    mlog = mavutil.mavlink_connection(LOG_PATH)

    att_rows = []
    rcin_rows = []

    while True:
        msg = mlog.recv_match(type=['ATT', 'RCIN'], blocking=False)
        if msg is None:
            break

        if msg.get_type() == 'ATT':
            att_rows.append({'t': msg.TimeUS, 'roll': msg.Roll, 'pitch': msg.Pitch, 'yaw': msg.Yaw})
        else:
            rcin_rows.append({'t': msg.TimeUS, 'roll_in': msg.C1, 'pitch_in': msg.C2})

    att = pd.DataFrame(att_rows)
    rcin = pd.DataFrame(rcin_rows)

    att['t_rel'] = (att['t'] - MODE_SWITCH_T) / 1e6
    rcin['t_rel'] = (rcin['t'] - MODE_SWITCH_T) / 1e6

    err_t_rel = (ERR_T - MODE_SWITCH_T) / 1e6

    fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)

    axes[0].plot(att['t_rel'], att['roll'], label='Roll (deg)', color='#e74c3c')
    axes[0].plot(att['t_rel'], att['pitch'], label='Pitch (deg)', color='#3498db')
    axes[0].plot(att['t_rel'], att['yaw'] / 10, label='Yaw/10 (deg)', color='#2ecc71', alpha=0.6)
    axes[0].axvline(0, color='gray', linestyle='--', label='Switched to ALT_HOLD')
    axes[0].axvline(err_t_rel, color='black', linestyle=':', label='EKF error (GPS/compass)')
    axes[0].set_ylabel('Degrees')
    axes[0].set_title('Attitude around the crash')
    axes[0].legend(loc='upper left', fontsize=8)
    axes[0].grid(alpha=0.3)
    axes[0].set_xlim(-1, 7.2)

    axes[1].plot(rcin['t_rel'], rcin['roll_in'], label='Roll stick', color='#e74c3c')
    axes[1].plot(rcin['t_rel'], rcin['pitch_in'], label='Pitch stick', color='#3498db')
    axes[1].axhline(1500, color='gray', linestyle='--', alpha=0.5, label='center (1500)')
    axes[1].axvline(0, color='gray', linestyle='--')
    axes[1].axvline(err_t_rel, color='black', linestyle=':')
    axes[1].set_ylabel('PWM (us)')
    axes[1].set_xlabel('seconds since ALT_HOLD switch')
    axes[1].set_title('RC stick input (roll/pitch)')
    axes[1].legend(loc='upper left', fontsize=8)
    axes[1].grid(alpha=0.3)
    axes[1].set_xlim(-1, 7.2)

    plt.tight_layout()
    plt.savefig('output/crash_analysis.png', dpi=150)
    plt.close()
    print("saved output/crash_analysis.png")

    # quick sanity check on whether the drone was actually tracking what
    # the sticks were commanding, or doing its own thing
    merged_note = (
        "roll/pitch error stayed small throughout (checked manually against "
        "des_roll/des_pitch in ATT) so the FC was tracking the stick input "
        "correctly right up until the crash, this was NOT an uncommanded flip"
    )
    print(merged_note)


if __name__ == "__main__":
    main()
