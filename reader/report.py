"""
Comprehensive reporting for MIP optimization results.

Provides solution summarization, export formats, and detailed analysis.
"""

import json
import csv
from typing import Dict, Any, Optional, List
from pathlib import Path
import mip
from .models import ModelHandles


def get_solver_status_name(status: int) -> str:
    """Convert mip optimization status code to readable string."""
    status_map = {
        mip.OptimizationStatus.OPTIMAL: "OPTIMAL",
        mip.OptimizationStatus.FEASIBLE: "FEASIBLE",
        mip.OptimizationStatus.INFEASIBLE: "INFEASIBLE",
        mip.OptimizationStatus.UNBOUNDED: "UNBOUNDED",
        mip.OptimizationStatus.NO_SOLUTION_FOUND: "NO_SOLUTION_FOUND",
        mip.OptimizationStatus.LOADED: "LOADED",
        mip.OptimizationStatus.CUTOFF: "CUTOFF",
        mip.OptimizationStatus.OTHER: "OTHER",
    }
    # Handle statuses that may not exist in all mip versions
    try:
        status_map[mip.OptimizationStatus.INT_INFEASIBLE] = "INT_INFEASIBLE"
    except AttributeError:
        pass

    try:
        status_map[mip.OptimizationStatus.NOT_SOLVED] = "NOT_SOLVED"
    except AttributeError:
        pass

    return status_map.get(status, f"UNKNOWN_{status}")


def summarize_solution(
    model: mip.Model,
    handles: ModelHandles,
    instance,
    variant: str,
    verbose: bool = False,
) -> Dict[str, Any]:
    """
    Generate a comprehensive summary of the solution.

    Args:
        model: Solved MIP model
        handles: ModelHandles with variable references
        instance: Instance object with problem data
        variant: Model variant name ('itr1', 'itr2', 'project')
        verbose: Include detailed variable information

    Returns:
        dict with comprehensive solution information
    """
    summary = {
        "variant": variant,
        "instance_name": instance.name,
        "status": get_solver_status_name(model.status),
        "objective": None,
        "objective_sense": str(model.objective_sense) if hasattr(model, 'objective_sense') else "N/A",
        "runtime_seconds": None,
        "mip_gap": None,
        "nodes_explored": model.num_nodes if hasattr(model, 'num_nodes') else None,
        "variables_count": len(model.vars),
        "constraints_count": len(model.constrs),
    }

    # Try to get runtime
    if hasattr(model, 'status') and model.status and hasattr(model.status, 'status'):
        try:
            summary["runtime_seconds"] = model.status
        except:
            pass

    # Extract objective value if available
    if model.objective_value is not None:
        summary["objective"] = round(model.objective_value, 6)

    # MIP gap (if applicable)
    if hasattr(model, "gap") and model.gap is not None:
        summary["mip_gap"] = round(model.gap, 6)

    # Instance summary
    summary["instance"] = {
        "nodes": instance.get_num_nodes(),
        "items": instance.get_num_items(),
        "budget": instance.budget,
    }

    # Extract selected nodes (x variables)
    selected_nodes = []
   
    if handles.x is not None:
        n = len(handles.x)
        selected_indices = []
        for i in range(n):
            var = handles.x[i]
            if hasattr(var, 'x') and var.x is not None and var.x > 0.5:  # Binary threshold
                selected_indices.append(i)

        summary["selected_nodes"] = selected_indices
        summary["selected_count"] = len(selected_indices)
        summary["selection_rate"] = round(len(selected_indices) / n, 4) if n > 0 else 0

        if verbose and selected_indices:
            summary["selected_detail"] = [
                {"index": i, "value": handles.x[i].x} for i in selected_indices
            ]

    # Extract cost information for itr2 and project
    if "supply" in handles.other_vars:
        supply = handles.other_vars["supply"]
        selected_supply = sum(supply[i] for i in summary.get("selected_nodes", []))
        summary["total_supply"] = selected_supply

    if "cost" in handles.other_vars:
        cost = handles.other_vars["cost"]
        total_cost = sum(cost[i] for i in summary.get("selected_nodes", []))
        summary["total_cost"] = round(total_cost, 4)
        summary["budget_remaining"] = round(instance.budget - total_cost, 4) if isinstance(instance.budget, (int, float)) and instance.budget != float('inf') else None

    # Project variant specifics
    if variant == "project" and handles.other_vars:
        other = handles.other_vars

        # Extract y and z variables
        total_capacity = 0
        total_supply = 0

        if handles.y is not None:
            n = len(handles.y)
            k = len(handles.y[0]) if n > 0 else 0
            y_values = []
            z_values = []

            for i in range(n):
                row_y = []
                row_z = []
                for j in range(k):
                    y_val = handles.y[i][j].x if hasattr(handles.y[i][j], 'x') else 0
                    z_val = handles.z[i][j].x if hasattr(handles.z[i][j], 'x') else 0
                    row_y.append(y_val)
                    row_z.append(z_val)
                    total_capacity += y_val
                    total_supply += z_val
                y_values.append(row_y)
                z_values.append(row_z)

            summary["total_capacity"] = round(total_capacity, 4)
            summary["total_supply"] = round(total_supply, 4)

            if verbose:
                summary["capacity_matrix"] = y_values
                summary["supply_matrix"] = z_values

    # Add solver details
    summary["solver_info"] = {
        "status_code": int(model.status) if isinstance(model.status, (int, float)) else str(model.status),
        "solver_name": model.solver_name,
    }

    # Add variable stats
    var_values = [v.x for v in model.vars if hasattr(v, 'x') and v.x is not None]
    if var_values:
        summary["variable_stats"] = {
            "total_vars": len(model.vars),
            "vars_with_value": len(var_values),
            "min_value": round(min(var_values), 6),
            "max_value": round(max(var_values), 6),
            "sum_values": round(sum(var_values), 6),
        }

    # Constraint checking violations (basic check)
    if verbose:
        violations = []
        for constr in model.constrs:
            if hasattr(constr, 'vio') and constr.vio > 1e-6:
                violations.append({
                    "name": constr.name,
                    "violation": round(constr.vio, 6)
                })
        summary["constraint_violations"] = violations

    return summary


def export_json(summary: Dict[str, Any], path: str) -> None:
    """
    Export solution summary to JSON file.

    Args:
        summary: Solution dict from summarize_solution()
        path: Output file path
    """
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)

    with open(path_obj, "w") as f:
        json.dump(summary, f, indent=2)


def export_csv(summaries: List[Dict[str, Any]], path: str) -> None:
    """
    Export one or more solution summaries to CSV file.

    Flattens nested dicts into dot-notation columns for readability.

    Args:
        summaries: List of solution dicts (or single dict)
        path: Output file path
    """
    path_obj = Path(path)
    path_obj.parent.mkdir(parents=True, exist_ok=True)

    if not isinstance(summaries, list):
        summaries = [summaries]

    if not summaries:
        return

    # Flatten dicts
    def flatten_dict(d: Dict[str, Any], parent_key: str = '') -> Dict[str, Any]:
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}.{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(flatten_dict(v, new_key).items())
            elif isinstance(v, list):
                # Convert lists to comma-separated strings
                items.append((new_key, ','.join(str(x) for x in v)))
            else:
                items.append((new_key, v))
        return dict(items)

    flat_rows = [flatten_dict(s) for s in summaries]

    # Get all column names from all rows
    fieldnames = set()
    for row in flat_rows:
        fieldnames.update(row.keys())
    fieldnames = sorted(fieldnames)

    with open(path_obj, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flat_rows)


def print_summary(summary: Dict[str, Any], verbose: bool = False) -> None:
    """
    Pretty-print solution summary to console.

    Args:
        summary: Solution dict from summarize_solution()
        verbose: Print detailed information
    """
    print("\n" + "=" * 60)
    print(f"SOLUTION SUMMARY: {summary.get('variant', 'unknown')} - {summary.get('instance_name', 'unnamed')}")
    print("=" * 60)

    # Status and objective
    status = summary.get("status", "UNKNOWN")
    objective = summary.get("objective")
    print(f"\nStatus:      {status}")
    if objective is not None:
        print(f"Objective:   {objective} ({summary.get('objective_sense', 'N/A')})")

    # Runtime and solver info
    if "runtime_seconds" in summary and summary["runtime_seconds"] is not None:
        print(f"Runtime:     {summary['runtime_seconds']:.2f}s")
    if "mip_gap" in summary and summary["mip_gap"] is not None:
        print(f"MIP Gap:     {summary['mip_gap']:.4f}")

    # Instance info
    if "instance" in summary:
        inst = summary["instance"]
        print(f"\nInstance:    {inst.get('nodes', 0)} nodes")
        if "items" in inst and inst["items"]:
            print(f"             {inst['items']} items")
        if "budget" in inst and inst["budget"] != float('inf'):
            print(f"             Budget: {inst['budget']}")

    # Selected nodes
    if "selected_nodes" in summary:
        selected = summary["selected_nodes"]
        print(f"\nSelected:    {len(selected)} nodes")
        if selected:
            print(f"             Nodes: {selected}")
        if "selection_rate" in summary:
            print(f"             Rate:  {summary['selection_rate']:.1%}")

    # Costs and supply
    if "total_cost" in summary:
        print(f"\nTotal Cost:  {summary['total_cost']}")
        if "budget_remaining" in summary and summary["budget_remaining"] is not None:
            print(f"Budget Rem:  {summary['budget_remaining']}")

    if "total_supply" in summary:
        print(f"Total Sup:   {summary['total_supply']:.2f}")

    if "total_capacity" in summary:
        print(f"Total Cap:   {summary['total_capacity']:.2f}")
    if "total_supply" in summary and "total_capacity" in summary:
        util = (summary.get('total_supply', 0) / summary.get('total_capacity', 1)) * 100
        print(f"Utilization: {util:.1f}%")

    # Model stats
    print(f"\nModel Size:  {summary['variables_count']} vars, {summary['constraints_count']} constrs")
    if "nodes_explored" in summary and summary["nodes_explored"]:
        print(f"             {summary['nodes_explored']} nodes explored")

    # Verbose details
    if verbose:
        print("\n" + "-" * 60)
        print("VERBOSE DETAILS:")
        print("-" * 60)

        if "selected_detail" in summary:
            print("\nSelected Node Details:")
            for node in summary["selected_detail"]:
                print(f"  Node {node['index']}: x = {node['value']}")

        if "variable_stats" in summary:
            stats = summary["variable_stats"]
            print(f"\nVariable Statistics:")
            print(f"  With values: {stats['vars_with_value']}/{stats['total_vars']}")
            print(f"  Range: [{stats['min_value']}, {stats['max_value']}]")
            print(f"  Sum: {stats['sum_values']}")

        if "constraint_violations" in summary and summary["constraint_violations"]:
            print(f"\nConstraint Violations:")
            for viol in summary["constraint_violations"]:
                print(f"  {viol['name']}: {viol['violation']}")

    print("=" * 60 + "\n")