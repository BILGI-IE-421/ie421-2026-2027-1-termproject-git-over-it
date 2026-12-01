#Prepare the four refugee project datasets for 2008–2016. preprocess_data scripti

import argparse
import os
import json
import hashlib
import tempfile
from datetime import datetime, timezone
from fnmatch import fnmatch
import csv
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd


def parse_year(values):
    """Read a four-digit annual reporting year as a nullable integer."""
    return values.where(values.str.fullmatch(r"[0-9]{4}")).astype("Int64")


RAW_COLUMNS = {
    "year": "year",
    "country / territory of asylum/residence": "host_country",
    "origin": "origin_country",
    "population type": "population_type",
    "value": "refugee_count",
}
KEY = ["year", "origin_country", "host_country"]
MISSING_COUNTS = {"", "*", "-", "..", "...", "na", "n/a", "null"}
REFUGEE_LABEL = "Refugees (incl. refugee-like situations)"
SERBIA_KOSOVO = "Serbia and Kosovo (S/RES/1244 (1999))"
# UNHCR Global Trends 2014, Annex Table 1, end-of-year host population.
SERBIA_KOSOVO_2014_PUBLISHED_TOTAL = 43_751


def read_unhcr_source(path):
    # The legacy export may have a short description above its CSV header.
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        for row in reader:
            names = [value.strip().casefold() for value in row]
            if RAW_COLUMNS.keys() <= set(names):
                header_line = reader.line_num - 1
                break
            if reader.line_num >= 20:
                raise ValueError("Expected UNHCR column names were not found in the first 20 lines.")
        else:
            raise ValueError("Expected UNHCR column names were not found.")

    frame = pd.read_csv(path, skiprows=header_line, dtype="string", keep_default_na=False)
    frame.columns = frame.columns.str.strip().str.casefold()
    if frame.columns.has_duplicates:
        raise ValueError("The input has duplicate column names after normalization.")
    return frame


def reconcile_keys(data):
    repeated = data.duplicated(KEY, keep=False)
    if not repeated.any():
        return data

    # This archive uses a single host label for the 2014 Serbia/Kosovo rows.
    known_host_year = data["year"].eq(2014) & data["host_country"].eq(SERBIA_KOSOVO)
    host_counts = data.loc[known_host_year, "refugee_count"]
    if (
        (repeated & ~known_host_year).any()
        or host_counts.isna().any()
        or host_counts.sum() != SERBIA_KOSOVO_2014_PUBLISHED_TOTAL
    ):
        examples = data.loc[repeated, KEY + ["refugee_count"]].head(10)
        raise ValueError(
            f"{repeated.sum():,} rows share an origin/host/year key that could "
            f"not be reconciled.\n{examples.to_string(index=False)}"
        )

    matched = data.loc[repeated]
    combined = matched.groupby(KEY + ["population_type"], as_index=False)["refugee_count"].sum(min_count=1)
    print(f"Reconciled Serbia/Kosovo 2014: {len(matched)} rows → {len(combined)} keys.")
    print(f"Host-year sum matches the published UNHCR total: {host_counts.sum():,}.")
    return pd.concat([data.loc[~repeated], combined], ignore_index=True)


def clean_unhcr(source, refugee_label):
    print(f"Raw input: {len(source):,} rows × {len(source.columns)} columns")
    source_labels = source["population type"].str.strip()
    selected = source_labels.str.casefold().eq(refugee_label.casefold())
    if not selected.any():
        labels = ", ".join(sorted(source_labels.unique()))
        raise ValueError(f"Refugee category {refugee_label!r} not found. Available labels: {labels}")

    # Remove exact copies before selecting columns or normalizing values.
    refugees = source.loc[selected].drop_duplicates()
    exact_duplicates = int(selected.sum()) - len(refugees)
    data = refugees.loc[:, list(RAW_COLUMNS)].rename(columns=RAW_COLUMNS)
    data = data.apply(lambda column: column.str.strip())
    data["population_type"] = refugee_label

    year = parse_year(data["year"])
    valid_year = year.notna()
    in_period = year.between(2008, 2016).fillna(False)
    missing_country = data["origin_country"].eq("") | data["host_country"].eq("")
    print(f"Selected category rows: {selected.sum():,}")
    print(f"Exact duplicates removed in selected category: {exact_duplicates:,}")
    print(f"Invalid or missing year: {(~valid_year).sum():,}")
    print(f"Valid year outside 2008–2016: {(valid_year & ~in_period).sum():,}")
    print(f"Missing origin or host in period: {(in_period & missing_country).sum():,}")

    data = data.loc[in_period & ~missing_country].copy()
    if data.empty:
        raise ValueError("No records remain for the selected category and period.")

    data["year"] = year.loc[data.index].astype("int64")
    counts = data["refugee_count"]
    missing_count = counts.str.casefold().isin(MISSING_COUNTS)
    # Accept whole counts, with properly grouped commas if present.
    valid_count = counts.str.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?")
    invalid_count = ~missing_count & ~valid_count
    data["refugee_count"] = (
        counts.where(valid_count)
        .str.replace(",", "", regex=False)
        .str.replace(r"\.0+$", "", regex=True)
        .astype("Int64")
    )
    print(f"Missing or marked counts preserved as blank: {missing_count.sum():,}")
    print(f"Invalid counts preserved as blank: {invalid_count.sum():,}")
    if invalid_count.any():
        print("Invalid count examples:", ", ".join(counts[invalid_count].unique()[:8]))

    missing_report = pd.DataFrame({"year": data["year"], "token": counts, "missing": missing_count, "invalid": invalid_count})
    print("UNHCR missing/invalid tokens by year:")
    print(missing_report.loc[missing_count | invalid_count].groupby(["year", "token"], dropna=False).size().to_string())
    data = reconcile_keys(data)
    years = sorted(set(range(2008, 2017)) - set(data["year"]))
    print("Years without retained rows:", years)
    # Large counts can represent real refugee populations. Surface them for review.
    print("\nLargest reported counts for review (retained as reported):")
    print(data.dropna(subset=["refugee_count"]).nlargest(10, "refugee_count").to_string(index=False))
    return data.sort_values(KEY)


YEARS = [str(year) for year in range(2008, 2017)]
IDENTIFIERS = ["Country Name", "Country Code", "Indicator Code"]
INDICATORS = {
    "SP.POP.TOTL": "total_population",
    "NY.GDP.PCAP.PP.KD": "gdp_per_capita_ppp",
}


def keep_countries(annual, value_name, metadata_path):
    metadata = pd.read_csv(metadata_path, dtype="string", keep_default_na=False)
    required = {"Country Code", "Region"}
    if not required.issubset(metadata.columns):
        raise ValueError(f"{metadata_path.name}: expected Country Code and Region.")
    codes = metadata["Country Code"].str.strip()
    if codes.eq("").any() or codes.duplicated().any():
        raise ValueError(f"{metadata_path.name}: country codes must be nonblank and unique.")

    countries = codes[metadata["Region"].str.strip().ne("")]
    unclassified = ~annual["country_code"].isin(codes)
    if (unclassified & annual[value_name].notna()).any():
        unknown = annual.loc[unclassified & annual[value_name].notna(), "country_code"]
        raise ValueError(f"Codes missing from country metadata with values: {sorted(unknown.unique())}.")
    keep = annual["country_code"].isin(countries)
    print(f"Excluded {annual.loc[~keep & ~unclassified, 'country_code'].nunique()} aggregate codes.")
    print(f"Excluded unlisted codes with no values: {sorted(annual.loc[unclassified, 'country_code'].unique())}.")
    return annual.loc[keep]


def clean_world_bank(path, indicator, metadata_path=None):
    value_name = INDICATORS[indicator]
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        for row in reader:
            if set(IDENTIFIERS).issubset(row):
                header_row = reader.line_num - 1
                break
            if reader.line_num >= 20:
                raise ValueError(f"{path.name}: WDI header not found in the first 20 lines.")
        else:
            raise ValueError(f"{path.name}: WDI header not found.")

    raw = pd.read_csv(path, skiprows=header_row, dtype="string", keep_default_na=False)
    missing_years = sorted(set(YEARS) - set(raw.columns))
    if missing_years:
        raise ValueError(f"{path.name}: missing year columns {missing_years}.")

    selected = raw.loc[raw["Indicator Code"].str.strip().eq(indicator), IDENTIFIERS + YEARS]
    data = selected.apply(lambda column: column.str.strip()).drop(columns="Indicator Code")
    data = data.rename(columns={"Country Name": "country_name", "Country Code": "country_code"})
    if data.empty:
        raise ValueError(f"{path.name}: no rows for indicator {indicator}.")
    if data["country_code"].eq("").any() or data["country_name"].eq("").any():
        raise ValueError(f"{path.name}: blank country name or code.")

    without_duplicates = data.drop_duplicates()
    repeated_codes = without_duplicates["country_code"].duplicated(keep=False)
    if repeated_codes.any():
        codes = without_duplicates.loc[repeated_codes, "country_code"].unique().tolist()
        raise ValueError(f"{path.name}: conflicting records for country codes {codes}.")

    annual = without_duplicates.melt(
        id_vars=["country_code", "country_name"],
        value_vars=YEARS,
        var_name="year",
        value_name=value_name,
    )
    # Preserve blanks and check unexpected tokens before any downstream join.
    values = annual[value_name]
    numeric = pd.to_numeric(values.where(values.ne("")), errors="coerce")
    invalid = values.ne("") & (numeric.isna() | ~np.isfinite(numeric))
    if indicator == "SP.POP.TOTL":
        invalid |= numeric.lt(0).fillna(False) | numeric.mod(1).ne(0).fillna(False)
        numeric = numeric.mask(invalid)
        numeric = numeric.astype("Int64")
    if indicator == "NY.GDP.PCAP.PP.KD":
        invalid |= numeric.lt(0).fillna(False)
    if invalid.any():
        examples = values.loc[invalid].unique().tolist()[:8]
        raise ValueError(f"{path.name}: {invalid.sum()} invalid values, including {examples}.")
    annual[value_name] = numeric
    annual["year"] = parse_year(annual["year"].astype("string")).astype("int64")
    print(f"{path.name}: {len(raw):,} raw rows, {len(data) - len(without_duplicates):,} exact duplicates removed.")
    print(f"{len(annual):,} entity-year rows, {numeric.isna().sum():,} missing values.")
    if metadata_path is not None:
        annual = keep_countries(annual, value_name, metadata_path)
        print(f"Kept {len(annual):,} country/economy-year rows, {annual[value_name].isna().sum():,} missing values.")
    else:
        print("Source aggregates are retained here for review before the host-country join.")
    return annual.sort_values(["country_code", "year"], ignore_index=True)


# UNHCR labels that differ from the World Bank economy names in these files.
# Keep combined territories and entities without a World Bank code unmatched.
HOST_ALIASES = {
    "Bahamas": "BHS",
    "Bolivia (Plurinational State of)": "BOL",
    "Central African Rep.": "CAF",
    "China, Hong Kong SAR": "HKG",
    "China, Macao SAR": "MAC",
    "Congo": "COG",
    "Czech Rep.": "CZE",
    "Dem. People's Rep. of Korea": "PRK",
    "Dem. Rep. of the Congo": "COD",
    "Dominican Rep.": "DOM",
    "Egypt": "EGY",
    "Gambia": "GMB",
    "Iran (Islamic Rep. of)": "IRN",
    "Kyrgyzstan": "KGZ",
    "Micronesia (Federated States of)": "FSM",
    "Nauru": "NRU",
    "Rep. of Korea": "KOR",
    "Rep. of Moldova": "MDA",
    "Saint Kitts and Nevis": "KNA",
    "Saint Lucia": "LCA",
    "Slovakia": "SVK",
    "Somalia": "SOM",
    "Swaziland": "SWZ",
    "Syrian Arab Rep.": "SYR",
    "The former Yugoslav Republic of Macedonia": "MKD",
    "Turkey": "TUR",
    "United Rep. of Tanzania": "TZA",
    "United States of America": "USA",
    "Venezuela (Bolivarian Republic of)": "VEN",
    "Yemen": "YEM",
    "Lao People's Dem. Rep.": "LAO",
    "Saint Vincent and the Grenadines": "VCT",
}
JOIN_KEY = ["country_code", "year"]


def normalize_name(name):
    plain = unicodedata.normalize("NFKD", name.casefold())
    return re.sub(r"[^a-z0-9]", "", plain)
def mapping_for(frame, label):
    mapping = frame[["country_name", "country_code"]].drop_duplicates().copy()
    mapping["normalized_name"] = mapping["country_name"].map(normalize_name)
    conflicts = mapping.groupby("normalized_name")["country_code"].nunique()
    ambiguous = set(conflicts[conflicts > 1].index) | {""}
    print(f"{label} normalized-name conflicts:")
    print(mapping[mapping.normalized_name.isin(ambiguous)].to_string(index=False))
    safe = mapping[~mapping.normalized_name.isin(ambiguous)]
    return safe.set_index("normalized_name")["country_code"].to_dict(), ambiguous


def add_iso3_columns(unhcr, population, idmc):
    unhcr = unhcr.copy()
    wb, wb_ambiguous = mapping_for(population, "World Bank")
    im, im_ambiguous = mapping_for(idmc, "IDMC")
    wb_codes = set(population.country_code)
    origin_codes = wb_codes | set(idmc.country_code)
    cross = {k for k in wb.keys() & im.keys() if wb[k] != im[k]}
    print("Cross-source normalized-name conflicts:", sorted(cross))
    for role in ("host", "origin"):
        names = unhcr[f"{role}_country"]
        norm = names.map(normalize_name)
        allowed = wb_codes if role == "host" else origin_codes
        aliases = names.map(HOST_ALIASES)
        aliases = aliases.where(aliases.isin(allowed))
        mapped = norm.map(wb).mask(norm.isin(wb_ambiguous))
        if role == "origin":
            mapped = mapped.fillna(norm.map(im)).mask(norm.isin(wb_ambiguous | im_ambiguous | cross))
        unhcr[f"{role}_iso3"] = aliases.fillna(mapped)
        print(f"{role} ISO3 matched:", unhcr[f"{role}_iso3"].notna().sum())
    return unhcr


def unmatched_report(unhcr, role):
    subset = unhcr[unhcr[f"{role}_iso3"].isna()]
    g = subset.groupby([f"{role}_country", "year"])["refugee_count"]
    report = g.sum(min_count=1).rename("reported_refugee_count").to_frame()
    report["rows"] = g.size()
    report["missing_refugee_count_rows"] = g.size() - g.count()
    print(f"Unmatched {role}: {len(subset)} rows; reported stock sum across years: {subset.refugee_count.sum(min_count=1)}")
    return report.reset_index()


def join_host_indicators(unhcr, population, gdp):
    # Preserve each origin-host-year pair instead of collapsing all origins by host.
    group_cols = ["origin_country", "origin_iso3", "host_country", "host_iso3", "year"]
    by_pair = unhcr.groupby(group_cols, dropna=False, sort=True)["refugee_count"]
    pairs = by_pair.sum(min_count=1).rename("reported_refugee_count").to_frame()
    pairs["missing_refugee_count_rows"] = by_pair.size() - by_pair.count()
    pairs = pairs.reset_index()

    # World Bank indicators describe the host country, not the origin.
    pairs["country_code"] = pairs["host_iso3"].astype("string")
    available_codes = set(population["country_code"].dropna())
    unknown_codes = set(pairs["country_code"].dropna()) - available_codes
    if unknown_codes:
        raise ValueError(f"Mapped host codes absent from World Bank population: {sorted(unknown_codes)}")
    if population[JOIN_KEY].isna().any().any() or gdp[JOIN_KEY].isna().any().any():
        raise ValueError("World Bank join keys must be populated.")

    result = pairs.merge(
        population[JOIN_KEY + ["total_population"]],
        on=JOIN_KEY, how="left", validate="many_to_one"
    ).merge(
        gdp[JOIN_KEY + ["gdp_per_capita_ppp"]],
        on=JOIN_KEY, how="left", validate="many_to_one"
    )
    if len(result) != len(pairs):
        raise ValueError("The join changed the number of origin-host-year rows.")
    economy_names = population[["country_code", "country_name"]].drop_duplicates()
    if economy_names["country_code"].duplicated().any():
        raise ValueError("World Bank economy codes must map uniquely to names.")
    result["country_name"] = result["country_code"].map(
        economy_names.set_index("country_code")["country_name"]
    )
    # Pair-level count per 1,000 host residents; not the host's total refugee rate.
    positive_population = result["total_population"].where(result["total_population"].gt(0))
    result["reported_refugees_per_1000_residents"] = (
        result["reported_refugee_count"] / positive_population * 1000
    )
    print(f"UNHCR origin-host-year rows: {len(result):,}")
    print(f"With population: {result['total_population'].notna().sum():,}")
    print(f"With GDP per capita PPP: {result['gdp_per_capita_ppp'].notna().sum():,}")
    print("Unmatched host labels:", sorted(result.loc[result["country_code"].isna(), "host_country"].unique()))
    return result


IDMC_SHEET = "1_Displacement_data"
IDMC_COLUMNS = {
    "ISO3": "country_code",
    "Name": "country_name",
    "Year": "year",
    "Conflict Stock Displacement (Raw)": "conflict_stock_people",
    "Disaster Stock Displacement (Raw)": "disaster_stock_people",
}


def clean_idmc(path):
    raw = pd.read_excel(path, sheet_name=IDMC_SHEET, dtype="string", keep_default_na=False)
    missing = sorted(set(IDMC_COLUMNS) - set(raw.columns))
    if missing:
        raise ValueError(f"{path.name}: missing IDMC columns {missing}.")
    print(f"IDMC: {len(raw):,} raw rows × {len(raw.columns)} columns.")
    unique = raw.drop_duplicates()
    print(f"IDMC: {len(raw) - len(unique):,} identical rows removed.")
    data = unique[list(IDMC_COLUMNS)].rename(columns=IDMC_COLUMNS)
    data = data.apply(lambda column: column.str.strip())
    year = parse_year(data["year"])
    if year.isna().any():
        raise ValueError(f"{path.name}: invalid or missing IDMC year.")
    in_period = year.between(2008, 2016)
    data = data.loc[in_period].copy()
    data["year"] = year.loc[in_period].astype("int64")
    if data[["country_code", "country_name"]].eq("").any().any():
        raise ValueError(f"{path.name}: missing IDMC country or territory identifier.")
    if data.duplicated(JOIN_KEY).any():
        raise ValueError(f"{path.name}: conflicting IDMC records for a country code and year.")
    expected_years = set(range(2008, 2017))
    available_years = set(data["year"])

    missing_years = sorted(expected_years - available_years)

    if missing_years:
        print("WARNING: Missing IDMC years:", missing_years)
    else:
        print("All years from 2008 to 2016 are present.")

    stock_columns = [
        "conflict_stock_people",
        "disaster_stock_people"
    ]

    for column in stock_columns:
        counts = data[column]
        number = counts.str.fullmatch(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.0+)?")
        invalid = ~counts.str.casefold().isin(MISSING_COUNTS) & ~number

        if invalid.any():
            raise ValueError(
                f"{path.name}: invalid IDMC values in {column}."
            )

        data[column] = counts.where(number).str.replace(",", "", regex=False).str.replace(r"\.0+$", "", regex=True).astype("Int64")

        print(
            f"IDMC {column}: "
            f"{data[column].notna().sum():,} reported, "
            f"{data[column].isna().sum():,} missing."
        )

    print(
        "IDMC rows with both stocks reported:",
        data[stock_columns].notna().all(axis=1).sum()
    )

    return data.sort_values(JOIN_KEY, ignore_index=True)
def join_origin_idmc(unhcr, idmc):

    # Refugees grouped by origin country and year
    g = unhcr.dropna(subset=["origin_iso3"]).groupby(["origin_iso3", "year"])["refugee_count"]
    origin_data = g.sum(min_count=1).rename("refugees_from_origin").to_frame()
    origin_data["refugee_count_rows"] = g.size()
    origin_data["missing_refugee_count_rows"] = g.size() - g.count()
    origin_data = origin_data.reset_index()

    # Merge refugee origins with internal displacement
    result = origin_data.merge(
        idmc[
            [
                "country_code",
                "year",
                "conflict_stock_people",
                "disaster_stock_people"
            ]
        ],
        left_on=["origin_iso3", "year"],
        right_on=["country_code", "year"],
        how="left",
        validate="one_to_one",
        indicator=True
    )

    print("\nUNHCR + IDMC MERGE")
    print("Origin-year rows:", len(origin_data))
    print("Matched country-year rows:",
          (result["_merge"] == "both").sum())
    print("Unmatched country-year rows:",
          (result["_merge"] == "left_only").sum())

    print("Conflict stock available:",
          result["conflict_stock_people"].notna().sum())
    print("Disaster stock available:",
          result["disaster_stock_people"].notna().sum())

    result["idmc_country_year_matched"] = result["_merge"].eq("both")
    result = result.drop(columns="_merge")

    return result

def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def project_root():
    if os.environ.get("IE421_BASE"):
        return Path(os.environ["IE421_BASE"]).expanduser().resolve()
    if "__file__" in globals():
        return Path(__file__).resolve().parent.parent
    for path in [Path.cwd(), *Path.cwd().parents]:
        if (path / "scripts").is_dir():
            return path
    raise RuntimeError("Set IE421_BASE or open the project directory.")


def verify_download(raw):
    path = raw / "download_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    required = {"UNHCR", "Population", "GDP_PPP", "IDMC"}
    if manifest.get("status") != "complete" or set(manifest.get("successful_sources", [])) != required or manifest.get("errors") != {}:
        raise ValueError("Download manifest is not complete. Run download_data.py again.")
    entries = manifest["files"]
    if len(entries) != 8 or len({x["filename"] for x in entries}) != 8:
        raise ValueError("Expected eight unique raw files in manifest.")
    for item in entries:
        name = item["filename"]
        if Path(name).name != name:
            raise ValueError("Invalid manifest filename")
        file = raw / name
        if not file.is_file() or file.stat().st_size != item["size_bytes"] or sha256_file(file) != item["sha256"]:
            raise ValueError(f"Raw file integrity check failed: {name}")
    def pick(source, pattern):
        matches = [raw / x["filename"] for x in entries if x["source"] == source and fnmatch(x["filename"], pattern)]
        if len(matches) != 1:
            raise ValueError(f"Expected one manifest file: {source}, {pattern}")
        return matches[0]
    files = {"unhcr": pick("UNHCR", "time_series.csv"), "idmc": pick("IDMC", "idmc_displacement.xlsx")}
    for key, source, indicator in [("population", "Population", "SP.POP.TOTL"), ("gdp", "GDP_PPP", "NY.GDP.PCAP.PP.KD")]:
        files[key] = pick(source, f"API_{indicator}*.csv")
        files[key + "_metadata"] = pick(source, f"Metadata_Country_API_{indicator}*.csv")
        pick(source, f"Metadata_Indicator_API_{indicator}*.csv")
    print("Download manifest and all eight files verified.")
    return files


def host_year_table(pairs):
    data = pairs.copy()
    data["host_key"] = data["host_iso3"].astype("string").fillna("unmatched:" + data["host_country"].astype("string"))
    g = data.groupby(["host_key", "year"], dropna=False)
    for col in ["total_population", "gdp_per_capita_ppp"]:
        if g[col].nunique().gt(1).any():
            raise ValueError(f"Conflicting host-year values: {col}")
    result = g["reported_refugee_count"].sum(min_count=1).to_frame()
    for col in ["host_iso3", "host_country", "country_code", "country_name", "total_population", "gdp_per_capita_ppp"]:
        result[col] = g[col].first()
    result["missing_refugee_count_rows"] = g["missing_refugee_count_rows"].sum()
    result["origin_host_rows"] = g.size()
    result["reported_refugees_per_1000_residents"] = result.reported_refugee_count / result.total_population.where(result.total_population.gt(0)) * 1000
    return result.reset_index()


def annual_coverage(idmc, integrated):
    rows = []
    for year in range(2008, 2017):
        full = idmc[idmc.year.eq(year)]
        joined = integrated[integrated.year.eq(year)]
        row = {"year": year, "idmc_country_year_rows": len(full), "integrated_origin_year_rows": len(joined), "matched_origin_year_rows": int(joined.idmc_country_year_matched.sum())}
        for col in ["conflict_stock_people", "disaster_stock_people"]:
            row[col + "_reported"] = int(full[col].notna().sum())
            row[col + "_missing"] = int(full[col].isna().sum())
            row[col + "_full_reported_sum"] = full[col].sum(min_count=1)
            row[col + "_integrated_reported_sum"] = joined[col].sum(min_count=1)
        row["idmc_only_country_year_rows"] = len(set(full.country_code) - set(joined.origin_iso3))
        rows.append(row)
    return pd.DataFrame(rows)


def write_manifest(output, payload):
    target = output / "preprocessing_manifest.json"
    with tempfile.NamedTemporaryFile(mode="w", dir=output, delete=False, encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        temp = Path(f.name)
    temp.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args, _ = parser.parse_known_args()
    base = project_root() if args.raw_dir is None or args.output_dir is None else None
    raw = (args.raw_dir or base / "data" / "raw").resolve()
    output = (args.output_dir or base / "data" / "processed").resolve()
    if raw == output:
        raise ValueError("Input and output directories must differ.")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"processed_at_utc": datetime.now(timezone.utc).isoformat(), "status": "in_progress", "files": [], "errors": {}}
    write_manifest(output, manifest)
    try:
        files = verify_download(raw)
        manifest["download_manifest_sha256"] = sha256_file(raw / "download_manifest.json")
        metadata_equal = sha256_file(files["population_metadata"]) == sha256_file(files["gdp_metadata"])
        print("World Bank country metadata byte-identical:", metadata_equal)
        manifest["world_bank_metadata_identical"] = metadata_equal
        unhcr = clean_unhcr(read_unhcr_source(files["unhcr"]), REFUGEE_LABEL)
        population = clean_world_bank(files["population"], "SP.POP.TOTL", files["population_metadata"])
        gdp = clean_world_bank(files["gdp"], "NY.GDP.PCAP.PP.KD", files["gdp_metadata"])
        idmc = clean_idmc(files["idmc"])
        unhcr = add_iso3_columns(unhcr, population, idmc)
        joined = join_host_indicators(unhcr, population, gdp)
        host = host_year_table(joined)
        origin_idmc = join_origin_idmc(unhcr, idmc)
        coverage = annual_coverage(idmc, origin_idmc)
        g = unhcr.groupby("year")["refugee_count"]
        missing = g.size().rename("rows").to_frame()
        missing["missing_rows"] = g.size() - g.count()
        missing["missing_pct"] = missing.missing_rows / missing.rows * 100
        missing["reported_refugee_count"] = g.sum(min_count=1)
        print(missing.to_string())
        print(coverage.to_string(index=False))
        print("Disaster stock coverage before 2019 is limited; missing is not zero. Integrated origin-year data are not global IDMC totals.")
        outputs = {"unhcr_clean.csv": unhcr, "worldbank_population_clean.csv": population, "worldbank_gdp_clean.csv": gdp, "idmc_clean.csv": idmc, "unhcr_world_bank_origin_host_year.csv": joined, "unhcr_idmc_origin_year.csv": origin_idmc, "unhcr_world_bank_host_year.csv": host, "unmatched_origin_report.csv": unmatched_report(unhcr, "origin"), "unmatched_host_report.csv": unmatched_report(unhcr, "host"), "unhcr_missing_by_year.csv": missing.reset_index(), "idmc_coverage_by_year.csv": coverage}
        with tempfile.TemporaryDirectory(dir=output) as directory:
            stage = Path(directory)
            entries = []
            for name, table in outputs.items():
                target = stage / name
                table.to_csv(target, index=False)
                entries.append({"filename": name, "size_bytes": target.stat().st_size, "sha256": sha256_file(target), "rows": len(table), "columns": len(table.columns)})
            if sha256_file(raw / "download_manifest.json") != manifest["download_manifest_sha256"]:
                raise ValueError("Download manifest changed during preprocessing.")
            verify_download(raw)
            for name in outputs:
                (stage / name).replace(output / name)
                print(f"Saved {name}: {len(outputs[name]):,} rows")
        manifest.update(status="complete", files=entries)
        write_manifest(output, manifest)
    except BaseException as error:
        manifest.update(status="failed", files=[], errors={"preprocessing": str(error)})
        write_manifest(output, manifest)
        raise


if __name__ == "__main__":
    main()
