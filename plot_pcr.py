import os
import sqlite3
from datetime import timedelta

import pandas as pd
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates


def main():

    # ---------------------------------------------------
    # Database
    # ---------------------------------------------------

    script_dir = os.path.dirname(os.path.abspath(__file__))
    db_file = os.path.join(script_dir, "pcr_database.db")

    if not os.path.exists(db_file):
        print("Database not found:")
        print(db_file)
        return

    conn = sqlite3.connect(db_file)

    query = """
    SELECT
        log_time,
        spot_price,
        pcr
    FROM nifty_log
    ORDER BY log_time;
    """

    df = pd.read_sql_query(query, conn)

    conn.close()

    if df.empty:
        print("Database contains no data.")
        return

    df["log_time"] = pd.to_datetime(df["log_time"])

    # ---------------------------------------------------
    # Figure
    # ---------------------------------------------------

    plt.style.use("dark_background")

    fig, ax1 = plt.subplots(figsize=(14, 7))

    ax2 = ax1.twinx()

    fig.patch.set_facecolor("#111111")
    ax1.set_facecolor("#111111")

    # ---------------------------------------------------
    # Plot Spot
    # ---------------------------------------------------

    spot_line, = ax1.plot(
        df["log_time"],
        df["spot_price"],
        color="deepskyblue",
        linewidth=2.5,
        marker="o",
        markersize=9,
        label="NIFTY Spot",
        zorder=5
    )

    # ---------------------------------------------------
    # Plot PCR
    # ---------------------------------------------------

    pcr_line, = ax2.plot(
        df["log_time"],
        df["pcr"],
        color="orange",
        linewidth=2.5,
        marker="o",
        markersize=9,
        label="PCR",
        zorder=5
    )

    # ---------------------------------------------------
    # Grid
    # ---------------------------------------------------

    ax1.grid(True, linestyle="--", alpha=0.3)

    # ---------------------------------------------------
    # Labels
    # ---------------------------------------------------

    ax1.set_title(
        "NIFTY Spot vs PCR Dashboard",
        fontsize=18,
        fontweight="bold"
    )

    ax1.set_xlabel("Time")

    ax1.set_ylabel(
        "Spot Price",
        color="deepskyblue"
    )

    ax2.set_ylabel(
        "PCR",
        color="orange"
    )

    ax1.tick_params(axis="y", colors="deepskyblue")
    ax2.tick_params(axis="y", colors="orange")

    # ---------------------------------------------------
    # Time Axis
    # ---------------------------------------------------

    ax1.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M:%S")
    )

    fig.autofmt_xdate()

    # ---------------------------------------------------
    # Scaling
    # ---------------------------------------------------

    if len(df) == 1:

        t = df["log_time"].iloc[0]
        spot = df["spot_price"].iloc[0]
        pcr = df["pcr"].iloc[0]

        ax1.set_xlim(
            t - timedelta(minutes=5),
            t + timedelta(minutes=5)
        )

        ax1.set_ylim(
            spot - 100,
            spot + 100
        )

        ax2.set_ylim(
            pcr - 0.20,
            pcr + 0.20
        )

    else:

        ax1.margins(x=0.02, y=0.05)
        ax2.margins(y=0.05)

    # ---------------------------------------------------
    # Legend
    # ---------------------------------------------------

    ax1.legend(
        [spot_line, pcr_line],
        ["NIFTY Spot", "PCR"],
        loc="upper left"
    )

    # ---------------------------------------------------
    # Footer
    # ---------------------------------------------------

    latest = df.iloc[-1]

    plt.figtext(
        0.99,
        0.02,
        f"Latest Spot : {latest.spot_price:.2f}     Latest PCR : {latest.pcr:.3f}",
        ha="right",
        fontsize=10
    )

    plt.tight_layout()

    plt.show()


if __name__ == "__main__":
    main()