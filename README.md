# Lightspeed Feedback Pipeline

This repository contains the code for my solution to the Lightspeed feedback pipeline take-home assignment. The goal of this project is to create a data pipeline that ingests customer feedback data, processes it, and provides insights to help improve customer satisfaction.


## Setup Instructions
1. **Run generate_data.py**: This script generates synthetic data for merchants, app reviews and support tickets, simulating the kind of data that might be collected in a real-world scenario. The generated data is saved as CSV files in the `dbt_lightspeed_takehome/seeds/` directory.
2. **Run dbt build**: Navigate to the `dbt_lightspeed_takehome` directory, then run `dbt build`. This command executes the dbt models to transform the raw data into a unified customer feedback table, which can then be used for analysis and insights generation. It also runs tests to ensure data quality and consistency. The dbt models are designed to clean and normalize the data, making it easier to analyze and derive insights from customer feedback.
3. **Run the Streamlit app locally**: This app provides a user-friendly interface to explore the insights generated from the customer feedback data. You can run it using the command `streamlit run streamlit.py` from the root directory of the project.




## Notes:
Pour les erreurs, donner deux exemples: un qui est attendu et corrigé par le SQL, l'autre qui est flaggé par un test.


Mentionner qu'une version plus avancée pourrait lier les tickets aux reviews laissées par un même client pendant une même période, afin de mieux comprendre les problèmes rencontrés par les clients et leur impact sur la satisfaction globale.



La gestion des hallucinations inclue la température à 0 et un flag for human review quand le LLM est incertain.



TODO:
run a second LLM step to normalize themes into higher-level issue clusters."