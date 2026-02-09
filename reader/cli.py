"""
Command-line interface for the comprehensive MIP optimization reader.

Supports loading instances, running multiple variants, and exporting results.
"""

import argparse
import sys
from pathlib import Path

from .instance import load_instance_json, Instance
from .models import solve_variant
from .report import summarize_solution, print_summary, export_json, export_csv


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Comprehensive MIP Optimization Reader - Run and analyze optimization variants",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run all variants on an instance
  python -m reader.cli --instance instances/sample.json --variant all

  # Run specific variant with detailed output
  python -m reader.cli -i instances/sample.json -v project --verbose

  # Run and export results to JSON and CSV
  python -m reader.cli -i instances/sample.json --variant all --export results.json --export-csv results.csv
        """,
    )

    parser.add_argument(
        "-i",
        "--instance",
        type=str,
        default=None,
        help="Path to instance JSON file (required for reading from file)",
    )

    parser.add_argument(
        "-v",
        "--variant",
        type=str,
        default="all",
        choices=["itr1", "itr2", "project", "all"],
        help="Model variant to run (default: all)",
    )

    parser.add_argument(
        "-e",
        "--export",
        type=str,
        default=None,
        help="Export results to JSON file at this path",
    )

    parser.add_argument(
        "--export-csv",
        type=str,
        default=None,
        help="Export results to CSV file at this path",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print detailed variable and constraint information",
    )

    parser.add_argument(
        "--solver",
        type=str,
        default="CBC",
        choices=["CBC", "GUROBI", "CPLEX", "SCIP"],
        help="MIP solver to use (default: CBC)",
    )

    parser.add_argument(
        "--time-limit",
        type=int,
        default=None,
        help="Time limit per solve in seconds (default: no limit)",
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress console output (only export files)",
    )

    return parser.parse_args()


def run_variant(
    instance: Instance,
    variant: str,
    solver: str = "CBC",
    time_limit: int = None,
    verbose: bool = False,
    quiet: bool = False,
) -> dict:
    """
    Run a single model variant and return results.

    Args:
        instance: Instance object
        variant: Variant name ('itr1', 'itr2', 'project')
        solver: Solver name
        time_limit: Optional time limit in seconds
        verbose: Enable verbose output
        quiet: Suppress console output

    Returns:
        Solution summary dict
    """
    if not quiet:
        print(f"\n{'='*60}")
        print(f"Running variant: {variant}")
        print(f"Instance: {instance.name} ({instance.get_num_nodes()} nodes)")
        print(f"Solver: {solver}")
        print(f"{'='*60}")

    try:
        model_result = solve_variant(
            variant,
            instance,
            solver_name=solver,
            time_limit=time_limit,
        )

        if isinstance(model_result, tuple):
            model, handles = model_result
            summary = summarize_solution(model, handles, instance, variant, verbose)
        elif hasattr(model_result, 'model'):
            # Backward compatibility if solve_variant returns ModelHandles directly
            summary = summarize_solution(
                model_result.model,
                model_result,
                instance,
                variant,
                verbose
            )
        else:
            # Fallback: treat result as model
            summary = summarize_solution(
                model_result,
                ModelHandles(model=model_result),
                instance,
                variant,
                verbose
            )

        return summary

    except Exception as e:
        error_summary = {
            "variant": variant,
            "instance_name": instance.name,
            "status": "ERROR",
            "error": str(e),
            "error_type": type(e).__name__,
        }

        if not quiet:
            print(f"\nERROR in {variant}: {e}")

        return error_summary


def main():
    """Main entry point for the CLI."""
    args = parse_arguments()

    instances = []

    # Try to load instance from file if specified
    if args.instance:
        try:
            instance = load_instance_json(args.instance)
            instances.append(instance)
            if not args.quiet:
                print(f"Loaded instance: {instance.name}")
                print(instance.summary())
        except Exception as e:
            print(f"Error loading instance '{args.instance}': {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("No instance specified. Please use --instance <path>")
        print("Use --help for usage information.")
        sys.exit(1)

    # Determine which variants to run
    variants_to_run = []
    if args.variant == "all":
        variants_to_run = ["itr1", "itr2", "project"]
    else:
        variants_to_run = [args.variant]

    # Run each variant
    results = []

    for variant in variants_to_run:
        if not args.quiet:
            print(f"\n{'#'*60}")
            print(f"# Running {variant.upper()}")
            print(f"{'#'*60}")

        summary = run_variant(
            instance,
            variant=variant,
            solver=args.solver,
            time_limit=args.time_limit,
            verbose=args.verbose,
            quiet=args.quiet,
        )

        results.append(summary)

        # Print summary if not quiet
        if not args.quiet and summary.get("error") is None:
            print_summary(summary, verbose=args.verbose)

    # Export results
    if args.export:
        try:
            export_json(
                results if len(results) > 1 else results[0],
                args.export
            )
            if not args.quiet:
                print(f"\n✓ Results exported to: {args.export}")
        except Exception as e:
            print(f"Error exporting JSON: {e}", file=sys.stderr)

    if args.export_csv:
        try:
            export_csv(results if len(results) > 1 else results, args.export_csv)
            if not args.quiet:
                print(f"✓ Results exported to: {args.export_csv}")
        except Exception as e:
            print(f"Error exporting CSV: {e}", file=sys.stderr)

    if not args.quiet:
        print("\n" + "="*60)
        print("Summary of all runs:")
        print("="*60)

        success_count = sum(1 for r in results if "error" not in r and r.get("status") in ["OPTIMAL", "FEASIBLE"])
        error_count = sum(1 for r in results if "error" in r)
        infeasible_count = sum(1 for r in results if r.get("status") == "INFEASIBLE")

        print(f"  Successful:  {success_count}/{len(results)}")
        print(f"  Infeasible:  {infeasible_count}/{len(results)}")
        print(f"  Errors:      {error_count}/{len(results)}")

        # Quick comparison
        if success_count > 1:
            print(f"\nObjective comparison:")
            for r in results:
                status = r.get("status", "?")
                variant = r.get("variant", "?")
                obj = r.get("objective")
                if obj is not None:
                    print(f"  {variant:8s}: {obj:+.4f} ({status})")
                else:
                    print(f"  {variant:8s}: N/A ({status})")


if __name__ == "__main__":
    main()