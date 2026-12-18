# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Polars execution of the delivered workforce model and its configured scenarios."""

import json
import logging
import tempfile
from collections import Counter
from contextlib import nullcontext
from hashlib import file_digest, sha256
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from platform import python_version
from typing import TYPE_CHECKING
lazy import argparse

import matplotlib.pyplot as plt
import openpyxl
import pandera.polars as pa
import polars as pl

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from typing import TextIO

    from pandera.api.polars.types import PolarsData

    from microcosting_healthworkforce.contracts import DSAScenario, FormulaDocument

from microcosting_healthworkforce import config
from microcosting_healthworkforce.contracts import parameter_mapping
from microcosting_healthworkforce.dsa_analysis import (
    apply_dsa_scenario,
    load_dsa_scenarios,
)
from microcosting_healthworkforce.formula_engine import apply_formulas, load_formulas
from microcosting_healthworkforce.libreoffice import recalculate
from microcosting_healthworkforce.numeric import numeric
from microcosting_healthworkforce.projection import (
    project_costs,
    project_workbook_costs,
)
from microcosting_healthworkforce.psa_analysis import (
    PSAWeighting,
    parse_psa_scenarios,
    report_psa_results,
    run_psa_analysis,
)
from microcosting_healthworkforce.psa_simulation import (
    SCOPE_UNITS,
    DrawScope,
    DrawSharing,
    ProductiveTime,
    PSAScenario,
    SimulationSpec,
)
from microcosting_healthworkforce.rate_converter import convert_annual_cost_to_rates
from microcosting_healthworkforce.scenario_oracle import compare_scenarios


def _positive(data: PolarsData) -> pl.LazyFrame:
    """Check that all values in a column are greater than zero."""
    return data.lazyframe.select(pl.col(data.key) > 0)


PSA_SCHEMA = pa.DataFrameSchema(
    {
        "iteration": pa.Column(int, checks=pa.Check(_positive), unique=True),
        "mean_cost": pa.Column(float),
    },
    strict=True,
)


def _workforce_mapping(formulas: FormulaDocument) -> dict[str, str]:
    """Select input bindings from the declared midpoint output."""
    for output in formulas["outputs"]:
        if output["name"] == "Calculated_Cost_Mid" and "parameter_mapping" in output:
            return output["parameter_mapping"]
    message = "Primary workforce output has no parameter mapping"
    raise ValueError(message)


def _finite_numeric(data: PolarsData) -> pl.LazyFrame:
    """Require finite values in the admitted numeric inputs."""
    return data.lazyframe.select(pl.col(data.key).is_finite())


def _nonnegative(data: PolarsData) -> pl.LazyFrame:
    """Check that the stated amount or entitlement is at least zero."""
    return data.lazyframe.select(pl.col(data.key) >= 0)


def _nonblank_identity(data: PolarsData) -> pl.LazyFrame:
    """Reject blank and whitespace-only workforce keys."""
    return data.lazyframe.select(pl.col(data.key).str.strip_chars() != "")


def _validate_workforce_inputs(
    frame: pl.DataFrame,
    mapping: dict[str, str],
    *,
    scenario: bool = False,
) -> pl.DataFrame:
    """Validate the workbook and its deterministic scenarios without coercion."""
    identities = ["Jurisdiction", "Personnel type"]
    hours = "Grade(s)_Hours per week"
    midpoint_salary = "Base Salary_Mid-point"
    required = set(mapping.values()) | {
        hours,
        midpoint_salary,
        "Grade(s)_Indexation per annum (%)",
    }
    schema = frame.schema
    invalid = sorted(
        column
        for column in required
        if column not in schema or not schema[column].is_numeric()
    )
    if invalid:
        message = f"Invalid workforce input columns: {invalid}"
        raise ValueError(message)
    checks = {column: [pa.Check(_finite_numeric)] for column in sorted(required)}
    checks[hours].append(pa.Check(_positive))
    if not scenario:
        # Legacy absolute DSA adjustments can produce signed scenario values.
        nonnegative = {
            mapping[parameter]
            for parameter in (
                "base_salary",
                "professional_development_allowance",
                "annual_leave_weeks",
                "productive_time_factor",
            )
            if parameter in mapping
        } | {midpoint_salary}
        for column in nonnegative:
            checks[column].append(pa.Check(_nonnegative))
    contract = pa.DataFrameSchema(
        {
            **{
                column: pa.Column(str, pa.Check(_nonblank_identity))
                for column in identities
            },
            **{column: pa.Column(checks=rules) for column, rules in checks.items()},
        },
        unique=identities,
    )
    try:
        return contract.validate(frame)
    except pa.errors.SchemaError as error:
        message = f"Invalid workforce input: {error}"
        raise ValueError(message) from error


def parameters(
    workbook: openpyxl.Workbook,
    mapping: dict[str, str] | None = None,
) -> pl.DataFrame:
    """Extract the 25 uniquely keyed workforce rows from the recalculated workbook."""
    rows = list(workbook[config.LABOUR_PRICES_SHEET].values)
    if mapping is None:
        mapping = _workforce_mapping(load_formulas(config.FORMULAS_FILE_PATH))
    records: list[dict[str, object]] = []
    for r in rows[3:32]:
        if not r[0] or not r[1]:
            continue
        record: dict[str, object] = {"Jurisdiction": r[0], "Personnel type": r[1]}
        for i in range(9, 21):
            value = r[i]
            record["Grade(s)_" + str(rows[2][i])] = 0 if value in (None, "") else value
        for i, tier in enumerate(("LL", "Mid-point", "UL")):
            record["Base Salary_" + tier] = r[21 + i]
            record["Base Salary + Costs_" + tier] = r[24 + i]
            record["Base Salary + Costs (hourly)_" + tier] = r[27 + i]
        records.append(record)
    frame = pl.DataFrame(records)
    if frame.height != config.EXPECTED_STATE_ROLE_ROWS:
        message = "Unsupported workforce input layout"
        raise ValueError(message)
    if frame.select(pl.col("Base Salary_Mid-point").is_null().any()).item():
        message = "Workbook requires recalculation"
        raise ValueError(message)
    return _validate_workforce_inputs(frame, mapping)


class WorkforceRun:
    """Retain one run's state across bounded, separately validated stages."""

    frame: pl.DataFrame
    formulas: FormulaDocument
    mapping: dict[str, str]
    values: list[tuple[object, ...]]
    validations: list[dict[str, str | float | bool]]
    oracle_inputs: list[tuple[str, pl.DataFrame, DSAScenario, dict[str, str]]]

    def __init__(self, args: argparse.Namespace) -> None:
        """Retain the command specification and initial empty validation lists."""
        self.args = args
        self.dest = Path(args.output_dir)
        self.source = Path(config.DATA_FILE_PATH)
        self.workbook_sha256: str | None = None
        self.validations = []
        self.oracle_inputs = []

    def prepare(self) -> None:
        """Recalculate a source copy and retain its delivered validation cells."""
        self.formulas = load_formulas(config.FORMULAS_FILE_PATH)
        self.mapping = _workforce_mapping(self.formulas)
        self.dest.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            snapshot = root / "source" / self.source.name
            snapshot.parent.mkdir()
            source_bytes = self.source.read_bytes()
            snapshot.write_bytes(source_bytes)
            recalculate([snapshot], root, root / "profile")
            book = openpyxl.load_workbook(
                root / self.source.name,
                read_only=True,
                data_only=True,
            )
            try:
                self.frame = parameters(book, self.mapping)
                self.values = list(book[config.DSA_VALIDATION_SHEET].values)
            finally:
                book.close()
            self.workbook_sha256 = sha256(source_bytes).hexdigest()

    def calculate(
        self,
        data: pl.DataFrame,
        *,
        workbook_projection: bool = False,
    ) -> pl.DataFrame:
        """Calculate base costs and apply the selected projection and rate method."""
        base = apply_formulas(data, self.formulas)
        if workbook_projection:
            fixed = (
                data[self.mapping["professional_development_allowance"]]
                / data[self.mapping["productive_time_factor"]]
            )
            projected = project_workbook_costs(
                base,
                data["Grade(s)_Indexation per annum (%)"],
                fixed,
            )
        else:
            projected = project_costs(base, data, config.PROJECTION_YEARS)
        return convert_annual_cost_to_rates(projected, data)

    def validate_baseline(self, result: pl.DataFrame) -> None:
        """Retain the source-backed baseline parity rejection."""
        difference = (
            (
                result["Calculated_Cost_Mid_Y0"]
                - self.frame["Base Salary + Costs_Mid-point"]
            )
            .abs()
            .max()
        )
        if numeric(difference) > config.PARITY_TOLERANCE:
            message = "Workforce workbook base case disagrees"
            raise ValueError(message)

    def validate_delivered_scenario(self, name: str, changed: pl.DataFrame) -> None:
        """Compare the same delivered workbook cells for mapped scenarios."""
        target = config.DSA_SCENARIO_VALIDATION_MAPPING.get(name)
        if not target:
            return
        group = target.split("_")[0]
        headers = self.values[0]
        if group == "Leave Loading (%)" and group not in headers:
            group += "\t\t"  # Literal group label at BK1 in the original workbook.
        index = next((i + 1 for i, g in enumerate(headers) if g == group), None)
        if index is None:
            logging.getLogger(__name__).warning(
                "Archived DSA comparison skipped for %s: no exact header for %r",
                name,
                group,
            )
            return
        lookup = {(r[0], r[1]): r[index] for r in self.values[3:28]}
        diff = [
            abs(
                numeric(row["Calculated_Cost_Mid_Y0"])
                - numeric(lookup[row["Jurisdiction"], row["Personnel type"]]),
            )
            for row in changed.iter_rows(named=True)
        ]
        self.validations.append(
            {
                "scenario": name,
                "maximum_difference": max(diff),
                "within_cent": max(diff) < config.PARITY_TOLERANCE,
            },
        )

    def run_dsa(self, result: pl.DataFrame) -> None:
        """Save declared sensitivities, retaining all validation comparisons."""
        scenarios = load_dsa_scenarios(
            self.args.dsa_scenarios or config.DSA_SCENARIOS_FILE_PATH,
        )
        if any(
            Path(scenario["name"]).name != scenario["name"] for scenario in scenarios
        ):
            message = "Unsafe scenario filename"
            raise ValueError(message)
        reference = mean_cost(result)
        summary: list[dict[str, str | float]] = []
        details = self.dest / "dsa_detailed"
        details.mkdir(exist_ok=True)
        for scenario in scenarios:
            name = scenario["name"]
            data = apply_dsa_scenario(self.frame, self.mapping, scenario)
            changed = self.calculate(
                _validate_workforce_inputs(data, self.mapping, scenario=True),
            )
            changed.write_csv(details / (name + ".csv"))
            avg = mean_cost(changed)
            summary.append(
                {
                    "scenario_name": name,
                    "base_case_cost": reference,
                    "scenario_cost": avg,
                    "percentage_change": 100 * (avg / reference - 1),
                },
            )
            self.oracle_inputs.append((name, changed, scenario, self.mapping))
            self.validate_delivered_scenario(name, changed)
        table = pl.DataFrame(summary).sort("percentage_change")
        table.write_csv(self.dest / "dsa_summary.csv")
        plot_dsa(table, self.dest)

    def run_psa(self) -> None:
        """Stage successful output and retain diagnostic receipts for failures."""
        hashes: dict[str, str | None] = {"workbook": self.workbook_sha256}
        receipt: dict[str, object] = {
            "schema_version": 1,
            "qualification": "exploratory",
            "workforce_rows": self.frame.height,
            "aggregation": "unweighted_workforce_row_mean",
            "sampler": "numpy.random.default_rng",
            "runtime": {
                "python": python_version(),
                "numpy": version("numpy"),
                "polars": pl.__version__,
                "workforce": version("microcosting-healthworkforce"),
            },
            "implementation_sha256": {
                name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in (
                    "workbook_run.py",
                    "formula_engine.py",
                    "psa_analysis.py",
                    "psa_simulation.py",
                )
            },
            "sha256": hashes,
        }
        with tempfile.TemporaryDirectory(dir=self.dest, prefix=".psa-") as directory:
            stage = Path(directory)
            try:
                self._stage_psa(stage, receipt, hashes)
            except Exception as error:
                receipt["status"] = "failed"
                receipt["error_type"] = type(error).__name__
                receipt.pop("draws_file", None)
                receipt.pop("draw_application", None)
                for name in ("draws_jsonl", "results_csv", "histogram_png"):
                    hashes.pop(name, None)
                failure = stage / "psa_failure.json"
                try:
                    failure.write_text(
                        json.dumps(receipt, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    failure.replace(self.dest / failure.name)
                except OSError:
                    logging.getLogger(__name__).exception("Unable to save PSA failure")
                raise

    def _psa_weights(
        self,
        receipt: dict[str, object],
        hashes: dict[str, str | None],
    ) -> tuple[pl.DataFrame | None, str | None]:
        """Read one optional weight input and record its identity."""
        weights_path = getattr(self.args, "psa_weights", None)
        weight_basis: str | None = getattr(self.args, "psa_weight_basis", None)
        if (weights_path is None) != (weight_basis is None):
            message = "PSA row weights and their basis must be supplied together"
            raise ValueError(message)
        row_weights = None
        if weights_path is not None:
            weight_bytes = Path(weights_path).read_bytes()
            hashes["weights_file"] = sha256(weight_bytes).hexdigest()
            row_weights = pl.read_csv(BytesIO(weight_bytes))
            receipt["aggregation"] = "caller_weighted_workforce_row_mean"
            receipt["weight_basis"] = weight_basis
        return row_weights, weight_basis

    def _psa_baselines(
        self,
        scenarios: Sequence[object],
        masks: dict[str, pl.Series],
    ) -> dict[str, object]:
        """Audit each sampled input once, independently of weights and group count."""
        mapping = parameter_mapping(self.formulas)
        support: dict[str, dict[str, int]] = {}
        summary: dict[str, object] = {"baseline_support": support}
        for raw in scenarios:
            scenario = PSAScenario.model_validate(raw)
            name = scenario.parameter_to_vary
            column = mapping[name]
            selected = self.frame[column]
            if column in masks:
                selected = selected.filter(masks[column])
            support[name] = scenario.baseline_support(selected)
            if not selected.dtype.is_numeric():
                continue
            if name == "professional_development_allowance":
                summary["allowance_zero_baseline_rows"] = int(selected.eq(0).sum())
            elif name == "super_rate":
                summary["distinct_baseline_super_rates"] = (
                    selected.drop_nulls().n_unique()
                )
        return summary

    def _psa_recorder(
        self,
        groups: dict[str, tuple[str, ...]],
        counts: Counter[str],
        stream: TextIO | None,
    ) -> Callable[[int, Mapping[str, float]], None]:
        """Summarize costed draws even when the raw archive is disabled."""
        mapping = parameter_mapping(self.formulas)
        time = mapping.get("productive_time_factor")
        allowance = mapping.get("professional_development_allowance")

        def record(iteration: int, values: Mapping[str, float]) -> None:
            if time is not None and (time in values or time in groups):
                for key in groups.get(time, (time,)):
                    counts["productive_time_above_one_draws"] += int(values[key] > 1)
                    counts["productive_time_nonpositive_draws"] += int(values[key] <= 0)
            if allowance is not None and (allowance in values or allowance in groups):
                counts["allowance_positive_draws"] += sum(
                    values[key] > 0 for key in groups.get(allowance, (allowance,))
                )
            if stream is not None:
                row = {"iteration": iteration, "values_by_column": dict(values)}
                stream.write(json.dumps(row, allow_nan=False) + "\n")

        return record

    def _stage_psa(
        self,
        stage: Path,
        receipt: dict[str, object],
        hashes: dict[str, str | None],
    ) -> None:
        """Generate one complete result before replacing the current outputs."""
        spec = SimulationSpec(iterations=self.args.psa_iterations, seed=self.args.seed)
        receipt.update(iterations=spec.iterations, seed=spec.seed)
        scenario_path = getattr(self.args, "psa_scenarios", None)
        scenario_bytes = Path(
            scenario_path or config.PSA_SCENARIOS_FILE_PATH,
        ).read_bytes()
        hashes["scenario_file"] = sha256(scenario_bytes).hexdigest()
        scenarios = parse_psa_scenarios(scenario_bytes)
        prepared = BytesIO()
        self.frame.serialize(prepared)
        formulas = json.dumps(self.formulas, sort_keys=True).encode("utf-8")
        hashes["prepared_polars_table"] = sha256(prepared.getbuffer()).hexdigest()
        hashes["formula_definitions"] = sha256(formulas).hexdigest()
        row_weights, weight_basis = self._psa_weights(receipt, hashes)

        masks: dict[str, pl.Series] = {}
        scopes: dict[str, object] = {}

        def record_weights(weighting: PSAWeighting) -> None:
            hashes["resolved_weights"] = weighting.digest()
            receipt.update(
                weight_rows=len(weighting.rows),
                positive_weight_rows=sum(row.share > 0 for row in weighting.rows),
            )

        def record_scope(name: str, scope: DrawScope, mask: pl.Series) -> None:
            masks[parameter_mapping(self.formulas)[name]] = mask
            selected = int(mask.sum())
            scopes[name] = {
                **scope.model_dump(exclude={"rows"}),
                "unit": SCOPE_UNITS[name],
                "draw_rows": selected,
                "baseline_rows": self.frame.height - selected,
            }

        groups: dict[str, tuple[str, ...]] = {}
        declarations: dict[str, object] = {}

        def record_sharing(
            name: str,
            sharing: DrawSharing,
            keys: tuple[str, ...],
        ) -> None:
            groups[parameter_mapping(self.formulas)[name]] = keys
            declarations[name] = {**sharing.model_dump(), "count": len(keys)}

        time_application: dict[str, object] = {}

        def record_time(application: ProductiveTime) -> None:
            time_application.update(application.model_dump())

        draft = stage / "draws.jsonl"
        counts: Counter[str] = Counter()
        archive_draws = getattr(self.args, "record_psa_draws", False)
        with (
            draft.open("x", encoding="utf-8") if archive_draws else nullcontext()
        ) as stream:
            simulations = run_psa_analysis(
                self.frame,
                dict(self.formulas),
                apply_formulas,
                scenarios,
                spec.iterations,
                record_scope=record_scope,
                record_time=record_time,
                record_sharing=record_sharing,
                record_weights=record_weights,
                record_draw=self._psa_recorder(groups, counts, stream),
                seed=spec.seed,
                row_weights=row_weights,
                weight_basis=weight_basis,
            )

        psa = PSA_SCHEMA.validate(simulations)
        if time_application.get("mode") == "baseline_multiplier":
            for suffix in ("above_one_draws", "nonpositive_draws"):
                counts[f"productive_time_multiplier_{suffix}"] = counts.pop(
                    f"productive_time_{suffix}",
                )
        common = "common_across_selected_rows" if scopes else "common_across_rows"
        pairing = {
            row["parameter_to_vary"]: row["rank_pairing"]
            for row in scenarios
            if row.get("rank_pairing") is not None
        }
        receipt["draw_application"] = {
            "parameter_sampling": "empirical_rank_pairing"
            if pairing
            else "independent",
            **(
                {"rank_pairing": pairing, "independent_iterations": False}
                if pairing
                else {}
            ),
            "sharing": "by_parameter" if groups else common,
            **({"scopes": scopes} if scopes else {}),
            **({"groups": declarations} if groups else {}),
            **({"productive_time": time_application} if time_application else {}),
            **self._psa_baselines(scenarios, masks),
            **counts,
        }
        self._publish_psa(stage, receipt, hashes, psa)

    def _publish_psa(
        self,
        stage: Path,
        receipt: dict[str, object],
        hashes: dict[str, str | None],
        psa: pl.DataFrame,
    ) -> None:
        """Finalize the staged results and publish their provenance last."""
        draft = stage / "draws.jsonl"
        report_psa_results(psa)
        results = stage / "psa_results.csv"
        psa.write_csv(results)
        plot_psa(psa, stage)
        manifest = stage / "psa_provenance.json"
        paths = [results, stage / "psa_histogram.png"]
        if draft.is_file():
            with draft.open("rb") as draw_bytes:
                digest = file_digest(draw_bytes, "sha256").hexdigest()
            archive = draft.rename(stage / f"psa_draws-{digest}.jsonl")
            archive.chmod(0o600)
            receipt["draws_file"] = archive.name
            hashes["draws_jsonl"] = digest
            paths.append(archive)
        hashes.update(
            results_csv=sha256(results.read_bytes()).hexdigest(),
            histogram_png=sha256(paths[1].read_bytes()).hexdigest(),
        )
        manifest.write_text(
            json.dumps(receipt, indent=2) + "\n",
            encoding="utf-8",
        )
        paths.append(manifest)
        if any((self.dest / path.name).is_dir() for path in paths):
            message = "A directory occupies a PSA output path"
            raise ValueError(message)
        for path in paths:
            path.replace(self.dest / path.name)

    def verify(self) -> None:
        """Require all independent scenario-oracle comparisons to pass."""
        baseline = {
            (row["Jurisdiction"], row["Personnel type"]): row
            for row in self.frame.iter_rows(named=True)
        }
        verified = compare_scenarios(self.source, self.oracle_inputs, baseline)
        archive_path = self.dest / "archived_dsa_comparison.csv"
        pl.DataFrame(self.validations).write_csv(archive_path)
        verified.write_csv(self.dest / "dsa_validation.csv")
        if self.validations:
            logging.getLogger(__name__).warning(
                "Archived DSA comparisons use stored midpoints, not scenario "
                "parity. See dsa_validation.csv for the recalculated comparison.",
            )
        if (
            verified.height != len(self.oracle_inputs)
            or not verified["within_cent"].all()
        ):
            message = "Recalculated scenario parity not established"
            raise ValueError(message)
        (self.dest / "delivered_validation.json").write_text(
            json.dumps(self.validations, indent=2),
        )


def mean_cost(data: pl.DataFrame) -> float:
    """Keep the original unweighted mean of the workforce rows."""
    return numeric(data["Calculated_Cost_Mid_Y0"].mean())


def plot_dsa(table: pl.DataFrame, dest: Path) -> None:
    """Render exactly the saved scenario percentage-change table."""
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.barh(table["scenario_name"].to_list(), table["percentage_change"].to_list())
    ax.set_xlabel("Change in mean cost (%)")
    fig.tight_layout()
    fig.savefig(dest / "dsa_tornado_plot.png")
    plt.close(fig)


def run(args: argparse.Namespace) -> None:
    """Execute all original stages and their workbook acceptance checks."""
    execution = WorkforceRun(args)
    execution.prepare()
    result = execution.calculate(
        execution.frame,
        workbook_projection=getattr(args, "workbook_projection", False),
    )
    result.write_csv(execution.dest / "base_case_results.csv")
    execution.validate_baseline(result)
    execution.run_dsa(result)
    if args.run_psa:
        execution.run_psa()
    if not args.no_dsa_validation:
        execution.verify()


def plot_psa(psa: pl.DataFrame, dest: Path) -> None:
    """Retain the original histogram and filename for the saved draws."""
    fig, ax = plt.subplots()
    ax.hist(psa["mean_cost"].to_list())
    ax.set_xlabel("Mean cost")
    fig.savefig(dest / "psa_histogram.png")
    plt.close(fig)
