import sys
from pathlib import Path
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR / "src"
sys.path.append(str(SRC_DIR))

from path_utils import ensure_path_inside_directory
from workflow import run_revenue_leak_analysis
from run_history import list_run_history
from export_utils import build_zip_bytes, list_files_in_directory

UPLOAD_DIR = BASE_DIR / "output" / "dashboard_uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_INPUT_PATH = BASE_DIR / "data" / "sample_dental_claims.csv"
SAMPLE_COMPARE_PATH = BASE_DIR / "data" / "sample_dental_claims_2.csv"

INPUT_SAMPLE = "Use included sample data"
INPUT_UPLOAD = "Upload my own CSV"

COMPARE_NONE = "No comparison file"
COMPARE_SAMPLE = "Use included comparison sample"
COMPARE_UPLOAD = "Upload comparison CSV"
COMPARE_HISTORY = "Compare against previous run"

def save_uploaded_file(uploaded_file, file_name):
    safe_file_name = Path(file_name).name
    file_path = UPLOAD_DIR / safe_file_name

    file_path = ensure_path_inside_directory(file_path, UPLOAD_DIR)

    with open(file_path, "wb") as file:
        file.write(uploaded_file.getbuffer())

    return file_path

def get_mime_type(file_path):
    file_path = Path(file_path)

    if file_path.suffix == ".csv":
        return "text/csv"
    if file_path.suffix == ".txt":
        return "text/plain"
    if file_path.suffix == ".json":
        return "application/json"

    return "application/octet-stream"

def display_download_button(file_path, label=None):
    file_path = Path(file_path)

    if file_path.exists():
        st.download_button(
            label=label or f"Download {file_path.name}",
            data=file_path.read_bytes(),
            file_name=file_path.name,
            mime=get_mime_type(file_path),
            key=f"download_{file_path.name}"
        )

def display_run_zip_download_button(run_dir, run_id, key_prefix):
    run_dir = Path(run_dir)

    if not run_dir.exists():
        st.warning("Run folder was not found.")
        return

    run_files = list_files_in_directory(run_dir)

    if not run_files:
        st.info("No files are available to export.")
        return

    zip_bytes = build_zip_bytes(
        run_files,
        root_dir=run_dir
    )

    st.download_button(
        label="Download Full Run ZIP",
        data=zip_bytes,
        file_name=f"{run_id}.zip",
        mime="application/zip",
        key=f"{key_prefix}_{run_id}"
    )

CATEGORY_LABELS = {
    "balances_overdue_past_60_days": "Patient balances overdue 60 days",
    "balances_over_1000": "Balances over $1,000",
    "denied_insurance_claims": "Denied insurance claims",
    "old_submitted_claims": "Old submitted claims",
    "pending_insurance_claims": "Pending insurance claims",
    "unresolved_appealed_claims": "Unresolved appealed claims",
}


def get_unique_claims_df(combined_df):
    if "patient_id" in combined_df.columns and "claim_id" in combined_df.columns:
        return combined_df.drop_duplicates(
            subset=["patient_id", "claim_id"]
        ).copy()

    return combined_df.copy()


def prepare_chart_dataframe(combined_df):
    chart_df = combined_df.copy()

    money_columns = [
        "patient_balance",
        "insurance_balance",
        "total_balance",
    ]

    for column in money_columns:
        if column in chart_df.columns:
            chart_df[column] = pd.to_numeric(
                chart_df[column],
                errors="coerce"
            ).fillna(0)

    return chart_df


def render_dashboard_charts(combined_df):
    chart_df = prepare_chart_dataframe(combined_df)
    unique_claims_df = get_unique_claims_df(chart_df)

    st.subheader("Revenue Leak Charts")

    st.caption(
        "Charts are based on the combined revenue leak report. "
        "Category totals may overlap because one claim can appear in multiple categories."
    )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("#### Unique claims by risk level")

        if "risk_level" in unique_claims_df.columns:
            risk_summary = (
                unique_claims_df["risk_level"]
                .fillna("unknown")
                .astype(str)
                .str.title()
                .value_counts()
                .rename_axis("Risk level")
                .reset_index(name="Claim count")
            )

            st.bar_chart(
                risk_summary,
                x="Risk level",
                y="Claim count",
                use_container_width=True
            )
        else:
            st.info("Risk level data is not available.")

    with chart_col2:
        st.markdown("#### Revenue at risk by category")

        if "category_type" in chart_df.columns and "total_balance" in chart_df.columns:
            category_summary = (
                chart_df
                .assign(
                    category_label=chart_df["category_type"].map(CATEGORY_LABELS).fillna(
                        chart_df["category_type"]
                    )
                )
                .groupby("category_label", as_index=False)["total_balance"]
                .sum()
                .sort_values("total_balance", ascending=False)
                .rename(columns={
                    "category_label": "Category",
                    "total_balance": "Revenue at risk"
                })
            )

            st.bar_chart(
                category_summary,
                x="Category",
                y="Revenue at risk",
                use_container_width=True
            )
        else:
            st.info("Category revenue data is not available.")

    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        st.markdown("#### Top payers by denied insurance balance")

        if (
            "payer" in chart_df.columns
            and "insurance_balance" in chart_df.columns
            and "category_type" in chart_df.columns
        ):
            denied_df = chart_df[
                chart_df["category_type"] == "denied_insurance_claims"
            ]

            payer_summary = (
                denied_df
                .groupby("payer", as_index=False)["insurance_balance"]
                .sum()
                .sort_values("insurance_balance", ascending=False)
                .head(10)
                .rename(columns={
                    "payer": "Payer",
                    "insurance_balance": "Denied insurance balance"
                })
            )

            if not payer_summary.empty:
                st.bar_chart(
                    payer_summary,
                    x="Payer",
                    y="Denied insurance balance",
                    use_container_width=True
                )
            else:
                st.info("No denied insurance payer data is available.")
        else:
            st.info("Payer or denied insurance balance data is not available.")

    with chart_col4:
        st.markdown("#### Top providers by revenue at risk")

        if "provider" in unique_claims_df.columns and "total_balance" in unique_claims_df.columns:
            provider_summary = (
                unique_claims_df
                .groupby("provider", as_index=False)["total_balance"]
                .sum()
                .sort_values("total_balance", ascending=False)
                .head(10)
                .rename(columns={
                    "provider": "Provider",
                    "total_balance": "Revenue at risk"
                })
            )

            if not provider_summary.empty:
                st.bar_chart(
                    provider_summary,
                    x="Provider",
                    y="Revenue at risk",
                    use_container_width=True
                )
            else:
                st.info("No provider data is available.")
        else:
            st.info("Provider revenue data is not available.")

RISK_SCORE = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
}


def build_action_worklist(combined_df):
    worklist_df = combined_df.copy()

    if "patient_id" not in worklist_df.columns or "claim_id" not in worklist_df.columns:
        return pd.DataFrame()

    if "total_balance" in worklist_df.columns:
        worklist_df["total_balance"] = pd.to_numeric(
            worklist_df["total_balance"],
            errors="coerce"
        ).fillna(0)

    if "days_past" in worklist_df.columns:
        worklist_df["days_past"] = pd.to_numeric(
            worklist_df["days_past"],
            errors="coerce"
        ).fillna(0)

    if "risk_level" in worklist_df.columns:
        worklist_df["risk_level_normalized"] = (
            worklist_df["risk_level"]
            .fillna("")
            .astype(str)
            .str.lower()
        )

        worklist_df["risk_score"] = worklist_df["risk_level_normalized"].map(
            RISK_SCORE
        ).fillna(0)
    else:
        worklist_df["risk_score"] = 0

    sort_columns = [
        "risk_score",
        "total_balance",
        "days_past",
    ]

    existing_sort_columns = [
        column
        for column in sort_columns
        if column in worklist_df.columns
    ]

    worklist_df = worklist_df.sort_values(
        existing_sort_columns,
        ascending=False
    )

    worklist_df = worklist_df.drop_duplicates(
        subset=["patient_id", "claim_id"],
        keep="first"
    )

    if "category_type" in worklist_df.columns:
        worklist_df["category"] = worklist_df["category_type"].map(
            CATEGORY_LABELS
        ).fillna(worklist_df["category_type"])

    return worklist_df

def render_run_history():
    st.subheader("Run History")

    run_history = list_run_history()

    if not run_history:
        st.info("No previous runs found.")
        return

    history_df = pd.DataFrame(run_history)

    search_text = st.text_input(
        "Search run history",
        placeholder="Search run ID, input file, comparison file, timestamp...",
        key="run_history_search"
    )

    if search_text:
        searchable_columns = [
            "run_id",
            "run_timestamp",
            "input_file",
            "comparison_file",
            "total_claims_flagged",
            "total_revenue_at_risk",
        ]

        existing_searchable_columns = [
            column
            for column in searchable_columns
            if column in history_df.columns
        ]

        search_mask = history_df[existing_searchable_columns].astype(str).apply(
            lambda row: row.str.contains(
                search_text,
                case=False,
                na=False
            ).any(),
            axis=1
        )

        history_df = history_df[search_mask]

        run_history = [
            run
            for run in run_history
            if run["run_id"] in set(history_df["run_id"])
        ]

    if history_df.empty:
        st.info("No matching runs found.")
        return

    display_columns = [
        "run_id",
        "run_timestamp",
        "input_file",
        "comparison_file",
        "total_claims_flagged",
        "total_revenue_at_risk",
        "validation_errors",
        "identifier_masking_enabled",
    ]

    existing_display_columns = [
        column
        for column in display_columns
        if column in history_df.columns
    ]

    st.dataframe(
        history_df[existing_display_columns],
        use_container_width=True
    )

    selected_run_id = st.selectbox(
        "View previous run",
        [run["run_id"] for run in run_history],
        key="run_history_selected_run"
    )

    selected_run = next(
        run
        for run in run_history
        if run["run_id"] == selected_run_id
    )

    run_dir = Path(selected_run["run_dir"])

    if not run_dir.is_absolute():
        run_dir = BASE_DIR / run_dir

    executive_summary_path = run_dir / "executive_summary.txt"

    if executive_summary_path.exists():
        st.markdown("### Executive Summary")
        st.text(executive_summary_path.read_text(encoding="utf-8"))

    st.markdown("### Downloads")

    if not run_dir.exists():
        st.warning("Run folder was not found.")
        return

    display_run_zip_download_button(
        run_dir=run_dir,
        run_id=selected_run_id,
        key_prefix="download_history_run_zip"
    )

    st.divider()

    for file_path in sorted(run_dir.iterdir()):
        if file_path.is_file():
            display_download_button(
                file_path,
                f"Download {file_path.name}"
            )

st.set_page_config(
    page_title="Revenue Leak Detector",
    layout="wide"
)

st.title("Revenue Leak Detector")
st.write("Upload a dental claims CSV to identify possible revenue leaks.")

main_view = st.segmented_control(
    "Main view",
    [
        "New Analysis",
        "Run History",
    ],
    default="New Analysis",
    key="main_view"
)

if main_view == "Run History":
    render_run_history()
    st.stop()

if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = None

with st.sidebar:
    st.header("Run Settings")

    input_source = st.radio(
        "Input source",
        [
            INPUT_SAMPLE,
            INPUT_UPLOAD,
        ],
        key="input_source"
    )

    uploaded_file = None

    if input_source == INPUT_UPLOAD:
        uploaded_file = st.file_uploader(
            "Upload input CSV",
            type=["csv"],
            key="input_file"
        )
    else:
        st.info("Using included sample file: data/sample_dental_claims.csv")

    st.divider()

    compare_source = st.radio(
        "Comparison source",
        [
            COMPARE_NONE,
            COMPARE_SAMPLE,
            COMPARE_UPLOAD,
            COMPARE_HISTORY
        ],
        key="compare_source"
    )

    selected_previous_run = None

    if compare_source == COMPARE_HISTORY:
        run_history = list_run_history()

        runs_with_snapshots = [
            run
            for run in run_history
            if run.get("input_snapshot_path")
        ]

        comparison_search_text = st.text_input(
            "Search previous runs",
            placeholder="Search run ID, input file, timestamp...",
            key="comparison_previous_run_search"
        )

        if comparison_search_text:
            runs_with_snapshots = [
                run
                for run in runs_with_snapshots
                if comparison_search_text.lower() in str(run).lower()
            ]

        if not runs_with_snapshots:
            st.info("No previous runs with saved input snapshots are available.")
        else:
            selected_run_id = st.selectbox(
                "Previous run",
                [run["run_id"] for run in runs_with_snapshots],
                key="comparison_previous_run"
            )

            selected_previous_run = next(
                run
                for run in runs_with_snapshots
                if run["run_id"] == selected_run_id
            )

    compare_file = None

    if compare_source == COMPARE_UPLOAD:
        compare_file = st.file_uploader(
            "Upload comparison CSV",
            type=["csv"],
            key="compare_file"
        )
    elif compare_source == COMPARE_SAMPLE:
        st.info("Using included comparison file: data/sample_dental_claims_2.csv")

    deidentify = st.checkbox(
        "Mask patient and claim identifiers",
        value=False
    )

    with st.expander("Rule Settings"):
        patient_overdue_days = st.number_input(
            "Patient balance overdue days",
            min_value=1,
            max_value=365,
            value=60,
            step=1,
        )

        large_balance_threshold = st.number_input(
            "Large balance threshold",
            min_value=0.0,
            max_value=100000.0,
            value=1000.0,
            step=50.0,
        )

        old_submitted_days = st.number_input(
            "Old submitted claim days",
            min_value=1,
            max_value=365,
            value=60,
            step=1,
        )

        pending_insurance_days = st.number_input(
            "Pending insurance claim days",
            min_value=1,
            max_value=365,
            value=60,
            step=1,
        )

        st.markdown("#### Risk Scoring")

        medium_balance_threshold = st.number_input(
            "Medium risk balance threshold",
            min_value=0.0,
            max_value=100000.0,
            value=750.0,
            step=50.0,
        )

        high_balance_threshold = st.number_input(
            "High risk balance threshold",
            min_value=0.0,
            max_value=100000.0,
            value=1500.0,
            step=50.0,
        )

        critical_balance_threshold = st.number_input(
            "Critical risk balance threshold",
            min_value=0.0,
            max_value=100000.0,
            value=3000.0,
            step=50.0,
        )

        medium_days_past = st.number_input(
            "Medium risk days past service",
            min_value=1,
            max_value=365,
            value=90,
            step=1,
        )

        high_days_past = st.number_input(
            "High risk days past service",
            min_value=1,
            max_value=365,
            value=180,
            step=1,
        )

        critical_days_past = st.number_input(
            "Critical risk days past service",
            min_value=1,
            max_value=365,
            value=240,
            step=1,
        )

    run_analysis = st.button("Run Analysis")

input_ready = (
    input_source == INPUT_SAMPLE
    or uploaded_file is not None
)

compare_ready = (
    compare_source != COMPARE_UPLOAD
    or compare_file is not None
)

if compare_source == COMPARE_HISTORY:
    compare_ready = selected_previous_run is not None

if not input_ready:
    st.info("Choose the included sample data or upload an input CSV file to begin.")

elif not compare_ready:
    if compare_source == COMPARE_HISTORY:
        st.info("Choose a previous run with a saved input snapshot, or choose a different comparison option.")
    else:
        st.info("Upload a comparison CSV file or choose a different comparison option.")

elif run_analysis:
    if input_source == INPUT_SAMPLE:
        input_path = SAMPLE_INPUT_PATH
    else:
        input_path = save_uploaded_file(uploaded_file, "dashboard_input.csv")

    compare_path = None

    if compare_source == COMPARE_SAMPLE:
        compare_path = SAMPLE_COMPARE_PATH

    elif compare_source == COMPARE_UPLOAD:
        compare_path = save_uploaded_file(compare_file, "dashboard_compare.csv")

    elif compare_source == COMPARE_HISTORY:
        compare_path = Path(selected_previous_run["input_snapshot_path"])

        if not compare_path.is_absolute():
            compare_path = BASE_DIR / compare_path

    dashboard_rules = {
        "patient_overdue_days": patient_overdue_days,
        "large_balance_threshold": large_balance_threshold,
        "old_submitted_days": old_submitted_days,
        "pending_insurance_days": pending_insurance_days,
        "medium_balance_threshold": medium_balance_threshold,
        "medium_days_past": medium_days_past,
        "high_balance_threshold": high_balance_threshold,
        "high_days_past": high_days_past,
        "critical_balance_threshold": critical_balance_threshold,
        "critical_days_past": critical_days_past,
    }

    results = run_revenue_leak_analysis(
        input_path=input_path,
        compare_path=compare_path,
        mask_identifiers=deidentify,
        rules=dashboard_rules,
    )

    if not results["success"]:
        st.session_state.analysis_results = None
        st.error(results["message"])
    else:
        st.session_state.analysis_results = results
        st.success(results["message"])

results = st.session_state.analysis_results

if results is not None:
    metric_col1, metric_col2, metric_col3 = st.columns(3)

    metric_col1.metric("Unique Claims Flagged", results["total_claims_flagged"])
    metric_col2.metric("Revenue at Risk", results["total_revenue_at_risk"])
    metric_col3.metric("Validation Errors", results["total_validation_errors"])

    selected_view = st.segmented_control(
        "Report view",
        [
            "Executive Summary",
            "Combined Report",
            "Charts",
            "Action Worklist",
            "Validation",
            "Downloads",
        ],
        default="Executive Summary",
        label_visibility="collapsed",
        key="selected_report_view"
    )

    if selected_view == "Executive Summary":
        st.subheader("Executive Summary")
        st.text("\n".join(results["summary_lines"]))

    elif selected_view == "Combined Report":
        st.subheader("Combined Revenue Leak Report")

        combined_report_path = results["combined_report_path"]

        if combined_report_path.exists():
            combined_df = pd.read_csv(combined_report_path)

            filtered_df = combined_df.copy()

            if "total_balance" in filtered_df.columns:
                filtered_df["total_balance"] = pd.to_numeric(
                    filtered_df["total_balance"],
                    errors="coerce"
                ).fillna(0)

            st.markdown("### Filters")

            filter_col1, filter_col2, filter_col3 = st.columns(3)

            with filter_col1:
                if "risk_level" in combined_df.columns:
                    selected_risk_levels = st.multiselect(
                        "Risk level",
                        sorted(combined_df["risk_level"].dropna().astype(str).unique())
                    )

                    if selected_risk_levels:
                        filtered_df = filtered_df[
                            filtered_df["risk_level"].astype(str).isin(selected_risk_levels)
                        ]

                if "claim_status" in combined_df.columns:
                    selected_claim_statuses = st.multiselect(
                        "Claim status",
                        sorted(combined_df["claim_status"].dropna().astype(str).unique())
                    )

                    if selected_claim_statuses:
                        filtered_df = filtered_df[
                            filtered_df["claim_status"].astype(str).isin(selected_claim_statuses)
                        ]

            with filter_col2:
                if "category_type" in combined_df.columns:
                    selected_categories = st.multiselect(
                        "Revenue leak category",
                        sorted(combined_df["category_type"].dropna().astype(str).unique())
                    )

                    if selected_categories:
                        filtered_df = filtered_df[
                            filtered_df["category_type"].astype(str).isin(selected_categories)
                        ]

                if "payer" in combined_df.columns:
                    selected_payers = st.multiselect(
                        "Payer",
                        sorted(combined_df["payer"].dropna().astype(str).unique())
                    )

                    if selected_payers:
                        filtered_df = filtered_df[
                            filtered_df["payer"].astype(str).isin(selected_payers)
                        ]

            with filter_col3:
                if "provider" in combined_df.columns:
                    selected_providers = st.multiselect(
                        "Provider",
                        sorted(combined_df["provider"].dropna().astype(str).unique())
                    )

                    if selected_providers:
                        filtered_df = filtered_df[
                            filtered_df["provider"].astype(str).isin(selected_providers)
                        ]

                if "total_balance" in combined_df.columns:
                    min_balance = float(combined_df["total_balance"].min())
                    max_balance = float(combined_df["total_balance"].max())

                    if min_balance < max_balance:
                        selected_balance_range = st.slider(
                            "Total balance range",
                            min_value=min_balance,
                            max_value=max_balance,
                            value=(min_balance, max_balance),
                            step=50.0
                        )

                        filtered_df = filtered_df[
                            (filtered_df["total_balance"] >= selected_balance_range[0])
                            & (filtered_df["total_balance"] <= selected_balance_range[1])
                            ]

            search_text = st.text_input(
                "Search combined report",
                placeholder="Search patient ID, claim ID, payer, provider, procedure, action..."
            )

            if search_text:
                searchable_columns = [
                    "patient_id",
                    "claim_id",
                    "payer",
                    "provider",
                    "procedure_code_description",
                    "recommended_action",
                    "priority_reason",
                    "category_statement",
                ]

                existing_searchable_columns = [
                    column
                    for column in searchable_columns
                    if column in filtered_df.columns
                ]

                search_mask = filtered_df[existing_searchable_columns].astype(str).apply(
                    lambda row: row.str.contains(
                        search_text,
                        case=False,
                        na=False
                    ).any(),
                    axis=1
                )

                filtered_df = filtered_df[search_mask]

            st.markdown("### Filtered Results")

            st.caption(
                f"Showing {len(filtered_df)} of {len(combined_df)} combined report rows."
            )

            st.dataframe(filtered_df, use_container_width=True)

            filtered_csv = filtered_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                label="Download Filtered Combined Report",
                data=filtered_csv,
                file_name="filtered_combined_revenue_leak_report.csv",
                mime="text/csv"
            )

        else:
            st.warning("Combined report was not found.")

    elif selected_view == "Charts":
        combined_report_path = results["combined_report_path"]

        if combined_report_path.exists():
            combined_df = pd.read_csv(combined_report_path)
            render_dashboard_charts(combined_df)
        else:
            st.warning("Combined report was not found.")

    elif selected_view == "Action Worklist":
        st.subheader("Action Worklist")

        combined_report_path = results["combined_report_path"]

        if combined_report_path.exists():
            combined_df = pd.read_csv(combined_report_path)
            action_df = build_action_worklist(combined_df)

            if action_df.empty:
                st.info("No action worklist rows are available.")
            else:
                st.caption(
                    "This worklist deduplicates claims from the combined report and sorts them by risk, balance, and days past service."
                )

                metric_col1, metric_col2, metric_col3 = st.columns(3)

                critical_high_count = 0

                if "risk_level_normalized" in action_df.columns:
                    critical_high_count = len(
                        action_df[
                            action_df["risk_level_normalized"].isin(["critical", "high"])
                        ]
                    )

                total_action_balance = 0

                if "total_balance" in action_df.columns:
                    total_action_balance = action_df["total_balance"].sum()

                metric_col1.metric("Unique Claims", len(action_df))
                metric_col2.metric("Critical / High Risk", critical_high_count)
                metric_col3.metric("Total Balance", f"${total_action_balance:,.2f}")

                filtered_action_df = action_df.copy()

                st.markdown("### Filters")

                filter_col1, filter_col2, filter_col3 = st.columns(3)

                with filter_col1:
                    if "risk_level" in filtered_action_df.columns:
                        selected_risks = st.multiselect(
                            "Risk level",
                            sorted(filtered_action_df["risk_level"].dropna().astype(str).unique()),
                            key="action_worklist_risk_filter"
                        )

                        if selected_risks:
                            filtered_action_df = filtered_action_df[
                                filtered_action_df["risk_level"].astype(str).isin(selected_risks)
                            ]

                with filter_col2:
                    if "recommended_action" in filtered_action_df.columns:
                        selected_actions = st.multiselect(
                            "Recommended action",
                            sorted(filtered_action_df["recommended_action"].dropna().astype(str).unique()),
                            key="action_worklist_action_filter"
                        )

                        if selected_actions:
                            filtered_action_df = filtered_action_df[
                                filtered_action_df["recommended_action"].astype(str).isin(selected_actions)
                            ]

                with filter_col3:
                    if "payer" in filtered_action_df.columns:
                        selected_payers = st.multiselect(
                            "Payer",
                            sorted(filtered_action_df["payer"].dropna().astype(str).unique()),
                            key="action_worklist_payer_filter"
                        )

                        if selected_payers:
                            filtered_action_df = filtered_action_df[
                                filtered_action_df["payer"].astype(str).isin(selected_payers)
                            ]

                search_text = st.text_input(
                    "Search action worklist",
                    placeholder="Search claim ID, payer, provider, action, or reason...",
                    key="action_worklist_search"
                )

                if search_text:
                    searchable_columns = [
                        "patient_id",
                        "claim_id",
                        "payer",
                        "provider",
                        "category",
                        "recommended_action",
                        "priority_reason",
                    ]

                    existing_searchable_columns = [
                        column
                        for column in searchable_columns
                        if column in filtered_action_df.columns
                    ]

                    search_mask = filtered_action_df[existing_searchable_columns].astype(str).apply(
                        lambda row: row.str.contains(
                            search_text,
                            case=False,
                            na=False
                        ).any(),
                        axis=1
                    )

                    filtered_action_df = filtered_action_df[search_mask]

                display_columns = [
                    "risk_level",
                    "claim_id",
                    "patient_id",
                    "payer",
                    "provider",
                    "category",
                    "days_past",
                    "total_balance",
                    "recommended_action",
                    "priority_reason",
                ]

                existing_display_columns = [
                    column
                    for column in display_columns
                    if column in filtered_action_df.columns
                ]

                display_df = filtered_action_df[existing_display_columns].copy()

                st.markdown("### Priority Claims")

                st.caption(
                    f"Showing {len(display_df)} of {len(action_df)} unique claim(s)."
                )

                st.dataframe(display_df, use_container_width=True)

                action_csv = display_df.to_csv(index=False).encode("utf-8")

                st.download_button(
                    label="Download Action Worklist",
                    data=action_csv,
                    file_name="action_worklist.csv",
                    mime="text/csv",
                    key="download_action_worklist"
                )

        else:
            st.warning("Combined report was not found.")

    elif selected_view == "Validation":
        st.subheader("Validation Results")

        if results["validation_errors"]:
            st.warning(
                f"{len(results['validation_errors'])} validation error(s) found in the input file."
            )
            input_validation_df = pd.DataFrame(results["validation_errors"])
            st.dataframe(input_validation_df, use_container_width=True)
        else:
            st.success("No validation errors found in the input file.")

        if results["has_compare_file"]:
            st.subheader("Comparison File Validation")

            if results["compare_validation_errors"]:
                st.warning(
                    f"{len(results['compare_validation_errors'])} validation error(s) found in the comparison file."
                )
                compare_validation_df = pd.DataFrame(results["compare_validation_errors"])
                st.dataframe(compare_validation_df, use_container_width=True)
            else:
                st.success("No validation errors found in the comparison file.")


    elif selected_view == "Downloads":

        st.subheader("Downloads")

        if results.get("run_dir") and results.get("run_id"):
            display_run_zip_download_button(
                run_dir=results["run_dir"],
                run_id=results["run_id"],
                key_prefix="download_current_run_zip"
            )

        st.divider()

        downloadable_paths = []

        if results["executive_summary_path"]:
            downloadable_paths.append(Path(results["executive_summary_path"]))

        for output_path in results["output_paths"]:
            downloadable_paths.append(Path(output_path))

        # Remove duplicates while preserving order

        unique_downloadable_paths = []

        seen_paths = set()

        for file_path in downloadable_paths:

            normalized_path = str(file_path.resolve())

            if normalized_path not in seen_paths:
                seen_paths.add(normalized_path)

                unique_downloadable_paths.append(file_path)

        if not unique_downloadable_paths:

            st.info("No generated reports are available for download.")


        else:

            for file_path in unique_downloadable_paths:

                if file_path.exists():
                    relative_path = str(file_path.relative_to(BASE_DIR)).replace("\\", "/")

                    file_col, button_col = st.columns([3, 2])

                    with file_col:
                        st.write(f"`{relative_path}`")

                    with button_col:
                        display_download_button(

                            file_path,

                            f"Download {file_path.name}"

                        )