# Lightspeed Feedback Pipeline

This repository contains the code for my solution to the Lightspeed feedback pipeline take-home assignment.


## Setup Instructions
1. **Configure a virtual environment**: It is recommended to use a virtual environment to manage dependencies. You can create one using `python -m venv venv` and activate it with `source venv/bin/activate` on Unix or `venv\Scripts\activate` on Windows.
2. **Install dependencies**: Run `pip install -r requirements.txt` to install the necessary Python libraries for the project, including dbt and Streamlit.
3. **Set DBT_PROFILES_DIR**: Run `export DBT_PROFILES_DIR=$(pwd)/dbt_lightspeed_takehome` on Unix or `set DBT_PROFILES_DIR=%cd%\dbt_lightspeed_takehome` on Windows to set the environment variable that points to the dbt profiles directory.
4. **Configure dbt profile**: Update the `profiles.yml` file in the `dbt_lightspeed_takehome` directory with the appropriate connection details for your data warehouse. This file contains the configuration for connecting to your data warehouse, including credentials and connection parameters. Make sure to replace the placeholders with your actual connection details.
5. **Create .streamlit/secrets.toml**: Create a `secrets.toml` file in the `.streamlit/` directory by copying `secrets.example.toml`. In the file, define GEMINI_API_KEY and GCP_PROJECT.
6. **Run generate_data.py**: This script generates synthetic data for merchants, app reviews and support tickets. The generated data is saved as CSV files in the `dbt_lightspeed_takehome/seeds/` directory.
7. **Run dbt build**: Navigate to the `dbt_lightspeed_takehome` directory, then run `dbt build`. This command executes the dbt models to transform the raw data into a unified customer feedback table, which can then be used for analysis and insights generation. It also runs tests to ensure data quality and consistency. The dbt models are designed to clean and normalize the data, making it easier to analyze and derive insights from customer feedback.
8. **Run the Streamlit app locally**: This app provides a user-friendly interface to explore the insights generated from the customer feedback data. You can run it using the command `streamlit run streamlit.py` from the root directory of the project.


## Documentation

### Data Sources and Assumptions
Three synthetic data sources:
1. **Merchants**: Contains information about merchants, including their ID, name, and industry. This could be obtained from an internal database or CRM system.
2. **App Reviews**: Contains customer reviews of the app, including the review ID, merchant ID, review text, rating, and timestamp. This data could be sourced from app stores.
3. **Support Tickets**: Contains information about support tickets submitted by customers, including the ticket ID, merchant ID, issue description, resolution status, and timestamp. This data could be sourced from a customer support platform.

Slight variations in data types, formats and naming conventions have been introduced to simulate real-world data inconsistencies and challenges.

### Pipeline Architecture
Screenshot from the generated dbt DAG:
![dbt DAG](pipeline_screenshot.png)

An additional processing step is done in the Streamlit app, where a second LLM step is run to normalize themes into higher-level issue clusters.
Tables prefixed with "src_" are raw data tables, while tables prefixed with "stg_" are staging tables where data is cleaned, normalized and typified. Tables prefixed with "fct_" are fact tables where data from multiple sources is combined to create a unified view for analysis and insights generation.

### Usage of AI/LLM
LLMs are used in scenarios where rigid logic cannot be applied, which in this case is the extraction of themes and evaluation of priority from unstructured text data. Another use case which is often appreciated by end users is the ability to translate natural language queries into SQL, which is also supported in the Streamlit app.

### Data Quality and Testing

dbt's native features have been used to ensure data quality and consistency throughout the pipeline. Automated test are run every time the tables are updated. They check for issues such as missing values, duplicates, and referential integrity. For example, a test checks that there are no reviews without a corresponding merchant, and another test checks that all support tickets have a valid resolution status. In addition, tests on AI outputs have been implemented to ensure that they respect the expected value ranges.

![dbt tests](dbt_tests_examples.png)
![dbt tests](dbt_tests_examples2.png)
