"""
ITR1 model - Coverage maximization variant.

Original script refactored to use the comprehensive reader library.
Remains runnable as a standalone script.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from reader import Instance, build_model_variant_itr1
from reader.report import print_summary

# Hardcoded instance data (for backward compatibility with original script)
d = ((0,1,2,3,4,6,8),
     (0,1,2,3,4,5,6,7),
     (0,1,2,3,4,6,7),
     (0,1,2,3,4,6,7),
     (0,1,2,3,4,5,6,7),
     (1,4,6),
     (0,1,2,3,4,5,6,7),
     (1,2,3,4,6),
     (0,8))


def main():
    """Run ITR1 model with hardcoded data."""
    # Create instance from hardcoded data
    instance = Instance(
        name="itr1_hardcoded",
        description="Hardcoded 9-node instance for ITR1",
        d=[list(row) for row in d],
        budget=float('inf'),  # No budget constraint in original ITR1
    )

    print("ITR1 - Coverage Minimization Model")
    print("="*50)
    print(f"Instance: {instance.get_num_nodes()} nodes")
    print("="*50)

    # Build and solve model
    model, handles = build_model_variant_itr1(instance, solver_name="CBC")
    status = model.optimize()

    # Print results
    if hasattr(model, 'objective_value') and model.objective_value is not None:
        objective_value = model.objective_value
        print(f"\nEstimated future profit: {objective_value}")

    print(f"\nSelected nodes:")
    for i in range(len(handles.x)):
        var_value = model.var_by_name(f'x_{i}').x
        print(f"  x_{i} = {var_value}")

    # Use comprehensive reporting
    from reader.report import summarize_solution
    summary = summarize_solution(model, handles, instance, "itr1", verbose=False)
    print_summary(summary, verbose=False)


if __name__ == "__main__":
    main()