import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

CSV_FILE = Path(Path(__file__).parent.parent, "data", "twitch_stats.csv")
PLOTS_DIR = Path(Path(__file__).parent.parent, "data", "plots")
TOP_N = 10  # default top N categories to plot


def filter_top_categories(df: pd.DataFrame, date, top_n: int = TOP_N) -> pd.DataFrame:
    """Return only top N categories by total viewers for the day."""
    daily = df[df["date"] == date]
    top_categories = (
        daily.groupby("category_name")["viewers"].sum().sort_values(ascending=False).head(top_n).index.tolist()
    )

    return daily[daily["category_name"].isin(top_categories)]


def plot_daily_hourly(df: pd.DataFrame, date: datetime.date, outdir: Path) -> None:
    """Generate hourly trend plot for a given date."""
    daily = filter_top_categories(df, date)

    plt.figure(figsize=(14, 7))
    sns.lineplot(data=daily, x="hour", y="viewers", hue="category_name", marker="o")
    plt.title(f"Twitch Category Trends for {date} (Hourly) - Top {TOP_N}")
    plt.xlabel("Hour")
    plt.ylabel("Average Viewers")
    plt.legend(title="Category", bbox_to_anchor=(1.05, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(Path(outdir, "hourly_trends.png"))
    plt.close()


def plot_daily_3hour(df: pd.DataFrame, date: datetime.date, outdir: Path) -> None:
    """Generate 3-hour bucket trend plot for a given date."""
    daily = filter_top_categories(df, date)
    grouped = daily.groupby(["slot", "category_name"], as_index=False).agg({"viewers": "mean"})

    plt.figure(figsize=(14, 7))
    sns.lineplot(data=grouped, x="slot", y="viewers", hue="category_name", marker="o")
    plt.title(f"Twitch Category Trends for {date} (3-hour buckets) - Top {TOP_N}")
    plt.xlabel("3-hour Time Slot")
    plt.ylabel("Average Viewers")
    plt.legend(title="Category", bbox_to_anchor=(1.05, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig(Path(outdir, "3hour_trends.png"))
    plt.close()


if __name__ == "__main__":
    df = pd.read_csv(CSV_FILE)
    df["date"] = pd.to_datetime(df["date"]).dt.date

    # Use yesterday's data
    today = datetime.date.today()
    target_date = today - datetime.timedelta(days=1)

    if target_date in df["date"].unique():
        outdir = Path(PLOTS_DIR, str(target_date))
        outdir.mkdir(parents=True, exist_ok=True)

        plot_daily_hourly(df, target_date, outdir)
        plot_daily_3hour(df, target_date, outdir)

        print(f"Plots saved in {outdir}")
    else:
        print(f"No data available for {target_date}")
