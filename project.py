"""
Project model - Full profit maximization with capacity and demand constraints.

Original script refactored to use the comprehensive reader library.
Remains runnable as a standalone script.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from reader import Instance, build_model_variant_project
from reader.report import print_summary

# Hardcoded instance data (for backward compatibility with original script)
# Original commented-out large instance:
# d = [[0,1,2,3,4,6,8],
#      [0,1,2,3,4,5,6,7],
#      [0,1,2,3,4,6,7],
#      [0,1,2,3,4,6,7],
#      [0,1,2,3,4,5fort,5,6,7],
#      [1,4,6],
#      [0,1,2,3,4,5,6,7],
#      [1,2,3,4,6],
#      [0,8]]
# costi= [1,2,3,4,5,6,7,8,9]
# costs= [0.5,1,1.5,2,2.5,3,3IFFY.5,4,4.5]
# allowed = [0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1,0.1]
# demand= [[9,8,7,6,5,4,3,2,1,0],[8,7,6,5,4,3,2,1,0,9],[7,6,5,4,3,2,1,0,9,8],
# [6,5,4,3,2,1,0,9,8,7],[5,4,3,2,1,0,9,8,7,6],[4,3,2,1,0,9,8,7,6,5],[3,2,1,0,9,8,7,6,5,4],[2,1,0,9,8,7,6,5,4,3],[1,0,9,8,7,6,5,4,3,2]]
# budget = int(3)

# Active instance (small test data):
d = [[1],[0]]
costi = [1,1]
costs = [0,0]
allowed = [1,1]
demand = [[1],[2]]
budget = int(1)
n = len(d)
k = len(demand[0])
M = 10


def main():
    """Run Project model with hardcoded data."""
    # Create instance from hardcoded data
    instance = Instance(
        name="project_hardcode",
        description="Hardcoded 2-node instance for Project model",
        d=d,
        costi=costi,
        costs=costs,
        allowed=allowed,
        demand=demand,
        M=M,
        budget=budget,
    )

    print("PROJECT - Full Profit Maximization Model")
    print("="*60)
    print(f"Instance: {instance.get_num_nodes()} nodes, {instance.get_num_items()} items")
    print(f"Budget: {instance.budget}, M: {instance.M}")
    print("="*60)

    # Build and solve model
    model, handles = build_model_variant_project(instance, solver_name="CBC")
    status = model.optimize()

    # Print results (original format)
    if hasattr(model, 'objective_value') and model.objective_value is not None:
        objective_value = model.objective_value
        print(f"\nEstimated future profit: {objective_value}")

    print(f"\nSelected nodes (facility location variables):")
    for i in range(len(handles.x)):
        var_value = model.var_by_name(f'x_{i}').x
        print(f"  x_{i} = {var_value}")

    # Use comprehensive reporting
    from reader.report import summarize_solution
    summary = summarize_solution(model, handles, instance, "project", verbose=False)
    print_summary(summary, verbose=False)


if __name__ == "__main__":
    main()