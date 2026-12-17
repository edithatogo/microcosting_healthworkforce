# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Run the workforce workbook model from the command line."""

import argparse
import cProfile

from microcosting_healthworkforce.workbook_run import run


def _setup_arg_parser() -> argparse.ArgumentParser:
    """Set up the argument parser for the command-line interface.

    Returns:
        An argparse.ArgumentParser instance.

    """
    parser = argparse.ArgumentParser(
        description="Data-driven calculation engine for health workforce microcosting.",
    )
    parser.add_argument(
        "--dsa-scenarios",
        type=str,
        help="Path to a custom JSON file with DSA scenarios.",
    )
    parser.add_argument(
        "--run-psa",
        action="store_true",
        help="Run the Probabilistic Sensitivity Analysis (PSA).",
    )
    parser.add_argument(
        "--record-psa-draws",
        action="store_true",
        help="With --run-psa, save a private JSONL record of the sampled values.",
    )
    parser.add_argument(
        "--psa-scenarios",
        help="Use this complete PSA scenario JSON file in place of the default.",
    )
    parser.add_argument(
        "--psa-iterations",
        type=int,
        default=1000,
        help="Number of iterations for the PSA.",
    )
    parser.add_argument(
        "--psa-weights",
        help="CSV of explicit jurisdiction, personnel-type and weight values.",
    )
    parser.add_argument(
        "--psa-weight-basis",
        help="Describe the estimand and basis of the supplied PSA weights.",
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Enable profiling.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=".",
        help="Directory to save output files.",
    )
    parser.add_argument(
        "--no-dsa-validation",
        action="store_true",
        help="Disable DSA validation.",
    )
    parser.add_argument(
        "--workbook-projection",
        action="store_true",
        help="Use workbook simple indexation for the four base-case projection years.",
    )
    parser.add_argument("--seed", type=int, default=20261103)
    return parser


def main() -> None:
    """Run the selected workload, optionally recording a CPU profile."""
    parser = _setup_arg_parser()
    args = parser.parse_args()
    if args.psa_scenarios is not None and (
        not args.run_psa or not args.psa_scenarios.strip()
    ):
        parser.error("--psa-scenarios requires --run-psa and a nonblank path")
    if (args.psa_weights is None) != (args.psa_weight_basis is None):
        parser.error("--psa-weights and --psa-weight-basis must be supplied together")
    if args.psa_weights is not None and not args.run_psa:
        parser.error("--psa-weights requires --run-psa")
    if args.psa_weight_basis is not None and not args.psa_weight_basis.strip():
        parser.error("--psa-weight-basis must not be blank")
    if args.profile:
        cProfile.runctx("run(args)", globals(), locals(), sort="cumulative")
    else:
        run(args)


if __name__ == "__main__":
    main()
