Salary Analysis in the Data Market

📄 About the Project
This project presents a detailed exploratory analysis of salaries in the data market. The main goal is to investigate the salary distribution and understand how determining factors — such as seniority level, employment type, location and company size — influence the compensation of professionals in the field.

This notebook is an excellent starting point for anyone looking to understand salary trends and the factors that shape compensation in the growing field of data.

## 🚀 How to Run the Dashboard

The project includes an interactive Streamlit dashboard (`app.py`) that consumes the cleaned dataset `dados-imersao-final.csv` (local version, no network dependency).

1. Install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. Run the dashboard:

```bash
streamlit run app.py
```

To run the automated tests (app execution check and data contract), after installing the project dependencies:

```bash
pip install -r requirements-dev.txt
pytest
```

📓 Notebook Contents
The analysis was structured in clear steps, from import to the visualization of insights:

Loading and Initial Data Inspection:

Import of the salary dataset.

Initial check of the structure, data types and general information about the dataset.

Data Cleaning and Preparation:

Column Renaming: The columns were translated to Brazilian Portuguese for clarity.

Category Translation: The values in the senioridade, contrato, remoto and tamanho_empresa columns were standardized and translated.

Missing Value Treatment: Removal of records with null data to ensure the quality of the analysis.

Data Type Conversion: Adjustment of the ano and salario columns to the correct numeric types.

Exploratory Analysis and Visualization:

Overall Salary Distribution: Visualization of the salary distribution in USD through histograms and boxplots.

Analysis by Seniority: Investigation of the mean and dispersion of salaries across the different seniority levels (Entry-level, Mid-level, Senior, Executive).

Analysis by Work Type: Pie chart showing the proportion of each contract mode (full-time, part-time, etc.).

Data Scientist Salaries by Country: Comparative analysis of the average salary for the Data Scientist role in different countries, presented in bar charts and an interactive choropleth map.

Export of the Cleaned Data:

The final DataFrame, after the entire cleaning and treatment process, is exported to a new CSV file, ready for future analyses.

🛠️ Tools Used
The following Python libraries were used to carry out this project:

Pandas: For data manipulation and analysis.

Matplotlib and Seaborn: For creating static charts and statistical visualizations.

Plotly Express: For creating interactive visualizations, such as the choropleth map.

pycountry: For converting country codes (ISO 2 to ISO 3), enabling geographic plotting.
