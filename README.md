# IE 421 - Data Science for Engineers Term Project 

## The Global Refugee Landscape: Origins, Hosts, and Internal Displacement
Refugee movements around the world and the forced displacement of people do not occur at the same level everywhere. While some countries receive a significant number of refugees, others stand out as the regions from which refugees depart most frequently. This distribution can vary over time depending on changing political, social, and economic conditions.

While preparing this project, we combined various data sources, including United Nations refugee data, World Bank statistics on population and GDP per capita based on purchasing power parity, and the IDMC’s reports on internal displacement. Using these data, we analyze the relationships between refugee and displacement statistics and the economic conditions and population sizes of host countries between 2008 and 2016. We also examine the main factors leading to the internal displacement of people within their own countries. Through different data visualization techniques, we explore historical trends, geographical differences, and patterns of displacement across countries.

Ultimately, this project aims to provide a better understanding of global refugee and forced displacement dynamics, highlight differences and imbalances among countries, and provide meaningful insights into the challenges faced by different regions while emphasizing the human dimension behind these statistical findings and observed inequalities.


## Group Members
Ece Özkanlı (123203036) · Sıla Doğan (122203077) · Yağmur Battal (123203104)


## Files 
- `data/`: Contains the seven cleaned and combined CSV files used in our analysis. Raw datasets are downloaded into `data/raw/` during processing but are not uploaded to GitHub. Data quality reports are generated during preprocessing. More details about the datasets are provided in `data/README.md`.
- `scripts/`: Contains the Python scripts used to download, clean, explore, and visualize the data. `download_data.py`: Downloads the raw datasets from UNHCR, the World Bank, and IDMC. `preprocess.py`: Cleans and combines the datasets, standardizes country codes, calculates new variables, and generates data quality reports. `eda.ipynb`: Explores the datasets, checks missing values and duplicates, examines distributions, and analyzes relationships between variables. `figures.py`: Generates all six final figures used on our project website.
  
- `visuals/`: Static and interactive figures used on our project website.

**Figure 1.** A grouped bar chart compares annual reported refugee counts from the five main countries of origin.

**Figure 2.** A line chart tracks total conflict-related internal displacement across the five main countries of origin.

**Figure 3.** A heatmap shows how reported refugee counts changed across the five main host countries from 2008 to 2016.

**Figure 4.** A box plot compares the number of reported refugees per 1,000 residents across the five host countries.

**Figure 5.** An interactive bubble chart compares GDP per capita and reported refugees per 1,000 residents, with bubble size representing population.

**Figure 6.** An interactive 3D globe maps reported refugees per 1,000 residents by country and year.
- `index.html`: The homepage for our GitHub Pages site.
- `PROPOSAL.md`, `AI_USAGE.md`: Our project proposal and AI usage statement.
- `requirements.txt`: The Python packages required to run our scripts.
- `.github/`: Contains the automated repository checks.

## How to run
```
pip install -r requirements.txt
python scripts/download_data.py
python scripts/preprocess_data.py
python scripts/eda_notebook.ipynb
python scripts/figures.py
```

## Key findings
- By 2016, Türkiye had become the largest refugee-hosting country among the five hosts examined, with approximately 2.87 million reported refugees.
- Jordan recorded the highest median of approximately 68 reported refugees per 1,000 residents among the five host countries over 2008–2016, highlighting the importance of population size in refugee-hosting comparisons.
- Conflict-related internal displacement across the five main countries of origin increased by approximately 133%, from 6.6 million in 2012 to 15.4 million in 2015, highlighting the growing scale of displacement within national borders.

## Hosting
GitHub Page: [git over it repository](https://github.com/BILGI-IE-421/ie421-2026-2027-1-termproject-git-over-it)

Website: [The Global Refugee Landscape: Origins, Hosts, and Internal Displacement](https://bilgi-ie-421.github.io/ie421-2026-2027-1-termproject-git-over-it/)
