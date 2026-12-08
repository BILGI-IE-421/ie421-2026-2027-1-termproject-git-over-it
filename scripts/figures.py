"""Generate all six IE421 refugee project visualizations from verified processed data."""
import os
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
import requests
import plotly.graph_objects as go

BASE = Path(os.environ.get("IE421_BASE") or Path(__file__).resolve().parents[1]).expanduser().resolve()
PROCESSED = BASE / "data" / "processed"
VISUALS = BASE / "visuals"
EXPECTED = set("""unhcr_clean.csv worldbank_population_clean.csv worldbank_gdp_clean.csv idmc_clean.csv unhcr_world_bank_origin_host_year.csv unhcr_idmc_origin_year.csv unhcr_world_bank_host_year.csv unmatched_origin_report.csv unmatched_host_report.csv unhcr_missing_by_year.csv idmc_coverage_by_year.csv""".split())


EARTH_MIGRATION_PALETTE = ["#000000", "#332288", "#DDCC77", "#D55E00", "#882255", "#88CCEE", "#999933", "#CC6677", "#0072B2", "#AA4499"]
COUNTRY_COLORS = {"AFG": "#332288", "SYR": "#B85C38", "IRQ": "#44AA99", "SOM": "#882255", "SDN": "#DDCC77", "PAK": "#88CCEE", "IRN": "#999933", "TUR": "#CC6677", "JOR": "#0072B2"}


def configure_static_fonts():
    font_dir = Path(matplotlib.get_cachedir()) / "ie421-fonts"
    font_dir.mkdir(parents=True, exist_ok=True)
    sources = {
        "Anton-Regular.ttf": "anton/Anton-Regular.ttf",
        "Arimo.ttf": "arimo/Arimo%5Bwght%5D.ttf",
    }
    for filename, source in sources.items():
        font_path = font_dir / filename
        if not font_path.is_file():
            url = f"https://raw.githubusercontent.com/google/fonts/main/ofl/{source}"
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            font_path.write_bytes(response.content)
        font_manager.fontManager.addfont(font_path)
    plt.rcParams["font.family"] = "Arimo"


def verify_processed():
    manifest_path = PROCESSED / "preprocessing_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing {manifest_path}. Run download_data.py and preprocess.py first.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "complete" or manifest.get("errors"):
        raise ValueError("Run preprocessing successfully first.")
    raw_manifest = BASE / "data" / "raw" / "download_manifest.json"
    if hashlib.sha256(raw_manifest.read_bytes()).hexdigest() != manifest.get("download_manifest_sha256"):
        raise ValueError("Download manifest changed. Run preprocessing again.")
    entries = manifest["files"]
    if len(entries) != len(EXPECTED) or {e["filename"] for e in entries} != EXPECTED:
        raise ValueError("Unexpected processed file inventory.")
    for entry in entries:
        path = PROCESSED / entry["filename"]
        if not path.is_file() or path.stat().st_size != entry["size_bytes"] or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Integrity check failed: {path}")
    print("All 11 processed CSV files verified.")


def print_table(table):
    print(table.to_string() if hasattr(table, "to_string") else table)


def create_heatmap():
    # Figure 3: Top 5 Refugee-Hosting Countries (2008–2016)



    # 1. Define project paths



    # 2. Load the updated host-year dataset

    df = pd.read_csv(
        PROCESSED / "unhcr_world_bank_host_year.csv"
    )

    df = df.loc[df["year"].between(2008, 2016)].copy()

    # 3. Select identified host countries

    host_year = df.loc[df["host_iso3"].notna()].copy()

    # Ensure one observation per host country and year

    assert not host_year.duplicated(
        ["host_iso3", "year"]
    ).any(), "Duplicate host-year observations found."

    # 4. Rank host countries by average annual refugee stock

    host_ranking = (
        host_year.groupby("host_iso3")
        .agg(
            average_annual_refugees=(
                "reported_refugee_count", "mean"
            ),
            years_available=(
                "reported_refugee_count", "count"
            )
        )
        .sort_values(
            "average_annual_refugees",
            ascending=False
        )
    )

    top5_hosts = host_ranking.head(5).index.tolist()

    assert len(top5_hosts) == 5, "Fewer than five hosts found."

    # Consistent country labels

    country_labels = {
        "PAK": "Pakistan",
        "IRN": "Iran",
        "TUR": "Türkiye",
        "JOR": "Jordan",
        "SYR": "Syria"
    }

    # Fallback labels for any other selected country

    fallback_labels = (
        host_year.drop_duplicates("host_iso3")
        .set_index("host_iso3")["host_country"]
        .to_dict()
    )

    country_labels = {
        **fallback_labels,
        **country_labels
    }

    print("========== TOP 5 HOST COUNTRIES ==========")

    ranking_display = host_ranking.head(5).copy()

    ranking_display.insert(
        0,
        "country",
        ranking_display.index.map(country_labels)
    )

    print_table(ranking_display)

    # 5. Select the top five countries

    selected = host_year.loc[
        host_year["host_iso3"].isin(top5_hosts)
    ].copy()

    # 6. Prepare annual heatmap values in millions

    heatmap_data = (
        selected.pivot(
            index="host_iso3",
            columns="year",
            values="reported_refugee_count"
        )
        .reindex(
            index=top5_hosts,
            columns=range(2008, 2017)
        )
        / 1_000_000
    )

    heatmap_data = heatmap_data.rename(
        index=country_labels
    )

    print("\n========== ANNUAL REFUGEE POPULATION (MILLIONS) ==========")

    print_table(heatmap_data.round(3))

    # 7. Check data coverage

    coverage = (
        selected.groupby("host_iso3")
        .agg(
            annual_rows=("year", "size"),
            available_annual_totals=(
                "reported_refugee_count", "count"
            ),
            years_with_missing_refugee_counts=(
                "missing_refugee_count_rows",
                lambda x: x.gt(0).sum()
            )
        )
        .reindex(top5_hosts)
        .rename(index=country_labels)
    )

    print("\n========== DATA COVERAGE ==========")

    print_table(coverage)

    print("Expected observations:", 45)
    print("Available observations:", heatmap_data.notna().sum().sum())
    print("Missing observations:", heatmap_data.isna().sum().sum())

    # 8. Define a terracotta sequential palette
    # Light values = low refugee population
    # Dark values = high refugee population

    terracotta_cmap = LinearSegmentedColormap.from_list(
        "custom_terracotta",
        [
            "#F6E7DF",  # very light warm beige
            "#E9C3B0",  # soft clay
            "#D79273",  # muted terracotta
            "#B85C38",  # strong terracotta
            "#7A2E1B"   # dark earth
        ]
    )

    # Missing values are displayed in grey
    terracotta_cmap.set_bad("#E5E5E5")

    # 9. Create the heatmap

    fig, ax = plt.subplots(figsize=(12, 5))

    heatmap = sns.heatmap(
        heatmap_data,
        cmap=terracotta_cmap,
        annot=True,
        fmt=".2f",
        linewidths=0.5,
        linecolor="white",
        mask=heatmap_data.isna(),
        cbar_kws={
            "label": "Reported Refugee Population (Millions)"
        },
        ax=ax
    )

    ax.set_facecolor("#E5E5E5")

    # 10. Adjust annotation colors

    norm = heatmap.collections[0].norm

    for label in heatmap.texts:

        x, y = label.get_position()

        value = heatmap_data.iloc[
            int(y - 0.5),
            int(x - 0.5)
        ]

        rgba = terracotta_cmap(norm(value))

        luminance = (
            0.2126 * rgba[0]
            + 0.7152 * rgba[1]
            + 0.0722 * rgba[2]
        )

        label.set_color(
            "white" if luminance < 0.45 else "#21152F"
        )

        label.set_fontsize(10)

    # Explicitly label unavailable observations

    for i in range(heatmap_data.shape[0]):
        for j in range(heatmap_data.shape[1]):

            if pd.isna(heatmap_data.iloc[i, j]):

                ax.text(
                    j + 0.5,
                    i + 0.5,
                    "N/A",
                    ha="center",
                    va="center",
                    fontsize=10,
                    color="dimgray"
                )

    # 11. Add title and axis labels

    ax.set_xlabel("Year", fontsize=11)
    ax.set_ylabel("Host Country", fontsize=11)

    ax.set_xticklabels(
        ax.get_xticklabels(),
        rotation=0
    )

    ax.set_yticklabels(
        ax.get_yticklabels(),
        rotation=0
    )

    # 12. Add source and methodology note

    fig.text(
        0.5,
        0.015,
        "Source: UNHCR. Top five identified hosts ranked by mean annual "
        "reported refugee stock, 2008–2016.\n"
        "Cells show annual reported totals. Missing counts in 2016 "
        "may result in underestimated totals.",
        ha="center",
        fontsize=9,
        color="dimgray"
    )

    plt.tight_layout(rect=[0, 0.10, 1, 1])

    # 13. Save and display the figure

    output_path = VISUALS / "figure3_heatmap.png"

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nFigure saved successfully:")
    print(output_path)


def create_boxplot():
    df = pd.read_csv(PROCESSED / "unhcr_world_bank_origin_host_year.csv")

    print("\nDataset loaded successfully!")
    print("Original dataset shape:", df.shape)

    # ============================================================
    # 3. FILTER YEARS
    # ============================================================

    df = df[df["year"].between(2008, 2016)].copy()

    # ============================================================
    # 4. AGGREGATE BY HOST COUNTRY AND YEAR
    # ============================================================

    host_year = (
        df.groupby(["host_iso3", "year"])
        .agg(
            host_country=("host_country", "first"),
            refugee_count=(
                "reported_refugee_count",
                lambda x: x.sum(min_count=1)
            ),
            population=("total_population", "first"),
            missing_rows=(
                "missing_refugee_count_rows", "sum"
            ),
            total_rows=("reported_refugee_count", "size"),
            valid_rows=("reported_refugee_count", "count")
        )
        .reset_index()
    )


    # ============================================================
    # 5. KEEP AVAILABLE ANNUAL OBSERVATIONS
    # ============================================================

    host_year = host_year[
        host_year["population"].gt(0)
        & host_year["refugee_count"].notna()
    ].copy()


    # ============================================================
    # 6. CALCULATE REFUGEES PER 1,000 RESIDENTS
    # ============================================================

    host_year["refugees_per_1000"] = (
        host_year["refugee_count"]
        / host_year["population"]
        * 1000
    )

    host_year = host_year[
        np.isfinite(host_year["refugees_per_1000"])
        & (host_year["refugees_per_1000"] >= 0)
    ].copy()

    # ============================================================
    # 7. SELECT TOP 5 HOST COUNTRIES
    # ============================================================

    host_ranking = (
        host_year.groupby("host_iso3")["refugee_count"]
        .mean()
        .dropna()
        .sort_values(ascending=False)
    )

    top5_hosts = host_ranking.head(5).index.tolist()

    box_data = host_year[
        host_year["host_iso3"].isin(top5_hosts)
    ].copy()

    # Country labels

    country_names = (
        box_data.groupby("host_iso3")["host_country"]
        .first()
        .to_dict()
    )

    country_names.update({
        "IRN": "Iran",
        "SYR": "Syria",
        "TUR": "Türkiye",
        "PAK": "Pakistan",
        "JOR": "Jordan"
    })
    box_data["host_label"] = box_data["host_iso3"].map(
        country_names
    )
    # Order countries by median refugee burden

    country_order = (
        box_data.groupby("host_label")["refugees_per_1000"]
        .median()
        .sort_values()
        .index.tolist()
    )

    # ============================================================
    # 8. DATA VALIDATION
    # ============================================================

    print("\n========== SELECTED TOP 5 HOST COUNTRIES ==========")

    print(
        host_ranking.head(5)
    )

    print("\n========== OBSERVATIONS PER COUNTRY ==========")

    print(
        box_data.groupby("host_label")["year"].nunique()
    )

    print("\n========== SUMMARY STATISTICS ==========")

    print(
        box_data.groupby("host_label")["refugees_per_1000"]
        .agg(["count", "min", "median", "max"])
    )

    print("\nTotal plotted observations:", len(box_data))

    print("\n========== MISSING DATA CHECK ==========")

    print(
        box_data.groupby("host_label")["missing_rows"]
        .sum()
        .to_string()
    )

    assert box_data["host_iso3"].nunique() == 5
    assert (box_data.groupby("host_iso3")["year"].nunique() == 9).all()

    # ============================================================
    # 9. CREATE HORIZONTAL BOXPLOT
    # ============================================================

    sns.set_theme(style="whitegrid", font="Arimo")

    extra_codes = sorted(set(box_data["host_iso3"]) - set(COUNTRY_COLORS))
    if extra_codes:
        raise ValueError(f"Define shared country colors for: {extra_codes}")

    fig, ax = plt.subplots(figsize=(18, 6))

    sns.boxplot(
        data=box_data,
        x="refugees_per_1000",
        y="host_label",
        order=country_order,
        hue="host_label",
        hue_order=country_order,
        dodge=False,
        width=0.48,
        showfliers=False,
        whis=1.5,
        linewidth=1.5,
        palette={country_names[code]: COUNTRY_COLORS[code]
                 for code in box_data["host_iso3"].unique()},
        saturation=1,

        medianprops={
            "color": "#222222",
            "linewidth": 2.5
        },

        whiskerprops={
            "linewidth": 1.5
        },

        capprops={
            "linewidth": 1.5
        },

        ax=ax
    )

    # Remove redundant legend

    if ax.get_legend() is not None:
        ax.get_legend().remove()

    # ============================================================
    # 10. DISPLAY INDIVIDUAL ANNUAL OBSERVATIONS
    # ============================================================

    np.random.seed(421)

    sns.stripplot(
        data=box_data,
        x="refugees_per_1000",
        y="host_label",
        order=country_order,
        color="#222222",
        size=5.5,
        alpha=0.80,
        jitter=0.07,
        edgecolor="white",
        linewidth=0.5,
        zorder=5,
        ax=ax
    )

    # ============================================================
    # 11. DISPLAY MEDIAN VALUES
    # ============================================================

    medians = (
        box_data.groupby("host_label")["refugees_per_1000"]
        .median()
    )

    for i, country in enumerate(country_order):

        median_value = medians[country]

        ax.annotate(
            f"{median_value:.1f}",
            xy=(median_value, i - 0.24),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
            color="#222222"
        )

    # ============================================================
    # 12. TITLES AND STYLING
    # ============================================================

    ax.set_xlabel(
        "Reported Refugees per 1,000 Residents",
        fontsize=13,
        labelpad=15
    )

    ax.set_ylabel(
        "",
        fontsize=13
    )

    # Linear scale

    max_value = box_data["refugees_per_1000"].max()

    ax.set_xlim(
        0,
        max_value * 1.12
    )

    # Additional vertical space

    ax.set_ylim(
        len(country_order) - 0.5,
        -0.65
    )

    # Grid settings

    ax.grid(
        axis="x",
        linestyle="--",
        linewidth=0.7,
        alpha=0.25
    )

    ax.grid(
        axis="y",
        visible=False
    )

    ax.set_axisbelow(True)

    # Tick settings

    ax.tick_params(
        axis="x",
        labelsize=11
    )

    ax.tick_params(
        axis="y",
        labelsize=12,
        length=0,
        pad=12
    )

    for label in ax.get_yticklabels():
        label.set_fontweight("bold")

    sns.despine(
        left=True,
        right=True,
        top=True
    )

    # ============================================================
    # 13. SOURCE AND METHODOLOGICAL NOTE
    # ============================================================

    fig.text(
        0.5,
        0.025,
        "Source: UNHCR and World Bank | 2008–2016.\n"
        "Top five host countries selected by mean annual reported refugee stock "
        "and ordered by median refugee-hosting burden.\n"
        "Boxes represent the interquartile range; whiskers extend to observations "
        "within 1.5 × IQR. Dots represent annual observations.\n"
        "Partially missing refugee counts may underestimate hosting burden.",
        ha="center",
        fontsize=9,
        color="#666666"
    )

    fig.tight_layout(
        rect=[0.02, 0.17, 0.98, 0.98]
    )

    # ============================================================
    # 14. SAVE AND DISPLAY
    # ============================================================

    output_file = VISUALS / "figure4_boxplot.png"

    fig.savefig(
        output_file,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nFigure saved successfully:", output_file)


def create_grouped_bar_chart():
    df = pd.read_csv(PROCESSED / "unhcr_clean.csv")

    print("Dataset shape:", df.shape)
    print("Data loaded successfully!")

    # =====================================
    # 2. FILTER YEARS
    # =====================================

    df = df[df["year"].between(2008, 2016)].copy()

    # =====================================
    # 3. CALCULATE ANNUAL REFUGEE TOTALS
    # =====================================

    origin_year = (
        df.groupby(["origin_country", "year"])["refugee_count"]
        .sum(min_count=1)
        .reset_index(name="refugee_total")
    )

    # =====================================
    # 4. RANK COUNTRIES
    # =====================================

    origin_ranking = (
        origin_year.groupby("origin_country")
        .agg(
            average_refugees=("refugee_total", "mean"),
            years_available=("refugee_total", "count")
        )
        .sort_values("average_refugees", ascending=False)
    )

    # Select Top 5
    top5_origins = origin_ranking.head(5).index.tolist()

    print("\nTOP 5 REFUGEE-ORIGIN COUNTRIES")
    print_table(origin_ranking.head(5))

    # =====================================
    # 5. PREPARE DATA IN MILLIONS
    # =====================================

    bar_data = (
        origin_year[
            origin_year["origin_country"].isin(top5_origins)
        ]
        .pivot(
            index="year",
            columns="origin_country",
            values="refugee_total"
        )
        .reindex(
            index=range(2008, 2017),
            columns=top5_origins
        )
        / 1_000_000
    )

    # =====================================
    # 6. IDENTIFY SYRIA
    # =====================================

    syria = next(
        (c for c in top5_origins if "syr" in c.lower()),
        None
    )

    if syria is None:
        raise ValueError("Syria not found in Top 5.")

    other_countries = [
        c for c in top5_origins if c != syria
    ]

    print("\nSyria:", syria)
    print("Other countries:", other_countries)

    # =====================================
    # 7. IDENTIFY SYRIA'S SMALL YEARS
    # =====================================

    syria_values = bar_data[syria]

    # Threshold: 50,000 refugees
    # Data is expressed in millions
    threshold = 0.05

    small_syria_years = syria_values[
        syria_values.notna() & (syria_values < threshold)
    ].index

    visible_syria_years = syria_values[
        syria_values.notna() & (syria_values >= threshold)
    ].index

    print("\nSyria's values omitted from the chart:")
    print_table(origin_year.loc[(origin_year["origin_country"] == syria) & origin_year["year"].isin(small_syria_years), ["year", "refugee_total"]].sort_values("year"))

    print("\nSyria's years shown in main chart:")
    print(visible_syria_years.tolist())

    # =====================================
    # 8. COLORBLIND-FRIENDLY COLORS
    # =====================================

    # Resolve country names to the same ISO3 keys used by the other charts.
    origin_codes = df[["origin_country", "origin_iso3"]].dropna().drop_duplicates()
    colors = {}
    for country in top5_origins:
        codes = origin_codes.loc[origin_codes["origin_country"] == country, "origin_iso3"].unique()
        if len(codes) != 1 or codes[0] not in COUNTRY_COLORS:
            raise ValueError(f"Define a shared country color for {country}: {codes.tolist()}")
        colors[country] = COUNTRY_COLORS[codes[0]]

    # =====================================
    # 9. CREATE FIGURE
    # =====================================

    fig, ax1 = plt.subplots(figsize=(16, 7))

    years = bar_data.index.to_numpy()
    x = np.arange(len(years))


    # =====================================
    # LEFT: MAIN COUNTRY COMPARISON
    # =====================================

    width = 0.16

    # Plot all five countries with equal spacing
    for i, country in enumerate(top5_origins):

        positions = x + (i - 2) * width

        # Syria: exclude only small values
        if country == syria:
            values = syria_values.copy()
            values.loc[small_syria_years] = np.nan
        else:
            values = bar_data[country]

        ax1.bar(
            positions,
            values.to_numpy(),
            width=width,
            color=colors[country],
            label=country,
            edgecolor="white"
        )

    ax1.set_xlabel("Year")
    ax1.set_ylabel("Refugee Population (Millions)")

    ax1.set_xticks(x)
    ax1.set_xticklabels(years)

    ax1.set_ylim(bottom=0)

    ax1.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=len(top5_origins),
        frameon=False
    )
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax1.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    ax1.set_axisbelow(True)


    # =====================================
    # 10. FINAL LAYOUT
    # =====================================

    fig.text(0.5, 0.015, "Source: UNHCR. Countries ranked by mean annual reported refugee stock, 2008–2016.\nSyria values below 50,000 are omitted for readability and discussed in the accompanying text. Missing counts may understate reported totals.", ha="center", fontsize=9, color="dimgray")
    plt.tight_layout(rect=[0, 0.08, 1, 1])
    output_path = VISUALS / "figure1_bar_chart.png"
    fig.savefig(output_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Figure saved successfully:", output_path)
    return output_path


def create_conflict_line_chart():
    #Overall Conflict-Induced Internal Displacement Across the Top 5 Refugee-Origin Countries, trend grafiği




    # ==========================================
    # 1. FILE PATHS AND DATA LOADING
    # ==========================================



    unhcr = pd.read_csv(
        PROCESSED / "unhcr_clean.csv"
    )

    idmc = pd.read_csv(
        PROCESSED / "idmc_clean.csv"
    )

    YEARS = list(range(2008, 2017))

    unhcr = unhcr[
        unhcr["year"].isin(YEARS)
    ].copy()

    idmc = idmc[
        idmc["year"].isin(YEARS)
    ].copy()

    # ==========================================
    # 2. SELECT TOP 5 REFUGEE-ORIGIN COUNTRIES
    # ==========================================

    identified = unhcr[
        unhcr["origin_iso3"].notna()
    ].copy()

    origin_year = (
        identified.groupby(
            ["origin_iso3", "year"],
            as_index=False
        )
        .agg(
            reported_refugees=(
                "refugee_count",
                lambda x: x.sum(min_count=1)
            )
        )
    )

    origin_ranking = (
        origin_year.groupby("origin_iso3")["reported_refugees"]
        .mean()
        .dropna()
        .sort_values(ascending=False)
    )

    top5_origins = origin_ranking.head(5).index.tolist()

    assert len(top5_origins) == 5

    country_names = (
        identified.groupby("origin_iso3")["origin_country"]
        .first()
    )

    ranking_table = (
        origin_ranking.head(5)
        .rename("average_annual_refugees")
        .reset_index()
    )

    ranking_table["origin_country"] = (
        ranking_table["origin_iso3"].map(country_names)
    )

    print("========== TOP 5 REFUGEE-ORIGIN COUNTRIES ==========")

    print_table(
        ranking_table[
            [
                "origin_country",
                "origin_iso3",
                "average_annual_refugees"
            ]
        ]
    )

    # ==========================================
    # 3. PREPARE COMPLETE COUNTRY-YEAR GRID
    # ==========================================

    # Preserve all 5 countries and all 9 years

    country_year_grid = pd.MultiIndex.from_product(
        [top5_origins, YEARS],
        names=["origin_iso3", "year"]
    ).to_frame(index=False)

    plot_data = country_year_grid.merge(
        idmc[
            [
                "country_code",
                "year",
                "conflict_stock_people"
            ]
        ],
        left_on=["origin_iso3", "year"],
        right_on=["country_code", "year"],
        how="left",
        validate="one_to_one"
    )

    plot_data["origin_country"] = (
        plot_data["origin_iso3"].map(country_names)
    )

    # ==========================================
    # 4. CALCULATE ANNUAL REPORTED TOTALS
    # ==========================================

    overall_displacement = (
        plot_data.groupby("year", as_index=False)
        .agg(
            total_conflict_displacement=(
                "conflict_stock_people",
                lambda x: x.sum(min_count=1)
            ),
            countries_with_data=(
                "conflict_stock_people",
                "count"
            ),
            expected_countries=(
                "origin_iso3",
                "size"
            )
        )
        .sort_values("year")
    )

    overall_displacement["countries_missing_data"] = (
        overall_displacement["expected_countries"]
        - overall_displacement["countries_with_data"]
    )

    # ==========================================
    # 5. DATA COVERAGE CHECK
    # ==========================================

    print("\n========== ANNUAL DISPLACEMENT TOTALS ==========")

    print_table(overall_displacement)

    print("\n========== COUNTRY-YEAR COVERAGE ==========")

    coverage_table = plot_data.pivot(
        index="origin_country",
        columns="year",
        values="conflict_stock_people"
    )

    print_table(coverage_table)

    print("Expected country-year observations:", len(plot_data))

    print(
        "Available conflict stock observations:",
        plot_data["conflict_stock_people"].notna().sum()
    )

    print(
        "Missing conflict stock observations:",
        plot_data["conflict_stock_people"].isna().sum()
    )

    # ==========================================
    # 6. CREATE FIGURE
    # ==========================================

    fig, ax = plt.subplots(figsize=(12, 7))

    # Matplotlib preserves gaps for fully missing years
    ax.plot(
        overall_displacement["year"],
        overall_displacement["total_conflict_displacement"],
        color="#332288",
        marker="o",
        linewidth=2.8,
        markersize=8
    )

    # ==========================================
    # 7. ADD VALUE LABELS
    # ==========================================

    label_offsets = {
        2008: (0, 12),
        2009: (0, 12),
        2010: (0, 12),
        2011: (0, 12),
        2012: (35, -3),
        2013: (35, -13),
        2014: (0, 12),
        2015: (0, 12),
        2016: (0, 12)
    }

    for _, row in overall_displacement.iterrows():

        value = row["total_conflict_displacement"]

        if pd.isna(value):
            continue

        offset = label_offsets[int(row["year"])]

        ax.annotate(
            f"{value:,.0f}",
            (row["year"], value),
            textcoords="offset points",
            xytext=offset,
            ha="center",
            fontsize=9
        )

    # ==========================================
    # 8. TITLES AND AXIS SETTINGS
    # ==========================================

    ax.set_xlabel(
        "Year",
        fontsize=12,
        labelpad=10
    )

    ax.set_ylabel(
        "Reported Internally Displaced People (Millions)",
        fontsize=11,
        labelpad=10
    )

    ax.set_xticks(YEARS)
    ax.set_ylim(bottom=0)
    ax.margins(y=0.12)

    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda x, pos: f"{x / 1_000_000:g}M"
        )
    )

    # ==========================================
    # 9. GRID AND STYLING
    # ==========================================

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    ax.grid(axis="x", visible=False)

    sns.despine()

    ax.tick_params(labelsize=10)

    # ==========================================
    # 10. SOURCE AND METHODOLOGICAL NOTE
    # ==========================================

    fig.text(
        0.5,
        0.015,
        "Source: IDMC and UNHCR. Top five identified origins "
        "by mean annual reported refugee stock, 2008–2016.\n"
        "Annual totals sum available conflict displacement stocks; "
        "missing country-year values are not treated as zero.",
        ha="center",
        fontsize=9,
        color="gray"
    )

    fig.tight_layout(rect=[0, 0.08, 1, 1])

    # ==========================================
    # 11. SAVE AND DISPLAY FIGURE
    # ==========================================

    output = (
        VISUALS / "figure2_overall_conflict_displacement.png"
    )

    fig.savefig(
        output,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\nFigure saved successfully:")
    print(output)


def create_interactive_bubble_chart():
    df = pd.read_csv(
        PROCESSED / "unhcr_world_bank_host_year.csv"
    )

    df = df.loc[df["year"].between(2008, 2016)].copy()

    host_year = df.loc[df["host_iso3"].notna()].copy()

    assert not host_year.duplicated(
        ["host_iso3", "year"]
    ).any(), "Duplicate host-year observations found."


    # ============================================================
    # 3. Select top five refugee-hosting countries
    # ============================================================

    host_ranking = (
        host_year.groupby("host_iso3")
        .agg(
            average_annual_refugees=(
                "reported_refugee_count", "mean"
            ),
            years_available=(
                "reported_refugee_count", "count"
            )
        )
        .sort_values(
            "average_annual_refugees",
            ascending=False
        )
    )

    top5_hosts = host_ranking.head(5).index.tolist()

    expected_hosts = {"IRN", "JOR", "PAK", "SYR", "TUR"}

    assert set(top5_hosts) == expected_hosts, (
        "Top five countries differ from previous figures."
    )

    country_labels = {
        "IRN": "Iran",
        "JOR": "Jordan",
        "PAK": "Pakistan",
        "SYR": "Syria",
        "TUR": "Türkiye"
    }

    # Shared country colors across all categorical charts.
    country_colors = {code: COUNTRY_COLORS[code] for code in expected_hosts}

    country_order = [
        "IRN", "JOR", "PAK", "SYR", "TUR"
    ]

    print("========== TOP 5 HOST COUNTRIES ==========")

    ranking_display = host_ranking.head(5).copy()

    ranking_display.insert(
        0,
        "country",
        ranking_display.index.map(country_labels)
    )

    print_table(ranking_display)


    # ============================================================
    # 4. Prepare bubble chart data
    # ============================================================

    selected = host_year.loc[
        host_year["host_iso3"].isin(top5_hosts)
    ].copy()

    selected["host_label"] = (
        selected["host_iso3"].map(country_labels)
    )

    selected["refugees_per_1000"] = (
        selected["reported_refugees_per_1000_residents"]
    )

    # Keep only valid observations

    valid = (
        np.isfinite(selected["gdp_per_capita_ppp"])
        & np.isfinite(selected["total_population"])
        & np.isfinite(selected["refugees_per_1000"])
        & np.isfinite(selected["reported_refugee_count"])
        & selected["gdp_per_capita_ppp"].gt(0)
        & selected["total_population"].gt(0)
        & selected["refugees_per_1000"].ge(0)
        & selected["reported_refugee_count"].ge(0)
    )

    plot_data = selected.loc[valid].copy()

    plot_data = plot_data.sort_values(
        ["host_iso3", "year"]
    )

    assert not plot_data.empty, "No valid observations."

    assert set(plot_data["host_iso3"]) == expected_hosts, (
        "At least one selected country has no valid data."
    )

    # Verify the refugee burden calculation

    expected_burden = (
        plot_data["reported_refugee_count"]
        / plot_data["total_population"]
        * 1000
    )

    assert np.allclose(
        plot_data["refugees_per_1000"],
        expected_burden,
        rtol=1e-6,
        atol=1e-8
    ), "Refugee burden calculation mismatch."


    # ============================================================
    # 5. Data coverage checks
    # ============================================================

    coverage = (
        selected.groupby("host_label")
        .agg(
            annual_rows=("year", "size"),
            missing_gdp=(
                "gdp_per_capita_ppp",
                lambda x: x.isna().sum()
            ),
            missing_population=(
                "total_population",
                lambda x: x.isna().sum()
            ),
            years_with_missing_refugee_counts=(
                "missing_refugee_count_rows",
                lambda x: x.gt(0).sum()
            )
        )
    )

    coverage["plotted_observations"] = (
        plot_data.groupby("host_label").size()
        .reindex(coverage.index, fill_value=0)
    )

    print("\n========== DATA COVERAGE ==========")

    print_table(coverage)

    print("Expected observations:", 45)
    print("Available observations:", len(selected))
    print("Plotted observations:", len(plot_data))
    print("Excluded observations:", len(selected) - len(plot_data))


    # ============================================================
    # 6. FIXED AXIS RANGES
    # ============================================================

    # Calculate axis limits using ALL valid observations.
    # Never recalculate axis limits during filtering.

    x_min = plot_data["gdp_per_capita_ppp"].min()
    x_max = plot_data["gdp_per_capita_ppp"].max()

    x_padding = (x_max - x_min) * 0.10

    if x_padding == 0:
        x_padding = max(x_max * 0.10, 1)

    X_RANGE = [
        float(max(0, x_min - x_padding)),
        float(x_max + x_padding)
    ]

    Y_RANGE = [
        0,
        float(max(
            85,
            plot_data["refugees_per_1000"].max() * 1.12
        ))
    ]


    # ============================================================
    # 7. FIXED BUBBLE SIZE SCALE — UPDATED
    # ============================================================

    # Bubble AREA is proportional to population.
    # The size reference is calculated only once.
    # All observations use the same size reference.

    MAX_BUBBLE_SIZE = 60

    MAX_POPULATION = float(
        plot_data["total_population"].max()
    )

    SIZE_REF = (
        2.0 * MAX_POPULATION
        / MAX_BUBBLE_SIZE ** 2
    )

    print("\n========== FIXED VISUAL SCALES ==========")

    print("Fixed X-axis range:", X_RANGE)
    print("Fixed Y-axis range:", Y_RANGE)
    print("Fixed bubble size reference:", SIZE_REF)
    print("Maximum population:", MAX_POPULATION)
    print("Maximum bubble size parameter:", MAX_BUBBLE_SIZE)


    # ============================================================
    # 8. Create Plotly bubble chart
    # ============================================================

    fig = go.Figure()

    for code in country_order:

        country_data = plot_data.loc[
            plot_data["host_iso3"] == code
        ].copy()

        custom_data = np.column_stack([
            country_data["year"],
            country_data["total_population"],
            country_data["reported_refugee_count"],
            country_data["missing_refugee_count_rows"]
        ])

        fig.add_trace(
            go.Scatter(
                x=country_data["gdp_per_capita_ppp"],
                y=country_data["refugees_per_1000"],

                mode="markers",

                name=country_labels[code],

                marker=dict(
                    size=country_data["total_population"],
                    sizemode="area",
                    sizeref=SIZE_REF,
                    color=country_colors[code],
                    symbol="circle",
                    opacity=0.9,
                    line=dict(
                        color="black",
                        width=0.7
                    )
                ),

                customdata=custom_data,

                hovertemplate=(
                    "<b>" + country_labels[code] + "</b>"
                    "<br>Year: %{customdata[0]:.0f}"
                    "<br>GDP per Capita (PPP): $%{x:,.0f}"
                    "<br>Total Population: %{customdata[1]:,.0f}"
                    "<br>Reported Refugees: %{customdata[2]:,.0f}"
                    "<br>Refugees per 1,000 Residents: %{y:.2f}"
                    "<br>Missing Refugee Records: %{customdata[3]:.0f}"
                    "<extra></extra>"
                ),

                # Prevent bubbles near zero from being clipped
                cliponaxis=False,

                showlegend=True
            )
        )


    # ============================================================
    # 9. Configure fixed layout — UPDATED
    # ============================================================

    arimo = "Arimo, Arial, sans-serif"

    fig.update_layout(

        template="plotly_white",

        height=550,

        autosize=True,

        font=dict(
            family=arimo,
            size=13,
            color="#222222"
        ),

        xaxis=dict(
            tickfont=dict(family=arimo),
            title=(
                "GDP per Capita "
                "(PPP, constant 2021 international $)"
            ),
            range=X_RANGE,
            autorange=False,
            fixedrange=True,
            tickformat=",.0f",
            ticks="outside",
            ticklen=40,
            tickcolor="rgba(0,0,0,0)",
            showgrid=True,
            gridcolor="#E5E5E5",
            zeroline=False,
            layer="below traces"
        ),

        yaxis=dict(
            tickfont=dict(family=arimo),
            title="Reported Refugees per 1,000 Residents",
            range=Y_RANGE,
            autorange=False,
            fixedrange=True,
            showgrid=True,
            gridcolor="#E5E5E5",
            zeroline=False,
            layer="below traces"
        ),

        showlegend=False,

        hoverlabel=dict(font=dict(family=arimo)),
        hovermode="closest",

        dragmode=False,

        margin=dict(
            l=85,
            r=35,
            t=25,
            b=132
        ),

        plot_bgcolor="white",
        paper_bgcolor="white"
    )

    fig.update_xaxes(title_font=dict(family=arimo))
    fig.update_yaxes(title_font=dict(family=arimo))

    # Disable zoom, pan and the Plotly toolbar

    config = {
        "displayModeBar": False,
        "scrollZoom": False,
        "doubleClick": False,
        "responsive": True,
        "displaylogo": False
    }


    # ============================================================
    # 10. Create proportional population size legend
    # ============================================================

    # Plotly's standard legend may normalize marker sizes.
    # Use a separate SVG legend with explicitly proportional
    # circle areas instead.

    legend_populations = [
        10_000_000,
        50_000_000,
        100_000_000,
        200_000_000
    ]

    legend_items = ""
    label_x = 2 * np.sqrt(max(legend_populations) / (2 * SIZE_REF)) + 12
    legend_height = 4

    for population in legend_populations:
        radius = np.sqrt(population / (2 * SIZE_REF))
        center_y = legend_height + max(radius, 8)
        legend_height += 2 * max(radius, 8) + 9

        legend_items += f"""
            <circle
                cx="{label_x / 2 - 4:.2f}"
                cy="{center_y:.2f}"
                r="{radius:.4f}"
                fill="#BDBDBD"
                fill-opacity="0.75"
                stroke="black"
                stroke-width="0.7"
            />

            <text
                x="{label_x:.2f}"
                y="{center_y:.2f}"
                dominant-baseline="middle"
                font-family="Arimo, Arial, sans-serif"
                font-size="12"
                fill="#444444"
            >
                {population / 1_000_000:.0f} million
            </text>
        """

    population_legend = f"""
    <div class="population-legend">

        <div class="population-heading">
            Bubble Area (Population)
        </div>

        <svg
            width="{label_x + 75:.2f}"
            height="{legend_height:.2f}"
            viewBox="0 0 {label_x + 75:.2f} {legend_height:.2f}"
        >
            {legend_items}
        </svg>

    </div>
    """


    # ============================================================
    # 11. Prepare data for interactive filtering
    # ============================================================

    interactive_data = {}

    for code in country_order:

        country_data = plot_data.loc[
            plot_data["host_iso3"] == code
        ].copy()

        interactive_data[code] = []

        for _, row in country_data.iterrows():

            interactive_data[code].append({
                "year": int(row["year"]),
                "gdp": float(row["gdp_per_capita_ppp"]),
                "burden": float(row["refugees_per_1000"]),
                "population": float(row["total_population"]),
                "refugees": float(row["reported_refugee_count"]),
                "missing_records": int(
                    row["missing_refugee_count_rows"]
                )
            })


    # ============================================================
    # 12. Generate Plotly HTML
    # ============================================================

    chart_html = fig.to_html(
        full_html=False,
        include_plotlyjs=True,
        config=config,
        div_id="refugee-bubble-chart"
    )


    # ============================================================
    # 13. Create country selection controls
    # ============================================================

    country_legend = "".join(
        f'<li><span class="country-symbol" style="background:{country_colors[code]}" '
        f'aria-hidden="true"></span>{country_labels[code]}</li>'
        for code in country_order
    )

    country_controls = ""

    for code in country_order:

        country_controls += f"""
        <label class="country-option">

            <input
                type="checkbox"
                class="country-checkbox"
                value="{code}"
                checked
            >

            <span
                class="country-symbol"
                aria-hidden="true"
                style="background:{country_colors[code]}"
            ></span>

            {country_labels[code]}

        </label>
        """


    # ============================================================
    # 14. HTML layout and styling
    # ============================================================

    html_content = """
    <!DOCTYPE html>
    <html lang="en">

    <head>

    <meta charset="UTF-8">

    <meta
        name="viewport"
        content="width=device-width, initial-scale=1.0"
    >

    <title>Interactive Refugee-Hosting Bubble Chart</title>

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Anton&amp;family=Arimo:wght@400;600;700&amp;display=swap" rel="stylesheet">

    <style>

    *, *::before, *::after {
        box-sizing: border-box;
    }

    body {
        font-family: Arimo, Arial, sans-serif;
        background: white;
        color: #222;
        margin: 0;
        padding: 15px;
    }

    .dashboard {
        max-width: 1150px;
        margin: auto;
    }

    .chart-title {
        font-family: Anton, "Arial Narrow", sans-serif;
        font-weight: 400;
        font-size: clamp(22px, 3vw, 32px);
        line-height: 1.2;
        text-align: center;
        margin: 10px 0 0;
    }

    .controls {
        background: #F7F8FA;
        border: 1px solid #DDDFE3;
        border-radius: 10px;
        padding: 15px 18px;
        margin-bottom: 8px;
    }

    .control-heading {
        font-size: 14px;
        font-weight: bold;
        margin-bottom: 10px;
    }

    .country-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 15px;
    }

    .country-option {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 14px;
        cursor: pointer;
    }

    .country-symbol {
        width: 12px;
        height: 12px;
        border-radius: 50%;
        display: inline-block;
    }


    .year-controls {
        margin-top: 15px;
        padding-top: 12px;
        border-top: 1px solid #DDDFE3;
    }

    .year-row {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 15px;
    }

    .slider-container {
        flex: 1;
        min-width: min(240px, 100%);
    }

    #year-slider {
        width: 100%;
        cursor: pointer;
        accent-color: #332288;
    }

    .year-labels {
        display: flex;
        justify-content: space-between;
        font-size: 11px;
        color: #666;
    }

    #year-display {
        min-width: 75px;
        font-weight: bold;
        color: #332288;
    }

    button {
        font-family: inherit;
        background: white;
        border: 1px solid #BFC5CC;
        border-radius: 6px;
        padding: 8px 13px;
        font-size: 13px;
        cursor: pointer;
    }

    button:hover {
        background: #E9EDF2;
    }

    button.active {
        background: #332288;
        color: white;
        border-color: #332288;
    }

    .status {
        margin-top: 12px;
        font-size: 13px;
        color: #555;
    }

    .chart-row {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(300px, 33%);
        align-items: start;
        gap: 12px;
    }

    .chart-panel {
        min-width: 0;
    }

    .chart-sidebar {
        min-width: 0;
        padding-top: 25px;
    }

    .chart-legends {
        display: grid;
        grid-template-columns: auto 1fr;
        align-items: start;
        gap: 14px;
        margin-bottom: 12px;
    }

    .host-legend {
        list-style: none;
        margin: 6px 0 0;
        padding: 0;
        font-size: 13px;
    }

    .host-legend li {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-bottom: 5px;
    }

    .chart-sidebar .slider-container {
        flex: 1 1 100%;
        min-width: 0;
    }

    .chart-sidebar .year-labels {
        font-size: 10px;
    }

    .population-legend svg {
        display: block;
        max-width: 100%;
    }

    @media (max-width: 800px) {
        .chart-row {
            grid-template-columns: minmax(0, 1fr);
        }

        .chart-sidebar {
            padding-top: 0;
        }
    }

    .population-heading {
        font-size: 13px;
        font-weight: bold;
        margin-bottom: 3px;
    }

    .source-note {
        font-size: 12px;
        color: #666;
        line-height: 1.6;
        padding: 12px 20px;
        border-top: 1px solid #E5E5E5;
    }

    </style>

    </head>

    <body>

    <div class="dashboard">

        <div class="chart-row">
            <div class="chart-panel">__CHART_HTML__</div>
            <aside class="chart-sidebar" aria-label="Chart legends and filters">
                <div class="chart-legends">
                    <div>
                        <div class="population-heading">Host Country</div>
                        <ul class="host-legend">__HOST_LEGEND__</ul>
                    </div>
                    __POPULATION_LEGEND__
                </div>

        <div class="controls">

            <div class="control-heading">
                Select Countries
            </div>

            <div class="country-row">

                __COUNTRY_CONTROLS__

                <button id="select-all">
                    Select All Countries
                </button>

            </div>

            <div class="year-controls">

                <div class="control-heading">
                    Select Year
                </div>

                <div class="year-row">

                    <button id="all-years" class="active">
                        All Years
                    </button>

                    <div class="slider-container">

                        <input
                            type="range"
                            id="year-slider"
                            min="2008"
                            max="2016"
                            step="1"
                            value="2008"
                        >

                        <div class="year-labels">
                            <span>2008</span>
                            <span>2009</span>
                            <span>2010</span>
                            <span>2011</span>
                            <span>2012</span>
                            <span>2013</span>
                            <span>2014</span>
                            <span>2015</span>
                            <span>2016</span>
                        </div>

                    </div>

                    <span id="year-display">
                        All Years
                    </span>

                    <button id="reset">
                        Reset
                    </button>

                </div>

            </div>

            <div class="status" id="status-text"></div>

        </div>

            </aside>
        </div>

        <div class="source-note">

            <b>Source:</b> UNHCR and World Bank.
            Top five identified hosts ranked by mean annual
            reported refugee stock, 2008–2016.

            <br>

            Each bubble represents one country-year observation.
            Bubble area is proportional to population.
            Axis ranges and bubble size scales remain fixed
            across all filter selections.

            <br>

            Observations with unavailable or invalid indicators
            are excluded. Partially missing refugee counts,
            particularly in 2016, may understate hosting burden.

        </div>

    </div>

    <script>

    const fullData = __INTERACTIVE_DATA__;

    const countryOrder = __COUNTRY_ORDER__;

    const fixedXRange = __X_RANGE__;

    const fixedYRange = __Y_RANGE__;

    const fixedSizeRef = __SIZE_REF__;

    const chart = document.getElementById(
        "refugee-bubble-chart"
    );

    const checkboxes = document.querySelectorAll(
        ".country-checkbox"
    );

    const slider = document.getElementById(
        "year-slider"
    );

    const allYearsButton = document.getElementById(
        "all-years"
    );

    const yearDisplay = document.getElementById(
        "year-display"
    );

    const statusText = document.getElementById(
        "status-text"
    );

    let selectedYear = null;


    // ============================================================
    // Apply country and year filters together
    // ============================================================

    function updateChart() {

        const selectedCountries = Array.from(checkboxes)
            .filter(box => box.checked)
            .map(box => box.value);

        const traceX = [];
        const traceY = [];
        const traceSizes = [];
        const traceCustomData = [];
        const traceVisibility = [];

        let observationCount = 0;

        countryOrder.forEach(code => {

            const countrySelected =
                selectedCountries.includes(code);

            let rows = fullData[code];

            if (selectedYear !== null) {

                rows = rows.filter(
                    row => row.year === selectedYear
                );

            }

            if (!countrySelected) {
                rows = [];
            }

            traceX.push(
                rows.map(row => row.gdp)
            );

            traceY.push(
                rows.map(row => row.burden)
            );

            traceSizes.push(
                rows.map(row => row.population)
            );

            traceCustomData.push(
                rows.map(row => [
                    row.year,
                    row.population,
                    row.refugees,
                    row.missing_records
                ])
            );

            traceVisibility.push(countrySelected);

            observationCount += rows.length;

        });

        // Update observations only.
        // Keep axis ranges and bubble scale fixed.

        Plotly.update(

            chart,

            {
                "x": traceX,
                "y": traceY,
                "marker.size": traceSizes,
                "marker.sizeref": countryOrder.map(
                    () => fixedSizeRef
                ),
                "customdata": traceCustomData,
                "visible": traceVisibility
            },

            {
                "xaxis.range": fixedXRange,
                "yaxis.range": fixedYRange,
                "xaxis.autorange": false,
                "yaxis.autorange": false,
                "xaxis.fixedrange": true,
                "yaxis.fixedrange": true
            },

            [0, 1, 2, 3, 4]

        );

        const yearText = selectedYear === null
            ? "All Years"
            : String(selectedYear);

        yearDisplay.textContent = yearText;

        allYearsButton.classList.toggle(
            "active",
            selectedYear === null
        );

        statusText.textContent =
            "Selected countries: "
            + selectedCountries.length
            + " / 5"
            + " | Year: "
            + yearText
            + " | Displayed observations: "
            + observationCount;

    }


    // ============================================================
    // Country selection
    // ============================================================

    checkboxes.forEach(box => {

        box.addEventListener(
            "change",
            updateChart
        );

    });


    // ============================================================
    // Select all countries
    // ============================================================

    document.getElementById(
        "select-all"
    ).addEventListener("click", () => {

        checkboxes.forEach(box => {
            box.checked = true;
        });

        updateChart();

    });


    // ============================================================
    // Year slider
    // ============================================================

    function selectSliderYear() {

        selectedYear = Number(slider.value);

        updateChart();

    }

    slider.addEventListener(
        "input",
        selectSliderYear
    );

    slider.addEventListener(
        "change",
        selectSliderYear
    );

    slider.addEventListener(
        "click",
        selectSliderYear
    );


    // ============================================================
    // All years
    // ============================================================

    allYearsButton.addEventListener("click", () => {

        selectedYear = null;

        updateChart();

    });


    // ============================================================
    // Reset all filters
    // ============================================================

    document.getElementById(
        "reset"
    ).addEventListener("click", () => {

        checkboxes.forEach(box => {
            box.checked = true;
        });

        selectedYear = null;

        slider.value = 2008;

        updateChart();

    });


    // ============================================================
    // Initialize status
    // ============================================================

    statusText.textContent =
        "Selected countries: 5 / 5"
        + " | Year: All Years"
        + " | Displayed observations: "
        + countryOrder.reduce(
            (total, code) => total + fullData[code].length,
            0
        );

    </script>

    <script>
    (() => {
        if (window.parent === window) return;

        const dashboard = document.querySelector(".dashboard");
        let lastHeight = 0;
        let request = 0;

        function measure() {
            request = 0;
            const padding = getComputedStyle(document.body);
            const height = Math.ceil(dashboard.getBoundingClientRect().height
                + parseFloat(padding.paddingTop) + parseFloat(padding.paddingBottom));
            if (height > 0 && height !== lastHeight) {
                lastHeight = height;
                window.parent.postMessage({ type: "ie421-figure-height", height }, "*");
            }
        }

        function schedule() {
            if (!request) request = requestAnimationFrame(measure);
        }

        new ResizeObserver(schedule).observe(dashboard);
        window.addEventListener("load", schedule);
        document.fonts?.ready.then(schedule);
        schedule();
    })();
    </script>

    </body>

    </html>
    """


    # ============================================================
    # 15. Insert chart and actual data into HTML
    # ============================================================

    html_content = (
        html_content

        .replace("__HOST_LEGEND__", country_legend)

        .replace(
            "__COUNTRY_CONTROLS__",
            country_controls
        )

        .replace(
            "__CHART_HTML__",
            chart_html
        )

        .replace(
            "__POPULATION_LEGEND__",
            population_legend
        )

        .replace(
            "__INTERACTIVE_DATA__",
            json.dumps(
                interactive_data,
                allow_nan=False
            )
        )

        .replace(
            "__COUNTRY_ORDER__",
            json.dumps(country_order)
        )

        .replace(
            "__X_RANGE__",
            json.dumps(X_RANGE)
        )

        .replace(
            "__Y_RANGE__",
            json.dumps(Y_RANGE)
        )

        .replace(
            "__SIZE_REF__",
            json.dumps(SIZE_REF)
        )
    )


    # ============================================================
    # 16. Save interactive HTML
    # ============================================================

    output_path = (
        VISUALS / "figure5_interactive_bubble_chart.html"
    )

    output_path.write_text(
        html_content,
        encoding="utf-8"
    )

    print("\nInteractive chart saved successfully:")
    print(output_path)


def create_3d_globe():
    #Global Refugee Hosting Burden, 3D Globe advanced grafiğii

    data_path = PROCESSED / "unhcr_world_bank_origin_host_year.csv"

    df = pd.read_csv(data_path)
    print("Verified dataset:", data_path.name, df.shape)

    # ============================================================
    # 2. DATA PREPARATION
    # ============================================================

    required_columns = [
        "host_country",
        "host_iso3",
        "year",
        "reported_refugee_count",
        "total_population",
        "missing_refugee_count_rows"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")


    # Convert numerical columns
    for col in [
        "year",
        "reported_refugee_count",
        "total_population"
    ]:
        df[col] = pd.to_numeric(df[col], errors="coerce")


    # Clean ISO3 codes
    df["host_iso3"] = (
        df["host_iso3"]
        .astype("string")
        .str.strip()
        .str.upper()
    )


    # Select years 2008-2016
    df = df[
        df["year"].between(2008, 2016)
    ].copy()


    # Keep valid ISO3 codes
    df = df[
        df["host_iso3"].str.fullmatch(r"[A-Z]{3}", na=False)
    ].copy()


    # Preserve missing-count flags from preprocessing
    missing = pd.to_numeric(df["missing_refugee_count_rows"], errors="raise")
    if missing.isna().any() or (missing < 0).any() or (missing % 1 != 0).any():
        raise ValueError("Invalid missing refugee count flags.")
    df["missing_refugee_count_rows"] = missing
    if df.groupby(["host_iso3", "year"])["total_population"].nunique().gt(1).any():
        raise ValueError("Conflicting population values for a host-year.")

    # Country display name
    if "country_name" in df.columns:

        df["display_country"] = (
            df["country_name"].fillna(df["host_country"])
        )

    else:

        df["display_country"] = df["host_country"]


    # Aggregate by host country and year
    globe_df = (
        df.groupby(["host_iso3", "year"], as_index=False)
        .agg(
            host_country=("display_country", "first"),

            refugee_count=(
                "reported_refugee_count",
                lambda x: x.sum(min_count=1)
            ),

            population=("total_population", "first"),

            missing_count_rows=(
                "missing_refugee_count_rows",
                "sum"
            )
        )
    )


    # Calculate refugees per 1,000 residents
    globe_df["refugees_per_1000"] = (
        globe_df["refugee_count"]
        / globe_df["population"].where(globe_df["population"] > 0)
        * 1000
    )


    # Keep usable reported observations, including partial totals
    globe_valid = globe_df[
        globe_df["refugee_count"].notna()
        & globe_df["population"].notna()
        & (globe_df["population"] > 0)
        & globe_df["refugees_per_1000"].notna()
    ].copy()


    # Remove invalid values
    globe_valid = globe_valid[
        np.isfinite(globe_valid["refugees_per_1000"])
        & (globe_valid["refugees_per_1000"] >= 0)
    ].copy()


    years = list(range(2008, 2017))
    if globe_valid.empty:
        raise ValueError("No usable host-year observations.")
    print("Partial observations by year:")
    print(globe_valid.groupby("year")["missing_count_rows"].apply(lambda x: (x > 0).sum()))


    print("\nDATA PREPARATION")
    print("-" * 45)

    print("Aggregated observations:", len(globe_df))
    print("Usable observations:", len(globe_valid))
    print(
        "Excluded observations:",
        len(globe_df) - len(globe_valid)
    )

    print("Available years:", years)


    # ============================================================
    # 3. COLOR SCALE - BOTANICAL GREEN
    # ============================================================

    color_max = float(
        globe_valid["refugees_per_1000"].quantile(0.95)
    )

    if not np.isfinite(color_max) or color_max <= 0:
        color_max = 1.0

    print("\nColor scale upper limit:", round(color_max, 2))


    palette = [
        "#E3EDDF",
        "#CDDCC0",
        "#ACC39F",
        "#83A47B",
        "#567F59",
        "#28523B"
    ]


    # ============================================================
    # 4. PREPARE DATA FOR JAVASCRIPT
    # ============================================================

    records = []

    for _, row in globe_valid.iterrows():

        records.append({

            "iso": str(row["host_iso3"]),

            "country": str(row["host_country"]),

            "year": int(row["year"]),

            "refugees": int(round(float(row["refugee_count"]))),

            "population": int(round(float(row["population"]))),

            "per1000": float(row["refugees_per_1000"]),
            "missing": int(row["missing_count_rows"])

        })


    data_json = json.dumps(
        records,
        ensure_ascii=False
    )

    years_json = json.dumps(years)

    palette_json = json.dumps(palette)


    # ============================================================
    # 5. DOWNLOAD WORLD GEOJSON IN PYTHON
    # ============================================================

    print("\nDownloading world map data...")

    geojson_url = (
        "https://raw.githubusercontent.com/"
        "nvkelso/natural-earth-vector/master/"
        "geojson/ne_110m_admin_0_countries.geojson"
    )

    response = requests.get(geojson_url, timeout=60)

    response.raise_for_status()

    world_geojson = response.json()

    print(
        "World map downloaded:",
        len(world_geojson["features"]),
        "countries/features"
    )


    # Embed GeoJSON directly into HTML
    # This avoids browser file:// fetch restrictions.

    world_json = json.dumps(
        world_geojson,
        ensure_ascii=False,
        separators=(",", ":")
    )


    # ============================================================
    # 6. HTML TEMPLATE
    # ============================================================

    html_template = r"""
    <!DOCTYPE html>
    <html lang="en">

    <head>

    <meta charset="UTF-8">

    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Global Refugee Hosting Burden</title>

    <script src="https://cdn.jsdelivr.net/npm/globe.gl"></script>

    <style>
    @import url('https://fonts.googleapis.com/css2?family=Anton&family=Arimo:wght@400;500;600;700&display=swap');

    * {
        box-sizing: border-box;
    }

    body {
        margin: 0;
        padding: 0;
        background: #FAF9F6;
        color: #243D39;
        font-family: Arimo, Arial, sans-serif;
    }

    #container {
        width: 100%;
        min-height: 100vh;
        position: relative;
        padding: 20px 18px 24px;
        background: #FAF9F6;
    }

    #mapHeader {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px 24px;
        max-width: 1200px;
        margin: 0 auto;
    }

    #globeStage {
        position: relative;
        width: 100%;
        height: clamp(300px, 75vw, 620px);
        overflow: hidden;
    }

    #globeViz {
        width: 100%;
        height: 100%;
    }

    #title {
        flex: 1 1 280px;
        pointer-events: none;
    }

    #title h2 {
        margin: 0;
        font-family: Anton, "Arial Narrow", sans-serif;
        font-size: 23px;
        font-weight: 400;
    }

    #title p {
        margin-top: 7px;
        font-size: 13px;
        color: #52645F;
    }

    #legend {
        width: min(230px, 100%);
        flex: 0 1 230px;
        padding: 13px;
        border-radius: 9px;
        background: rgba(255, 255, 255, 0.96);
        pointer-events: none;
    }

    #legendTitle {
        font-size: 12px;
        margin-bottom: 9px;
    }

    #legendGradient {
        height: 13px;
        border-radius: 4px;
        background: linear-gradient(
            to right,
            __PALETTE_GRADIENT__
        );
    }

    #legendLabels {
        display: flex;
        justify-content: space-between;
        margin-top: 6px;
        font-size: 10px;
        color: #52645F;
    }

    #controls {
        position: relative;
        width: min(560px, 100%);
        margin: 16px auto 0;
        padding: 15px 18px;
        background: rgba(255, 255, 255, 0.96);
        border: 1px solid rgba(33,84,79,0.18);
        border-radius: 12px;
    }

    #yearLabel {
        text-align: center;
        font-size: 18px;
        font-weight: bold;
        margin-bottom: 10px;
    }

    #yearSlider {
        width: 100%;
        cursor: pointer;
        accent-color: #83A47B;
    }

    #yearTicks {
        display: flex;
        justify-content: space-between;
        color: #52645F;
        font-size: 10px;
        margin-top: 6px;
    }

    #stats {
        text-align: center;
        color: #243D39;
        font-size: 12px;
        margin-top: 12px;
    }

    #sources {
        margin-top: 9px;
        padding-top: 8px;
        border-top: 1px solid rgba(33,84,79,0.15);
        text-align: center;
        font-size: 10px;
        line-height: 1.5;
        color: #52645F;
    }

    #zoomControls {
        position: absolute;
        right: 25px;
        bottom: 16px;
        z-index: 10;
        display: flex;
        flex-direction: column;
        gap: 8px;
    }

    .zoomButton {
        font-family: inherit;
        width: 38px;
        height: 38px;
        border: 1px solid rgba(33,84,79,0.25);
        border-radius: 7px;
        background: rgba(255,255,255,0.96);
        color: #28523B;
        font-size: 22px;
        cursor: pointer;
    }

    .zoomButton:hover {
        background: #E3EDDF;
    }

    #errorMessage {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 30;
        width: 80%;
        text-align: center;
        color: #ffb3b3;
        background: rgba(20,30,40,0.95);
        padding: 20px;
        border-radius: 10px;
        display: none;
    }

    @media (max-width: 600px) {

        #title h2 {
            font-size: 17px;
        }

        #legend {
            width: min(230px, 100%);
        }

        #zoomControls {
            right: 12px;
        }

        #container { padding: 12px 10px 18px; }
        #controls { margin-top: 12px; padding: 12px 10px; }
        #yearTicks { font-size: 9px; }

    }

    </style>

    </head>


    <body>

    <div id="container">

        <div id="mapHeader">
        <div id="legend">

            <div id="legendTitle">
                Refugees per 1,000 residents
            </div>

            <div id="legendGradient"></div>

            <div id="legendLabels">

                <span>0</span>

                <span>≥ __COLOR_LABEL__</span>

            </div>

            <div style="margin-top:10px;font-size:11px;color:#52645F;">
                <span style="display:inline-block;width:12px;height:12px;background:#F4EBDD;border:1px solid #B9AE9D;border-radius:2px;vertical-align:middle;"></span> No usable data
            </div>
        </div>


        </div><!-- mapHeader -->

        <div id="globeStage">
        <div id="globeViz"></div>


        <div id="zoomControls">

            <button class="zoomButton" id="zoomIn">+</button>

            <button class="zoomButton" id="zoomOut">−</button>

        </div>


        </div><!-- globeStage -->

        <div id="controls">

            <div id="yearLabel">

                Year: <span id="yearValue">__INITIAL_YEAR__</span>

            </div>

            <input
                type="range"
                id="yearSlider"
                min="0"
                max="__MAX_INDEX__"
                step="1"
                value="0"
            >

            <div id="yearTicks"></div>

            <div id="stats"></div>

            <div id="sources">
                Data: UNHCR (refugees), World Bank (population)<br>
                Map boundaries: Natural Earth
            </div>

        </div>


        <div id="errorMessage"></div>

    </div>


    <script>

    // ============================================================
    // 1. EMBEDDED DATA
    // ============================================================

    const refugeeData = __DATA_JSON__;

    const years = __YEARS_JSON__;

    const palette = __PALETTE_JSON__;

    const worldGeoJSON = __WORLD_JSON__;

    const colorMax = __COLOR_MAX__;

    let currentYear = years[0];


    // ============================================================
    // 2. PREPARE YEAR DATA
    // ============================================================

    const dataByYear = {};

    years.forEach(year => {
        dataByYear[year] = {};
    });

    refugeeData.forEach(d => {

        dataByYear[d.year][d.iso] = d;

    });


    // ============================================================
    // 3. COLOR FUNCTION
    // ============================================================

    function getColor(value) {

        if (value === null || value === undefined) {
            return "#F4EBDD";
        }

        const normalized = Math.max(
            0,
            Math.min(value / colorMax, 1)
        );

        const index = Math.round(
            normalized * (palette.length - 1)
        );

        return palette[index];

    }


    // ============================================================
    // 4. COUNTRY ISO3 DETECTION
    // ============================================================

    function getISO(feature) {

        const props = feature.properties || {};

        const candidates = [
            props.ISO_A3_EH,
            props.ADM0_A3,
            props.ISO_A3
        ];

        for (const code of candidates) {

            if (
                code &&
                code !== "-99" &&
                /^[A-Z]{3}$/.test(code)
            ) {
                return code;
            }

        }

        return null;

    }


    // ============================================================
    // 5. COUNTRY DATA
    // ============================================================

    function getCountryData(feature) {

        const iso = getISO(feature);

        if (!iso) return null;

        return dataByYear[currentYear][iso] || null;

    }


    // ============================================================
    // 6. NUMBER FORMATTING
    // ============================================================

    function formatNumber(value) {

        return Number(value).toLocaleString("en-US");

    }


    // ============================================================
    // 7. TOOLTIP CONTENT
    // ============================================================

    function countryTooltip(feature) {

        const d = getCountryData(feature);

        const countryName =
            feature.properties.ADMIN || "Unknown country";

        if (!d) {

            return `
                <div style="
                    font-family:Arimo, Arial, sans-serif;
                    background:rgba(36,61,57,0.96);
                    padding:10px;
                    border-radius:7px;
                    color:white;
                ">
                    <b>${countryName}</b>
                    <br>
                    No usable data available for ${currentYear}.
                </div>
            `;

        }

        return `
            <div style="
                font-family:Arimo, Arial, sans-serif;
                background:rgba(36,61,57,0.96);
                padding:11px;
                border-radius:7px;
                color:white;
                min-width:190px;
                line-height:1.6;
            ">

                <b style="font-size:14px">${d.country}</b>

                <br>

                Reported refugees: ${formatNumber(d.refugees)}

                <br>

                Population: ${formatNumber(d.population)}

                <br>

                Refugees per 1,000 residents:
                ${d.per1000.toFixed(2)}
                ${d.missing > 0 ? `<br>Partial total: ${d.missing} missing origin records` : ""}

            </div>
        `;

    }


    // ============================================================
    // 8. INITIALIZE GLOBE
    // ============================================================

    const globeElement = document.getElementById("globeViz");

    if (typeof Globe !== "function") {

        throw new Error(
            "Globe.gl library could not be loaded. Check internet connection."
        );

    }

    let hoveredCountry = null;

    const globe = Globe()(globeElement)

        // Solid ocean surface for clear thematic colors.

        .width(globeElement.clientWidth)
        .height(globeElement.clientHeight)
        .backgroundColor("#FAF9F6")

        .showAtmosphere(true)

        .atmosphereColor("#A6BAC0")

        .atmosphereAltitude(0.04)

        .polygonsData(worldGeoJSON.features)

        .polygonCapColor(feature => {

            const d = getCountryData(feature);

            return d
                ? getColor(d.per1000)
                : "#F4EBDD";

        })

        .polygonSideColor(() => "rgba(33,84,79,0.35)")

        .polygonStrokeColor(feature => feature === hoveredCountry ? "#243D39" : "rgba(255,255,255,0.85)")

        .polygonAltitude(feature => feature === hoveredCountry ? 0.013 : 0.005)

        .polygonLabel(feature => countryTooltip(feature))

        .polygonsTransitionDuration(250);


    // ============================================================
    // 9. CAMERA AND ROTATION
    // ============================================================

    const ocean = globe.globeMaterial();
    ocean.map = null;
    ocean.color.set('#8FAAB0');
    ocean.emissive.set('#8FAAB0');
    ocean.emissiveIntensity = 0.15;
    ocean.shininess = 0;
    ocean.needsUpdate = true;

    // Soft ocean shading only: retain the original country data colors.
    // The existing globe material responds to the scene lights.
    // Keep the surface matte and use a small emissive contribution.

    // Geographic labels anchored to the globe surface (not screen overlays).
    const oceanLabels = [
        {lat: 24, lng: -45, name: "NORTH ATLANTIC"},
        {lat: -25, lng: -25, name: "SOUTH ATLANTIC"},
        {lat: 24, lng: -155, name: "NORTH PACIFIC"},
        {lat: -27, lng: -125, name: "SOUTH PACIFIC"},
        {lat: -22, lng: 82, name: "INDIAN OCEAN"},
        {lat: -58, lng: 20, name: "SOUTHERN OCEAN"},
        {lat: 80, lng: 0, name: "ARCTIC OCEAN"}
    ];

    globe.labelsData(oceanLabels)
        .labelLat('lat')
        .labelLng('lng')
        .labelText('name')
        .labelSize(0.85)
        .labelAltitude(0.003)
        .labelColor(() => '#344F55')
        .labelResolution(3)
        .labelIncludeDot(false);

    // Highlight geometry without changing the encoded refugee ratio color.
    globe.onPolygonHover(feature => {
        if (feature === hoveredCountry) return;
        hoveredCountry = feature || null;
        globe.polygonAltitude(d => d === hoveredCountry ? 0.013 : 0.005);
        globe.polygonStrokeColor(d => d === hoveredCountry
            ? '#243D39' : 'rgba(255,255,255,0.85)');
    });


    globe.pointOfView(
        {
            lat: 20,
            lng: 10,
            altitude: 2.2
        },
        0
    );

    // Keep the WebGL canvas inside its own responsive stage.
    function resizeGlobe() {
        const width = globeElement.clientWidth;
        const height = globeElement.clientHeight;
        if (width > 0 && height > 0) {
            globe.width(width).height(height);
        }
    }
    const globeResizeObserver = new ResizeObserver(resizeGlobe);
    globeResizeObserver.observe(globeElement);
    resizeGlobe();

    const controls = globe.controls();

    controls.autoRotate = true;

    controls.autoRotateSpeed = 0.35;

    controls.enableDamping = false;

    controls.rotateSpeed = 0.65;

    controls.zoomSpeed = 0.35;

    controls.enableZoom = true;

    controls.minDistance = 130;

    controls.maxDistance = 500;


    // ============================================================
    // 10. POINTER AND DRAG BEHAVIOR
    // ============================================================

    // Ray/sphere intersection: pause only on the actual globe silhouette.
    const canvas = globe.renderer().domElement;
    let pointer = null;
    let dragging = false;

    function hitsGlobe(event) {
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return false;
        const x = (event.clientX - rect.left) / rect.width * 2 - 1;
        const y = 1 - (event.clientY - rect.top) / rect.height * 2;
        if (Math.abs(x) > 1 || Math.abs(y) > 1) return false;
        const camera = globe.camera();
        camera.updateMatrixWorld();
        const origin = camera.position.clone().setFromMatrixPosition(camera.matrixWorld);
        const direction = origin.clone().set(x, y, 0.5)
            .unproject(camera).sub(origin).normalize();
        const radius = typeof globe.getGlobeRadius === 'function'
            ? globe.getGlobeRadius() * 1.005 : 100.5;
        const b = origin.dot(direction);
        const c = origin.lengthSq() - radius * radius;
        const discriminant = b * b - c;
        return discriminant >= 0 && (-b + Math.sqrt(discriminant)) >= 0;
    }
    function updateRotation() {
        controls.autoRotate = !dragging && !(pointer && hitsGlobe(pointer));
    }
    canvas.addEventListener('pointermove', event => {
        pointer = event;
        updateRotation();
    });
    canvas.addEventListener('pointerenter', event => {
        pointer = event;
        updateRotation();
    });
    canvas.addEventListener('pointerleave', () => {
        pointer = null;
        updateRotation();
    });
    canvas.addEventListener('pointerdown', event => {
        pointer = event;
        dragging = hitsGlobe(event);
        updateRotation();
    });
    window.addEventListener('pointerup', () => { dragging = false; updateRotation(); });
    window.addEventListener('pointercancel', () => { dragging = false; pointer = null; updateRotation(); });
    controls.addEventListener('change', updateRotation);


    // ============================================================
    // 11. YEAR SLIDER
    // ============================================================

    const slider = document.getElementById("yearSlider");

    const yearValue = document.getElementById("yearValue");

    const yearTicks = document.getElementById("yearTicks");

    const stats = document.getElementById("stats");

    slider.max = years.length - 1;

    slider.value = 0;

    yearTicks.innerHTML = years.map(
        year => `<span>${year}</span>`
    ).join("");


    // ============================================================
    // 12. UPDATE GLOBE FOR SELECTED YEAR
    // ============================================================

    function updateGlobe() {

        currentYear = years[Number(slider.value)];

        yearValue.textContent = currentYear;

        // Update country colors
        globe.polygonCapColor(feature => {

            const d = getCountryData(feature);

            return d
                ? getColor(d.per1000)
                : "#F4EBDD";

        });

        // Calculate reported refugees in mapped observations
        const mappedCodes = new Set(worldGeoJSON.features.map(getISO));
        const yearRecords = refugeeData.filter(
            d => d.year === currentYear && mappedCodes.has(d.iso)
        );

        const totalRefugees = yearRecords.reduce(
            (sum, d) => sum + d.refugees,
            0
        );

        stats.textContent =
            "Reported refugees in mapped countries: "
            + formatNumber(totalRefugees)
            + " | Countries: " + yearRecords.length
            + " | Partial totals: " + yearRecords.filter(d => d.missing > 0).length;

        // Re-render polygons to apply the updated colors
        globe.polygonsData([...worldGeoJSON.features]);

    }


    slider.addEventListener("input", updateGlobe);


    // ============================================================
    // 13. ZOOM CONTROLS
    // ============================================================

    document.getElementById("zoomIn").addEventListener(
        "click",
        () => {

            const current = globe.pointOfView();

            globe.pointOfView(
                {
                    lat: current.lat,
                    lng: current.lng,
                    altitude: Math.max(
                        0.7,
                        current.altitude * 0.90
                    )
                },
                300
            );

        }
    );


    document.getElementById("zoomOut").addEventListener(
        "click",
        () => {

            const current = globe.pointOfView();

            globe.pointOfView(
                {
                    lat: current.lat,
                    lng: current.lng,
                    altitude: Math.min(
                        5,
                        current.altitude * 1.10
                    )
                },
                300
            );

        }
    );


    // ============================================================
    // 14. INITIAL DISPLAY
    // ============================================================

    updateGlobe();

    console.log("Globe initialized successfully.");

    console.log(
        "World countries loaded:",
        worldGeoJSON.features.length
    );

    console.log(
        "Refugee observations:",
        refugeeData.length
    );

    </script>

    </body>

    </html>
    """


    # ============================================================
    # 7. INSERT DATA INTO HTML
    # ============================================================

    gradient = ", ".join(palette)

    html = (
        html_template
        .replace("__DATA_JSON__", data_json)
        .replace("__YEARS_JSON__", years_json)
        .replace("__PALETTE_JSON__", palette_json)
        .replace("__WORLD_JSON__", world_json)
        .replace("__PALETTE_GRADIENT__", gradient)
        .replace("__COLOR_MAX__", str(color_max))
        .replace("__COLOR_LABEL__", f"{color_max:.2f}")
        .replace("__INITIAL_YEAR__", str(years[0]))
        .replace("__MAX_INDEX__", str(len(years) - 1))
    )


    # ============================================================
    # 8. SAVE HTML FILE
    # ============================================================

    output_file = VISUALS / "figure6_advanced_refugee_globe.html"

    with open(output_file, "w", encoding="utf-8") as f:

        f.write(html)


    print("\n" + "=" * 55)

    print("ADVANCED VISUALIZATION CREATED SUCCESSFULLY")

    print("=" * 55)

    print("Output file:", output_file)

    print("Available years:", years)

    print("Usable observations:", len(globe_valid))

    print("World map features:", len(world_geojson["features"]))


def main():
    verify_processed()
    VISUALS.mkdir(parents=True, exist_ok=True)
    configure_static_fonts()
    create_grouped_bar_chart()
    create_conflict_line_chart()
    create_heatmap()
    create_boxplot()
    create_interactive_bubble_chart()
    create_3d_globe()
    print(f"All six visualizations generated in {VISUALS}")


if __name__ == "__main__":
    main()
