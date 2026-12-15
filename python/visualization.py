"""Render portfolio charts from the exported MySQL results."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd

from data_import import OUT, ROOT

CHARTS = ROOT / "reports" / "charts"
COLORS = ["#235789", "#007f79", "#b75623", "#7a5094"]
BINS = ["0", ">0–<3", "3–<10", "10–<30", "30–<60", "60+"]


def read(name):
    return pd.read_csv(OUT / f"{name}.csv")


def save(fig, ax, name, title, xlabel, ylabel):
    ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.18)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(CHARTS / f"{name}.png", dpi=170)
    plt.close(fig)


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    users = read("user_distribution")
    videos = read("videos")
    buckets = read("watch_buckets")
    headline = read("overview").iloc[0]
    labels = ["Like", "Comment", "Follow", "Forward"]
    fields = ["likes", "comments", "follows", "forwards"]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(users.exposures, users.users, color=COLORS[0])
    ax.set_yscale("log")
    save(fig, ax, "user_distribution", "Random exposures per user",
         "Exposure records per user", "Users (log scale)")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(videos.watch_s, bins=55, color=COLORS[1])
    save(fig, ax, "video_watch", "Distribution of mean watch time",
         "Mean watch time per exposure (s)", "Videos")

    fig, ax = plt.subplots(figsize=(9, 5))
    for field, label, color in zip(fields, labels, COLORS):
        ax.plot(buckets.watch_bin, buckets[field] / buckets.n,
                marker="o", color=color, label=label)
    ax.set_xticks(buckets.watch_bin, [f"{BINS[i]}\nn={n:,}"
                                    for i, n in zip(buckets.watch_bin, buckets.n)])
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    ax.legend(frameon=False)
    save(fig, ax, "watch_actions", "Interaction rates by watch-time band",
         "Watch time (s) and exposure count", "Share of exposures")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    rates = headline[fields].astype(float) / headline.n
    bars = ax.bar(labels, rates, color=COLORS)
    ax.bar_label(bars, labels=[f"{rate:.3%}" for rate in rates], padding=4)
    ax.set_ylim(0, max(rates.max() * 1.18, 0.001))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    save(fig, ax, "action_rates", "Action rates across random exposures",
         "Logged action", "Share of exposures")

    cohort = videos[videos.n >= 100]
    if cohort.empty:
        raise ValueError("The quadrant chart requires videos with at least 100 exposures.")
    fig, ax = plt.subplots(figsize=(9, 5.3))
    for (group, rows), color in zip(cohort.groupby("quadrant", sort=True), COLORS):
        ax.scatter(rows.watch_s, rows.action_rate, s=10, alpha=.45, color=color,
                   label=f"{group} ({len(rows):,})")
    ax.axvline(cohort.median_watch_s.iloc[0], color="#596579", linestyle="--")
    ax.axhline(cohort.median_action_rate.iloc[0], color="#596579", linestyle="--")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False, fontsize=8)
    save(fig, ax, "quadrants", "Video performance on two engagement measures",
         "Mean watch time per exposure (s)", "Any-action rate")


if __name__ == "__main__":
    main()
