# Data card

This project uses four datasets from three sources: UNHCR refugee data (Dataset 1), World Bank population and GDP per capita (PPP) data (Datasets 2 and 3), and IDMC internal displacement data (Dataset 4).

Three combined datasets (Datasets 5–7) were created to analyze refugee distribution, the economic and demographic conditions of host countries, and internal displacement. All datasets were cleaned and prepared for the 2008–2016 analysis period. 

## Dataset 1: UNHCR Refugee Data (time_series.csv)
- **Source and URL:** United Nations High Commissioner for Refugees (UNHCR), <https://www.kaggle.com/datasets/unitednations/refugee-data> (file time_series.csv).
- **License:** [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/)
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 1951–2016 (raw); 2008–2016 (analysis period), one row per origin–host–year combination after cleaning.
- **Size:** 298,441 rows × 5 columns (raw); 49,798 rows × 7 columns (cleaned).
- **Columns used:** year (reporting year), host_country (country hosting refugees), origin_country (country of refugee origin), population_type (refugee population category), refugee_count (number of refugees, people), host_iso3 (three-letter code of the host country), origin_iso3 (three-letter code of the origin country).
- **Known issues:** The original dataset contains 4,208 values marked with an asterisk (*), which were treated as missing refugee counts. After filtering and cleaning the data, 2,054 missing values remain, all from 2016. This means that 30.11% of the records for that year do not have a reported refugee count. We also found some duplicate records and inconsistencies in country names. In the cleaned dataset, 2,409 records are still missing origin country codes, while 168 records have no host country code.
- **Cleaning decisions and why:** Selected only Refugees (incl. refugee-like situations) between 2008 and 2016 to match our research questions. Standardized column names and data types. Removed nine exact duplicates and combined repeated Serbia and Kosovo records from 2014 to avoid double counting. Kept missing values as missing instead of replacing them with zero. Kept valid zero and high refugee counts because they may represent real observations. Added ISO3 country codes to combine the datasets and kept records without matching country codes to avoid losing data.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py

## Dataset 2: World Bank Population (SP.POP.TOTL)
- **Source and URL:** World Bank, Population, total (SP.POP.TOTL), <https://data.worldbank.org/indicator/SP.POP.TOTL>. 
- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 1960–2025 (raw); 2008–2016 (analysis period), one row per country or economy and year after cleaning.
- **Size:** 266 rows × 71 columns (raw); 1,953 rows × 4 columns (cleaned).
- **Columns used:** country_code (three-letter country or economy code), country_name (name of the country or economy), year (reporting year), total_population (total population, people).
- **Known issues:** The original dataset has nine missing population values for the years included in our analysis. It also contains regional and income group data, an extra empty column, and separate columns for each year. During cleaning, we removed the regional and income group entries and excluded the empty column. We also changed the format by turning the year columns into rows. In the final dataset, there are no missing values in the columns we use for our analysis.
- **Cleaning decisions and why:** Selected the period 2008–2016 to match our research questions. Removed regional and income groups to focus on individual countries and economies. Excluded the unclassified entry with no population values during the selected period. Converted year columns into rows to make the dataset easier to combine with other datasets. Standardized column names and data types. Kept country codes for dataset matching and checked that each country–year combination appears only once.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py

## Dataset 3: World Bank GDP per Capita PPP (NY.GDP.PCAP.PP.KD)
- **Source and URL:** World Bank, GDP per capita, PPP (NY.GDP.PCAP.PP.KD),(https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD) 
- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 1960–2025 (raw year columns); 2008–2016 (analysis period), one row per country or economy and year after cleaning.
- **Size:** 266 rows × 71 columns (raw); 1,953 rows × 4 columns (cleaned).
- **Columns used:** country_code (three-letter country or economy code), country_name (name of the country or economy), year (reporting year), gdp_per_capita_ppp (GDP per capita adjusted for purchasing power parity, measured in constant international dollars).
- **Known issues:** The raw dataset contains 177 missing GDP values within the analysis period. It also includes regional and income groups, an extra empty column, and GDP values stored in separate year columns. After cleaning, 168 missing GDP values remain, representing 8.60% of the records. There are no duplicate country–year records.
- **Cleaning decisions and why:**  Selected the period 2008–2016 to match our research questions. Removed regional and income groups to focus on individual countries and economies. Excluded the unclassified entry with no GDP values during the selected period. Converted year columns into rows to make the dataset easier to combine with other datasets. Standardized column names and data types. Kept missing GDP values as missing instead of replacing them with zero. Kept country codes for dataset matching and checked that each country–year combination appears only once.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py

## Dataset 4: IDMC – Global Internal Displacement Database (GIDD)
- **Source and URL:** Internal Displacement Monitoring Centre (IDMC), <https://www.internal-displacement.org/database/displacement-data/> (file idmc_displacement.xlsx, sheet 1_Displacement_data). 
- **License:** [Creative Commons Attribution-NonCommercial 4.0 International] (CC BY-NC 4.0)
- **Date accessed:** 18 November 2026
- **Time range and granularity:**  2008–2025 (raw); 2008–2016 (analysis period), one row per country or territory and year after cleaning.
- **Size:**  2,503 rows × 11 columns (raw sheet); 1,125 rows × 5 columns (cleaned).
- **Columns used:** country_code (three-letter country or territory code), country_name (name of the country or territory), year (reporting year), conflict_stock_people (number of people internally displaced due to conflict at the end of the year), disaster_stock_people (number of people internally displaced due to disasters at the end of the year).
- **Known issues:** The cleaned dataset contains 689 missing conflict stock values and 932 missing disaster stock values. Data availability varies across countries and years, especially for disaster displacement. Stock values represent people living in internal displacement at the end of each year, not new displacement movements. 
- **Cleaning decisions and why:** Selected the period 2008–2016 to match our research questions. Kept only country identifiers, year, and conflict and disaster stock values to focus on internally displaced people. Kept missing values as missing instead of replacing them with zero to avoid misleading results. Kept country codes for dataset matching and checked that each country–year combination appears only once.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py

- ## Dataset 5: Combined UNHCR and World Bank Dataset – Origin–Host–Year (unhcr_world_bank_origin_host_year.csv)
- **Source and URL:** Derived from UNHCR Refugee Data (https://www.kaggle.com/datasets/unitednations/refugee-data), World Bank Population (https://data.worldbank.org/indicator/SP.POP.TOTL) and World Bank GDP per Capita, PPP (https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD). 
- **License:** Subject to the original source licenses: UNHCR (CC BY-SA 4.0) and World Bank (CC BY 4.0).
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 2008–2016, one row per origin–host–year combination.
- **Size:** 49,798 rows × 12 columns.
- **Columns used:** origin_country, origin_iso3 (origin country code), host_country, host_iso3 (host country code), year, reported_refugee_count, missing_refugee_count_rows, country_code (World Bank country code), country_name (World Bank country name), total_population, gdp_per_capita_ppp, reported_refugees_per_1000_residents.
- **Known issues:** The dataset contains 2,409 missing origin country codes, 168 missing host country codes and 2,054 missing refugee counts. All missing refugee counts occur in 2016. Population and GDP values are repeated across different origin records for the same host country.
- **Cleaning decisions and why:** Combined UNHCR records with World Bank population and GDP data using left joins based on host country codes and year. Calculated reported refugees per 1,000 residents by dividing the reported refugee count by the host population and multiplying by 1,000. Calculated this measure only when a positive population value was available. Preserved missing values instead of replacing them with zero.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py. The output is saved as data/processed/unhcr_world_bank_origin_host_year.csv

- ## Dataset 6: Combined UNHCR and World Bank Dataset – Host–Year (unhcr_world_bank_host_year.csv)
- **Source and URL:** Derived from UNHCR Refugee Data (https://www.kaggle.com/datasets/unitednations/refugee-data), World Bank Population (https://data.worldbank.org/indicator/SP.POP.TOTL) and World Bank GDP per Capita, PPP (https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD) through Dataset 5. 
- **License:** Subject to the original source licenses: UNHCR (CC BY-SA 4.0) and World Bank (CC BY 4.0).
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 2008–2016, one row per host identifier and year.
- **Size:** 1,532 rows × 12 columns.
- **Columns used:** host_key (host identifier), year, reported_refugee_count, host_iso3, host_country, country_code (World Bank country code), country_name (World Bank country name), total_population, gdp_per_capita_ppp, missing_refugee_count_rows, origin_host_rows (number of underlying origin–host records), reported_refugees_per_1000_residents.
- **Known issues:** Some host countries have missing country codes, population or GDP values. Missing refugee counts may result in incomplete annual totals. Refugee rates cannot be calculated when population values are missing or non-positive. 
- **Cleaning decisions and why:** Grouped Dataset 5 by host country and year to calculate total reported refugee counts. Used country names when codes were missing. Kept population and GDP values only once to avoid double counting. Recalculated refugees per 1,000 residents using the aggregated refugee counts. Preserved missing values instead of replacing them with zero.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py. The output is saved as data/processed/unhcr_world_bank_host_year.csv.

- ## Dataset 7: Combined UNHCR and IDMC Dataset – Origin–Year (unhcr_idmc_origin_year.csv)
- **Source and URL:** Derived from UNHCR Refugee Data (https://www.kaggle.com/datasets/unitednations/refugee-data) and IDMC Global Internal Displacement Database (https://www.internal-displacement.org/database/displacement-data/).
- **License:** Subject to the original source licenses: UNHCR (CC BY-SA 4.0) and IDMC (CC BY-NC 4.0).
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 2008–2016, one row per identified origin country and year.
- **Size:** 1,751 rows × 9 columns.
- **Columns used:** origin_iso3, year, refugees_from_origin, refugee_count_rows (number of underlying refugee records), missing_refugee_count_rows, country_code (IDMC country code), conflict_stock_people, disaster_stock_people, idmc_country_year_matched.
- **Known issues:** Of the 1,751 records, 1,072 matched IDMC data and 679 remained unmatched. There are 1,345 missing conflict stock values and 1,563 missing disaster stock values. Missing data limits comparisons, especially for disaster displacement.
- **Cleaning decisions and why:** Excluded 2,409 UNHCR records without origin country codes to avoid incorrect matches. Grouped refugee counts by origin country and year. Combined UNHCR and IDMC data using a left join based on country codes and year.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py. The output is saved as data/processed/unhcr_idmc_origin_year.csv.

