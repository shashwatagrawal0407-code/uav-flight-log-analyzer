# UAV Flight Log Analyzer
# Author: Shashwat Agrawal
# Project 4 
#
# Parses a real ArduPilot .bin log file using pymavlink, pulls out the
# attitude/altitude/gps data, makes some plots and prints a few basic
# stats about the flight.
#
# Log used: 00000008.BIN, this is an actual log from one of our test
# flights (Pixhawk 6C mini + UNIRC 7 ESC). Flight ended in a crash so
# some of the numbers here (esp. altitude) are pretty small, that's not
# a bug, the flight was just really short.

from pymavlink import mavutil
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

LOG_PATH = "logs/00000008.BIN"


def parse_log(path):
    # pymavlink gives you a connection object and you just keep calling
    # recv_match until it returns None. did it this way instead of
    # looping per message type since that means reading the file 3x
    mlog = mavutil.mavlink_connection(path)

    att_list = []
    baro_list = []
    gps_list = []
    rcin_list = []
    mode_list = []

    while True:
        msg = mlog.recv_match(type=['ATT', 'BARO', 'GPS', 'RCIN', 'MODE'], blocking=False)
        if msg is None:
            break

        msg_type = msg.get_type()

        if msg_type == 'ATT':
            att_list.append({
                't_us': msg.TimeUS,
                'roll': msg.Roll,
                'pitch': msg.Pitch,
                'yaw': msg.Yaw,
                'des_roll': msg.DesRoll,
                'des_pitch': msg.DesPitch
            })

        elif msg_type == 'BARO':
            baro_list.append({'t_us': msg.TimeUS, 'alt': msg.Alt})

        elif msg_type == 'GPS':
            gps_list.append({
                't_us': msg.TimeUS,
                'alt': msg.Alt,
                'status': msg.Status,
                'nsats': msg.NSats,
                'hdop': msg.HDop
            })

        elif msg_type == 'RCIN':
            rcin_list.append({'t_us': msg.TimeUS, 'roll_in': msg.C1, 'pitch_in': msg.C2})

        elif msg_type == 'MODE':
            mode_list.append({'t_us': msg.TimeUS, 'mode_num': msg.Mode})

    att_df = pd.DataFrame(att_list)
    baro_df = pd.DataFrame(baro_list)
    gps_df = pd.DataFrame(gps_list)
    rcin_df = pd.DataFrame(rcin_list)
    mode_df = pd.DataFrame(mode_list)

    return att_df, baro_df, gps_df, rcin_df, mode_df


def compute_metrics(att_df, baro_df):
    # flight duration -> just first and last ATT timestamp, close enough
    duration_s = (att_df['t_us'].max() - att_df['t_us'].min()) / 1e6

    max_alt = baro_df['alt'].max()
    min_alt = baro_df['alt'].min()

    # skipping the first few baro samples because there's a bit of a
    # startup transient before the baro settles, doesn't really affect
    # the std dev much but felt more correct to exclude it
    hold_dev = baro_df['alt'].iloc[10:].std()

    metrics = {
        "flight_duration_s": round(duration_s, 1),
        "max_altitude_m": round(max_alt, 2),
        "min_altitude_m": round(min_alt, 2),
        "altitude_hold_std_dev_m": round(hold_dev, 2),
    }

    return metrics


def plot_full_flight(att_df, baro_df, out_path="full_flight_plot.png"):
    t0 = att_df['t_us'].min()

    att_df = att_df.copy()
    baro_df = baro_df.copy()
    att_df['t_s'] = (att_df['t_us'] - t0) / 1e6
    baro_df['t_s'] = (baro_df['t_us'] - t0) / 1e6

    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

    axes[0].plot(att_df['t_s'], att_df['roll'], label='Roll (deg)', color='#e74c3c')
    axes[0].plot(att_df['t_s'], att_df['pitch'], label='Pitch (deg)', color='#3498db')
    # dividing yaw by 10 just so it fits on the same scale as roll/pitch,
    # otherwise it dominates the plot since it goes 0-360
    axes[0].plot(att_df['t_s'], att_df['yaw'] / 10, label='Yaw/10 (deg)', color='#2ecc71', alpha=0.6)
    axes[0].set_ylabel('Degrees')
    axes[0].set_title('Attitude over full flight')
    axes[0].legend(loc='upper left', fontsize=8)
    axes[0].grid(alpha=0.3)

    axes[1].plot(baro_df['t_s'], baro_df['alt'], color='#9b59b6')
    axes[1].set_ylabel('Altitude (m, baro)')
    axes[1].set_xlabel('Seconds since log start')
    axes[1].set_title('Barometric altitude over full flight')
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def main():
    att_df, baro_df, gps_df, rcin_df, mode_df = parse_log(LOG_PATH)

    print("parsed", len(att_df), "ATT samples,", len(baro_df), "BARO samples,", len(gps_df), "GPS samples")
    print()

    metrics = compute_metrics(att_df, baro_df)
    print("=== Flight Metrics ===")
    for k, v in metrics.items():
        print(f"{k}: {v}")

    plot_full_flight(att_df, baro_df, out_path="output/full_flight_plot.png")
    print("\nsaved plot to output/full_flight_plot.png")


if __name__ == "__main__":
    main()
