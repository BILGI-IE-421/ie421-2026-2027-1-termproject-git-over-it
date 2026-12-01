# IE 421 - Data Science for Engineers Term Project 

## The Global Refugee Landscape: Origins, Hosts, and Internal Displacement
Refugee movements around the world and the forced displacement of people do not occur at the same level everywhere.While some countries receive a significant numbers of refugees, others stand out as the regions from which refugees depart most frequently, and this distribution can vary over time. 

While preparing this project, we combined various data sources, including United Nations refugee data, World Bank statistics on GDP per capita based on population and purchasing power parity, and the IDMC’s reports on internal displacement. Using these datas, we analyze the relationships between refugee and displacement statistics and the economic conditions and population sizes of host countries. We also examine the main factors leading to the internal displacement of people within their own countries.

Ultimately, this project aims to a better understanding of global migration dynamics, highlight differences and imbalances among countries, and provide meaningful insights into the challenges faced by different regions.


## Group Members
Ece Özkanlı (123203036) · Sıla Doğan (122203077) · Yağmur Battal (123203104)


## Files 
- `data/`: Contains the six cleaned and merged CSV files used in our analysis. Raw datasets are downloaded into `/content/IE421/data/raw/` during processing but are not uploaded to GitHub. More details about the datasets are provided in `data/README.md`.
`data/README.md`.
- `scripts/`: Contains the Python scripts used to download, clean, explore, and visualize the data. `download_data.py`: Downloads the raw datasets from UNHCR, the World Bank, and IDMC. `preprocess_data.py`: Cleans and prepares the datasets for analysis, including standardizing country codes. `eda_notebook.ipynb`: Explores the UNHCR dataset, checks missing values, compares refugee-hosting and refugee-origin countries, and creates a heatmap and grouped bar chart.
  
- `visuals/`: Static and interactive figures used on our project website.

  **Figure 1.** A heatmap shows how refugee counts changed across the five main host countries from 2008 to 2016.

  **Figure 2.** A grouped bar chart compares annual refugee counts from the five main countries of origin.

  **Figure 3.** A box plot compares the number of reported refugees per 1,000 residents across the five host countries.

  **Figure 4.** A line chart tracks total conflict-related internal displacement across the five main countries of origin.

  **Figure 5.** An interactive bubble chart compares GDP per capita and reported refugees per 1,000 residents, with bubble size representing population.

  **Figure 6.** An interactive 3D globe maps reported refugees per 1,000 residents by country and year.
- `index.html`: The homepage for our GitHub Pages site.
- `PROPOSAL.md`, `AI_USAGE.md`: Your proposal and your AI usage statement.
- `requirements.txt`: The Python packages required to run our scripts.
- `.github/`: The automatic repository check. Leave it as it is.

## How to run
```
pip install -r requirements.txt
python scripts/download_data.py
python scripts/preprocess_data.py
python scripts/eda_notebook.ipynb
python scripts/figures.py
```

## Key findings
- By 2016, Türkiye was hosting about 2.87 million refugees, the most among the five host countries we compared.
- Relative to its population, Jordan stood out among the five hosts, with the highest median of about 68 reported refugees per 1,000 residents over 2008–2016.
- Across the five main countries of origin in our study, the number of people reported as internally displaced by conflict more than doubled, rising from 6.6 million in 2012 to 15.4 million in 2015.

## Hosting
GitHub Page: [git over it repository](https://github.com/BILGI-IE-421/ie421-2026-2027-1-termproject-git-over-it)

Website: [The Global Refugee Landscape: Origins, Hosts, and Internal Displacement](https://bilgi-ie-421.github.io/ie421-2026-2027-1-termproject-git-over-it/)
