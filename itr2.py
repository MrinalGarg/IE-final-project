"""
ITR2 model - Profit maximization with budget constraint.

Original script refactored to use the comprehensive reader library.
Remains runnable as a standalone script.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from reader import Instance, build_model_variant_itr2
from reader.report import print_summary

# Hardcoded instance data (for backward compatibility with original script)
d = [[0,1,2,3,4,6,8],
     [0,1,2,3,4,5,6,7],
     [0,1,2,3,4,6,7],
     [0,1,2,3,4,6,7],
     [0,1,2,3,4,5,6,7],
     [1,4,6],
     [0,1,2,3,4,5,6,7],
     [1,2,3,4,6],
     [0,8]]

cost = [1,2,3,4,5,6,7,8,9]
demand = [9,8,7,6,5,4,3,2,1]
budget = int(3)


def main():
    """Run ITR2 model with hardcoded data."""
    n = len(d)

    # Calculate supply (sum of neighbor indices)
    supply = [0] * n
    for i in range(n):
        for j in range(len(d[i])):
            supply[i] += d[i][j]

    # Create instance from hardcoded data
    instance = Instance(
        name="itr2_hardcoded",
        description="Hardcoded 9-node instance for ITR2",
        d=d,
        cost=cost,
        budget=budget,
    )

    print("ITR2 - Profit Maximization Model")
    print("="*50)
    print(f"Instance: {instance.get_num_nodes()} nodes, budget={instance.budget}")
    print("="*50)

    # Build and solve model
    model, handles = build_model_variant_itr2(instance, solver_name="CBC")
    status = model.optimize()

    # Print results (original format)
    if hasattr(model, 'objective_value') and model.objective_value is not None:
        objective_value = model.objective_value
        print(f"\nEstimated future profit: {objective_value}")

    print(f"\nSelected nodes:")
    for i in range(len(handles.x)):
        var_value = model.var_by_name(f'x_{i}').x
        print(f"  x_{i} = {var_value}")

    # Print additional information
    selected_nodes = [
        i for i in range(len(handles.x))
        if handles.x[i].x and handles.x[i].x > 0.5
    ]
    if selected_nodes:
        total_supply = sum(supply[i] for i in selected_nodes)
        total_cost = sum(cost[i] for i in selected_nodes)
        print(f"\nTotal supply: {total_supply}")
        print(f"Total cost: {total_cost}")
        print(f"Budget used: {total_cost}/{budget}")

    # Use comprehensive reporting
    from reader.report import summarize_solution
    summary = summarize_solution(model, handles, instance, "itr2", verbose=False)
    print_summary(summary, verbose=False)


if __name__ == "__main__":
    main()