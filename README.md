# Revenue Leak Detector

This is a Python project that reads synthetic dental claims data and identifies possible revenue leaks that may need follow-up.

The tool analyzes sample patient and claim data, generates category-specific CSV reports, creates an executive summary, and provides a local Streamlit dashboard for reviewing current and historical analysis runs.

This repository includes AI-generated synthetic sample CSV files so the project can be tested without using real patient or claims data.

## Use Case

Revenue Leak Detector is designed to help identify dental claims and patient balances that may need follow-up. It analyzes CSV exports and creates prioritized reports for overdue balances, denied claims, pending insurance claims, appealed claims, and other possible revenue leaks.

## Technical Highlights

- Built a modular Python workflow for CSV validation, rule-based detection, report generation, and dashboard display
- Added automated tests for unit-level logic and full workflow behavior
- Used Streamlit to create a local dashboard for non-technical users
- Added identifier masking and synthetic-data boundaries to avoid unsafe healthcare-data assumptions

## Current Features

- Supports configurable run settings through `user_config/run_config.json`, with optional command-line overrides
- Reads patient and claim data from a CSV file
- Detects revenue leaks based on multiple reporting categories
- Scores flagged claims by risk level to help prioritize follow-up
- Includes recommended follow-up actions and priority reasons for each flagged claim to support workflow prioritization
- Identifies invalid rows and generates a validation error report for invalid CSV rows while continuing to generate reports with valid rows
- Generates and exports the detected results to separate CSV files for each revenue leak category and one CSV file for all combined revenue leaks
- Prints a terminal summary and saves an executive summary text file with:
  - Claim counts by category
  - Total unique claims flagged
  - Total unique revenue at risk
  - List of reports created
  - A comparison trend summary when run with the `--compare` command
  - A breakdown summary highlighting top payers, top providers, and top procedures
  - A plan that highlights top priority actions based on the highest risk claims
- Supports optional identifier masking mode to mask patient and claim identifiers in generated reports
- Supports flexible column mapping for alternate CSV header names
- Provides user-friendly error handling for missing files, missing columns, invalid dates, and invalid money values
- Includes automated testing for full workflow, data loading, revenue leak logic, recommended actions, trend comparison, breakdown summaries, identifier masking, and summary calculations
- Includes a local Streamlit dashboard with CSV upload, optional comparison upload, identifier masking toggle, summary metrics, report tabs, validation results, combined report preview, and downloadable outputs
- Timestamped run history for preserving previous analysis outputs
- Saved input snapshots for reproducible historical comparisons
- Previous-run comparison option in the dashboard
- Run History view for reviewing and downloading past reports
- Export-all ZIP download for current and historical analysis runs


## Local Dashboard

The project includes a local Streamlit dashboard.

The dashboard supports two main views:

- **New Analysis** — upload or select input files, adjust rule settings, run the analysis, view charts, review the action worklist, and download reports.
- **Run History** — review previous analysis runs, open prior executive summaries, search historical runs, and download past reports.

The comparison options include using the included sample comparison file, uploading a comparison CSV, or comparing the current run against a previous saved run.

The dashboard allows a user to:

- Upload an input dental claims CSV
- Optionally upload a comparison CSV for trend reporting
- Run the analysis using included sample data or uploaded CSV files
- Enable identifier masking mode with a checkbox
- Adjust rule thresholds for overdue balances, large balances, aging claims, and risk scoring before running the analysis
- View summary metric cards
- View the executive summary
- Preview the combined revenue leak report
- Review validation warnings
- Download all generated reports
- Filter the combined report by risk level, claim status, category, payer, provider, balance range, and search text
- View dashboard charts for risk levels, revenue leak categories, payers, and providers

The dashboard runs locally and does not upload data to a cloud service.

To start the dashboard:

```bash
python -m streamlit run app.py
```

Then upload a CSV file through the browser interface.

## Dashboard Preview

### Upload screen

![Dashboard upload screen](docs/images/dashboard_upload.png)

### Executive summary, configurable rules, and metrics

![Dashboard summary preview](docs/images/dashboard_executive_summary.png)

### Combined report preview

![Combined report preview](docs/images/combined_report_preview.png)

### Dashboard charts

![Combined report preview](docs/images/dashboard_charts.png)

## Flexible Column Mapping

The script can recognize multiple possible header names for required CSV fields. For example, the service date column can be named `service_date`, `last_service_date`, `date_of_service`, or `DOS`.

This makes the tool more flexible for CSV files that use different naming conventions.

## Run History

Each analysis run is saved to a timestamped folder under `output/runs/`. This prevents reports from being overwritten and allows previous analyses to be reviewed later.

Each run folder may include:

- `source_input.csv` — a saved snapshot of the input file used for that run
- `source_compare.csv` — a saved snapshot of the comparison file, when provided
- `executive_summary.txt`
- `combined_revenue_leak_report.csv`
- category-specific CSV reports
- `validation_errors.csv`, when validation issues are found
- `run_metadata.json`

The dashboard includes a Run History view where previous runs can be reviewed, searched, opened, and downloaded.

## Trend Comparison Summary

When run in comparison mode, the tool compares two CSV files and summarizes changes in flagged claims and revenue risk exposure.

There will be a trend comparison summary added to the executive summary along with the total summary of the input file.

The trend comparison summary compares the input file against another CSV file and shows new flagged claims, resolved claims, revenue risk increases, revenue risk decreases, and net change in revenue risk exposure.

## Previous-Run Comparison

The dashboard can compare a new analysis against a previous saved run.

When this option is selected, the app uses the previous run’s saved `source_input.csv` snapshot as the comparison file. This avoids requiring the user to manually download and re-upload an older report.

This feature is intended for comparing one claims export against a prior claims export to identify:

- newly flagged claims
- resolved claims
- increases in revenue at risk
- decreases in revenue at risk
- net change in revenue risk exposure

> Note: Previous-run comparison requires a saved `source_input.csv` snapshot. Runs created before input snapshots were added may appear in Run History but may not be available as comparison options.

## Breakdown Summary

The breakdown summary is printed on the executive summary to highlight top payers, providers, and procedures.

Currently, the breakdown summary shows the top payer by denied insurance balance, top provider by total revenue at risk, and the top procedure type by total revenue at risk.

The breakdown summary is a useful tool for providing management insight and answering business questions.

## Recommended Action Plan

The recommended action plan reviews unique flagged claims, groups them by risk level, and highlights the claims that should be worked first.

It shows the most common recommended action, the largest single claim at risk, and the top 5 priority claims. This helps turn the analysis from a static report into a practical follow-up worklist.

## Validation Report

If the input CSV contains invalid rows, the script creates a `validation_errors.csv` file in the current run’s timestamped output folder.

The validation report includes the row number, field name, invalid value, and error message. Invalid rows are skipped, and revenue reports are generated using the valid rows only.

Examples of validation issues include invalid date values, invalid money values, and missing required row values.

## Identifier Masking Mode

The tool includes an optional identifier masking mode that replaces patient IDs and claim IDs with generic labels in generated reports.

This feature is intended for demo and portfolio use only. It should not be interpreted as HIPAA de-identification. HIPAA de-identification involves specific methods such as Safe Harbor or Expert Determination, and this project does not claim to perform or certify either method.

This project is intended for synthetic, sample, or already-masked data.

## Revenue Leak Categories

- Patient balances overdue 60 days
- Total balances over $1,000
- Denied/rejected insurance claims
- Old submitted insurance claims
- Pending insurance claims
- Unresolved appealed claims

## Risk Scoring

Flagged claims are assigned a risk level to help prioritize follow-up. Risk levels are included in the category-specific reports, the combined revenue leak report, the terminal summary, and the executive summary.

Risk levels currently include:

- Low
- Medium
- High
- Critical
  
## Project Structure

```text
revenue_leak_project/
  app.py
  README.md
  pytest.ini
  requirements.txt
  data/
    sample_dental_claims.csv
    sample_dental_claims_2.csv
  docs/
    example_executive_summary.md
    images/
      combined_report_preview.png
      dashboard_charts.png
      dashboard_executive_summary.png
      dashboard_upload.png
      downloads_tabs.png
  output/
    runs/
      <run_id>/
        source_input.csv
        source_compare.csv
        executive_summary.txt
        combined_revenue_leak_report.csv
        run_metadata.json
  src/
    action_plan.py
    action_recommendations.py
    breakdowns.py
    config.py
    data_loader.py
    deidentification.py
    leak_categories.py
    main.py
    path_utils.py
    report_writer.py
    rules.py
    run_history.py
    summary.py
    trend_comparison.py
    workflow.py
  tests/
    test_action_recommendations.py
    test_breakdowns.py
    test_data_loader.py
    test_deidentification.py
    test_full_workflow.py
    test_leak_categories.py
    test_path_utils.py
    test_summary.py
    test_trend_comparison.py
    test_workflow.py
  user_config/
    rules.json
    run_config.json

## How to Run

To run with default settings in `user_config/run_config.json`:

```bash
python src/main.py
```

To run with a specific CSV file:

```bash
python src/main.py --input data/csv_file_name.csv 
```

To generate a trend comparison summary:

```bash
python src/main.py --input data/csv_file_name.csv --compare data/other_csv_file_name.csv
```

To run with identifier masking mode:

```bash
python src/main.py --input data/csv_file_name.csv --deidentify
```

To run with a different configuration file:

```bash
python src/main.py --config user_config/run_config.json
```

- The script will print a business report summary to the terminal and create multiple CSV, text, and metadata outputs in a timestamped folder under `output/runs/`.

To run the local dashboard:

```bash
python -m streamlit run app.py
```

## Run Configuration

The project includes a `user_config/run_config.json` file for default run settings.

Example:

```json
{
  "input_file": "data/sample_dental_claims.csv",
  "compare_file": null,
  "deidentify": false,
  "rules_file": "user_config/rules.json"
}
```

The `input_file` value controls which CSV file is analyzed by default. 

The `deidentify` value controls whether patient and claim identifiers are masked in generated reports.

The `compare_file` value can be used to provide a default comparison CSV for trend reporting.

Command-line arguments can override these defaults for a single run.

## Generated Outputs

Each analysis run creates a timestamped folder under `output/runs/` so previous reports are preserved instead of overwritten.

A typical run folder may include:

- `source_input.csv`, which saves a snapshot of the input file used for the run
- `source_compare.csv`, which saves a snapshot of the comparison file when one is provided
- Category-specific CSV reports for each revenue leak type
- `combined_revenue_leak_report.csv`, which combines all flagged claims into one file
- `validation_errors.csv`, which lists invalid rows that were skipped
- `executive_summary.txt`, which saves the analysis summary in a business-readable text file
- `run_metadata.json`, which records run timestamp, input file, comparison file, validation counts, masking mode, rule settings, output folder, and reports created

The local dashboard provides download buttons for the current run’s generated reports, including category-specific CSV reports, the combined report, validation report, executive summary, and run metadata file when available.

The dashboard also includes a Run History view where previous runs can be reviewed, searched, opened, and downloaded.

The dashboard can also export an entire run folder as a ZIP file for easier sharing or archival.

See [`docs/example_executive_summary.md`](docs/example_executive_summary.md) for an example executive summary.

## Dependencies

This project currently uses `pytest`, `pandas`, and `streamlit`.

Install project dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running Tests

This project uses `pytest` for automated testing.

Run the test suite from the project folder:

```bash
python -m pytest
```

The tests currently check full workflow, CSV parsing, flexible column mapping, revenue leak category logic, summary calculations, identifier masking, recommended actions, trend comparison, and breakdown summaries.

## Input CSV Format

The input CSV should contain claim-level rows with the following required fields:

| Field | Description |
|---|---|
| patient_id | Unique patient identifier |
| claim_id | Unique claim identifier |
| service_date | Date of service in `YYYY-MM-DD` format |
| patient_balance | Amount owed by the patient |
| insurance_balance | Amount owed by insurance |
| total_balance | Total outstanding balance |
| claim_status | Current claim status |

### Optional Fields

The following fields are optional, but enable richer breakdown reporting:

| Field | Description |
|---|---|
| payer | Insurance payer name |
| provider | Rendering provider name |
| procedure_code_description | Procedure code or procedure description |
| location | Office or clinic location, if available |

## Supported Column Aliases

The script can recognize alternate header names, such as:

| Standard Field | Supported Examples |
|---|---|
| patient_id | `patient_id`, `Patient ID`, `patient_number`, `account_number` |
| claim_id | `claim_id`, `Claim ID`, `claim_number`, `encounter_id` |
| service_date | `service_date`, `last_service_date`, `date_of_service`, `DOS` |
| patient_balance | `patient_balance`, `Patient Balance`, `amount_due`, `patient_due` |
| insurance_balance | `insurance_balance`, `Insurance Balance`, `insurance_due` |
| total_balance | `total_balance`, `Total Balance`, `balance`, `outstanding_balance` |
| claim_status | `claim_status`, `Claim Status`, `status` |
| payer | `payer`, `payer_name`, `insurance_payer` |
| provider | `provider`, `provider_name`, `rendering_provider` |
| procedure_code_description | `procedure_code_description`, `procedure_code`, `procedure`, `procedure_description` |
| location | `location`, `office_location`, `clinic_location` |

## Privacy and Data Notice

This project is intended for synthetic, sample, or already-masked data only. Do not commit real patient data, claim exports, or other sensitive health information to Git.

Optional identifier masking mode masks patient and claim identifiers in generated reports for demo purposes. This should not be treated as a legal determination that real health data has been de-identified.

## Limitations

- The tool currently analyzes CSV files only.
- Date values are expected in `YYYY-MM-DD` format.
- Risk scoring rules are simple rule-based thresholds.
- This is a local prototype and does not connect directly to practice management systems.
- The tool does not claim HIPAA compliance.
- Revenue leak rules are simple configurable heuristics, not machine learning or billing-policy validation.
- Sample data is synthetic and does not represent real claim outcomes.

## Roadmap

Planned improvements:

- Add rule presets such as conservative, standard, and aggressive follow-up settings
- Add a data quality summary for missing fields, invalid values, and file-level issues
- Add an export-all option for downloading a complete run folder as a ZIP file
- Expand risk scoring rules with more configurable business logic
- Improve dashboard usability for larger claim files

## Sample Data Notice

The CSV files in the `data/` folder are AI-generated synthetic sample files created for demonstration and testing purposes.

They do not contain real patient information, real claim records, or real insurance data. This project should only be used with synthetic, sample, or properly masked data.

## False Positive Notice

This tool identifies possible revenue leak candidates based on claim status, balances, days past service, and configurable rule thresholds.

A flagged claim is not guaranteed to represent an actual revenue leak. Some claims may have valid business explanations, such as payment plans, recent payer activity, internal holds, corrected claims in progress, or data that is incomplete or outdated.

The output should be reviewed by a qualified user before any operational, billing, or financial decisions are made.

## Important Notes
- This project uses fake sample patient data for current testing. Real patient data should not be committed to Git.
- `user_config/run_config.json` should point to synthetic, sample, or masked data only.
- Files in the `output/` folder are generated and should not be committed to Git.
- Identifier masking mode masks patient and claim identifiers for demo purposes. It should not be treated as a legal determination that real health data has been de-identified.
- File paths are handled relative to the project folder, so the script does not depend on a specific user directory.
- If invalid rows are found, revenue reports are generated from valid rows only.

Copyright © 2026 Bailey White. All rights reserved.

This project is shared publicly as a portfolio and demonstration project. No license is currently granted for commercial reuse.