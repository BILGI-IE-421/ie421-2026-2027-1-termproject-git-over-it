# Data card

This project uses four datasets from three sources: UNHCR refugee data (Dataset 1), World Bank population and GDP per capita data (Datasets 2 and 3), and IDMC internal displacement data (Dataset 4). 

## Dataset 1: UNHCR Refugee Data (time_series.csv)
- **Source and URL:** United Nations High Commissioner for Refugees (UNHCR), <https://www.kaggle.com/datasets/unitednations/refugee-data> (file time_series.csv).
- **License:** [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/)
- **Date accessed:** 18 November 2026
- **Time range and granularity:** 1951–2016 (raw); 2008–2016 (analysis period), one row per origin–host–year combination after cleaning.
- **Size:** 298,441 rows × 5 columns (raw); 49,798 rows × 7 columns (cleaned).
- **Columns used:** year (reporting year), host_country (country hosting refugees), origin_country (country of refugee origin), population_type (refugee population category), refugee_count (number of refugees, people), host_iso3 (three-letter code of the host country), origin_iso3 (three-letter code of the origin country).
- **Known issues:** The original dataset contains 4,208 values marked with an asterisk (*), which indicate missing refugee counts. After filtering and cleaning the data, 2,054 missing values remain, all from 2016. This means that 30.11% of the records for that year do not have a reported refugee count. We also found some duplicate records and inconsistencies in country names. In the cleaned dataset, 2,409 records are still missing origin country codes, while 168 records have no host country code.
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
- **Source and URL:** World Bank, World Development Indicators,(https://data.worldbank.org/indicator/NY.GDP.PCAP.PP.KD) 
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
- **License:** [Creative Commons Attribution-NonCommercial-ShareAlike 3.0 IGO (CC BY-NC-SA 3.0 IGO)](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/)
- **Date accessed:** 18 November 2026
- **Time range and granularity:**  2008–2025 (raw); 2008–2016 (analysis period), one row per country or territory and year after cleaning.
- **Size:**  2,503 rows × 11 columns (raw sheet); 1,125 rows × 5 columns (cleaned).
- **Columns used:** country_code (three-letter country or territory code), country_name (name of the country or territory), year (reporting year), conflict_stock_people (number of people internally displaced due to conflict at the end of the year), disaster_stock_people (number of people internally displaced due to disasters at the end of the year).
- **Known issues:** The cleaned dataset contains 689 missing conflict stock values and 932 missing disaster stock values. Data availability varies across countries and years, especially for disaster displacement. Stock values represent people living in internal displacement at the end of each year, not new displacement movements. 
- **Cleaning decisions and why:** Selected the period 2008–2016 to match our research questions. Kept only country identifiers, year, and conflict and disaster stock values to focus on internally displaced people. Kept missing values as missing instead of replacing them with zero to avoid misleading results. Kept country codes for dataset matching and checked that each country–year combination appears only once.
- **How to regenerate:** python scripts/download_data.py && python scripts/preprocess.py


