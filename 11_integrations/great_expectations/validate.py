import html
from pathlib import Path

import great_expectations as gx

from datasets import DATASETS
from suites import SUITES

PROJECT_ROOT = Path(__file__).resolve().parent
REPORTS_DIR = PROJECT_ROOT / "reports"
SOURCE_NAME = "urban_analytics"


def build_suite(context, suite_name):
    suite = gx.ExpectationSuite(name=suite_name, expectations=SUITES[suite_name]())
    return context.suites.add_or_update(suite)


def build_validation(context, dataset):
    suite_name, _ = DATASETS[dataset]
    source = context.data_sources.add_or_update_pandas(SOURCE_NAME)
    asset = source.add_dataframe_asset(dataset) if dataset not in source.get_asset_names() else source.get_asset(dataset)
    batch = asset.add_batch_definition_whole_dataframe(f"{dataset}_batch") if not asset.batch_definitions else asset.batch_definitions[0]
    definition = gx.ValidationDefinition(name=f"{dataset}_validation", data=batch, suite=build_suite(context, suite_name))
    return context.validation_definitions.add_or_update(definition)


def build_checkpoint(context, dataset):
    checkpoint = gx.Checkpoint(
        name=f"{dataset}_checkpoint",
        validation_definitions=[build_validation(context, dataset)],
        actions=[gx.checkpoint.UpdateDataDocsAction(name="update_data_docs")],
        result_format={"result_format": "SUMMARY"},
    )
    return context.checkpoints.add_or_update(checkpoint)


def format_observed(details):
    value = details.get("observed_value")
    if isinstance(value, dict) and "values" in value:
        return ", ".join(f"{item:,.2f}" for item in value["values"])
    if isinstance(value, float):
        return f"{value:,.2f}"
    if value is not None:
        return str(value)
    return f"{details.get('unexpected_percent', 0):.2f}% unexpected"


def describe(result):
    config = result.expectation_config
    observed = format_observed(result.result or {})
    column = config.kwargs.get("column") or ", ".join(config.kwargs.get("column_list", [])) or "table"
    return {"expectation": config.type, "column": column, "success": result.success, "observed": observed}


def summarize(dataset, suite_result):
    checks = [describe(result) for result in suite_result.results]
    passed = sum(check["success"] for check in checks)
    return {"dataset": dataset, "success": suite_result.success, "passed": passed, "total": len(checks), "checks": checks}


def html_report(summary):
    rows = "".join(
        f"<tr class={'ok' if c['success'] else 'fail'}><td>{'✅' if c['success'] else '❌'}</td>"
        f"<td>{html.escape(c['expectation'])}</td><td>{html.escape(c['column'])}</td><td>{html.escape(str(c['observed']))}</td></tr>"
        for c in summary["checks"]
    )
    return (
        "<html><head><meta charset='utf-8'><style>body{font-family:sans-serif}td,th{border:1px solid #ccc;padding:6px}"
        "table{border-collapse:collapse}.fail{background:#fde2e2}.ok{background:#e6f6e6}</style></head><body>"
        f"<h2>Data quality report: {summary['dataset']}</h2><p>{summary['passed']}/{summary['total']} checks passed</p>"
        f"<table><tr><th></th><th>Expectation</th><th>Column</th><th>Observed</th></tr>{rows}</table></body></html>"
    )


def run_validation(dataset):
    context = gx.get_context(mode="file", project_root_dir=PROJECT_ROOT)
    _, load = DATASETS[dataset]
    checkpoint_result = build_checkpoint(context, dataset).run(batch_parameters={"dataframe": load()})
    summary = summarize(dataset, next(iter(checkpoint_result.run_results.values())))
    REPORTS_DIR.mkdir(exist_ok=True)
    report_path = REPORTS_DIR / f"{dataset}_report.html"
    report_path.write_text(html_report(summary), encoding="utf-8")
    return summary, report_path


if __name__ == "__main__":
    for name in DATASETS:
        result, path = run_validation(name)
        print(f"{name}: {result['passed']}/{result['total']} passed -> {path}")
