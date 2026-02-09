"""
Model builders for different MIP optimization variants.

Provides unified interface for building itr1, itr2, and project-style models.
"""

import mip
from dataclasses import dataclass
from typing import Optional
from .instance import Instance


@dataclass
class ModelHandles:
    """
    Handles to important variables for post-solution analysis.
    """
    model: mip.Model
    x: Optional[list] = None  # binary selection variables
    y: Optional[list] = None  # capacity variables (project)
    z: Optional[list] = None  # supply variables (project)
    other_vars: dict = None  # other important variables by name

    def __post_init__(self):
        if self.other_vars is None:
            self.other_vars = {}


def build_model_variant_itr1(
    instance: Instance,
    solver_name: str = "CBC",
    time_limit: Optional[int] = None,
) -> tuple[mip.Model, ModelHandles]:
    """
    Build the itrAS itr1 model variant.

    Model: Minimize number of selected nodes subject to coverage constraints.
    Constraint: Each node must be covered by at least one selected neighbor.

    Instance requirements: d (adjacency list)
    """
    m = mip.Model(solver_name=solver_name)

    if time_limit:
        m.max_seconds = time_limit

    n = instance.get_num_nodes()
    d = instance.d

    # Variables
    x = [m.add_var(var_type=mip.BINARY, name=f'x_{i}') for i in range(n)]
    wout = [m.add_var(var_type=mip.BINARY, name=f'wout_{i}') for i in range(n)]
    win = [m.add_var(var_type=mip.BINARY, name=f'win_{i}') for i in range(n)]

    # Coverage constraint: each node must be covered
    for i in range(n):
        m += mip.xsum(x[d[i][j]] for j in range(len(d[i]))) >= 1

    # Objective: minimize number of selected nodes
    m.objective = mip.minimize(mip.xsum(x[i] for i in range(n)))

    handles = ModelHandles(model=m, x=x, other_vars={"wout": wout, "win": win})

    return m, handles


def build_model_variant_itr2(
    instance: Instance,
    solver_name: str = "CBC",
    time_limit: Optional[int] = None,
) -> tuple[mip.Model, ModelHandles]:
    """
    Build the ITR2 model variant.

    Model: Maximize profit subject to budget and non-overlap constraints.
    Constraint: Each node's neighborhood has at most one selected facility.
    Constraint: Total cost <= budget.

    Instance requirements: d, cost, budget
    """
    m = mip.Model(solver_name=solver_name)

    if time_limit:
        m.max_seconds = time_limit

    n = instance.get_num_nodes()
    d = instance.d

    if instance.cost is None:
        raise ValueError("ITR2 model requires 'cost' field in instance")
    cost = instance.cost

    # Calculate supply for each node (sum of neighbor indices)
    supply = [0] * n
    for i in range(n):
        for j in range(len(d[i])):
            supply[i] += d[i][j]

    # Variables
    x = [m.add_var(var_type=mip.BINARY, name=f'x_{i}') for i in range(n)]
    wout = [m.add_var(var_type=mip.BINARY, name=f'wout_{i}') for i in range(n)]
    win = [m.add_var(var_type=mip.BINARY, name=f'win_{i}') for i in range(n)]

    # Non-overlap constraint: at most one selected per neighborhood
    for i in range(n):
        m += mip.xsum(x[d[i][j]] for j in range(len(d[i]))) <= 1

    # Budget constraint
    m += mip.xsum(cost[i] * x[i] for i in range(n)) <= instance.budget

    # Objective: maximize (supply - cost) for selected nodes
    m.objective = mip.maximize(
        mip.xsum(x[i] * (supply[i] - cost[i]) for i in range(n))
    )

    handles = ModelHandles(
        model=m,
        x=x,
        other_vars={"wout": wout, "win": win, "supply": supply, "cost": cost},
    )

    return m, handles


def build_model_variant_project(
    instance: Instance,
    solver_name: str = "CBC",
    time_limit: Optional[int] = None,
) -> tuple[mip.Model, ModelHandles]:
    """
    Build the 'project' model variant.

    Model: Maximize profit from supply minus installation and variable costs.
    Constraints: Budget, capacity, non-overlap, flow balance.

    Instance requirements: d, costi, costs, allowed, demand, budget, M
    """
    m = mip.Model(solver_name=solver_name)

    if time_limit:
        m.max_seconds = time_limit

    n = instance.get_num_nodes()
    k = instance.get_num_items()
    d = instance.d

    # Validate required fields
    if instance.costi is None:
        raise ValueError("Project model requires 'costi' field in instance")
    if instance.costs is None:
        raise ValueError("Project model requires 'costs' field in instance")
    if instance.allowed is None:
        raise ValueError("Project model requires 'allowed' field in instance")
    if instance.demand is None:
        raise ValueError("Project model requires 'demand' field in instance")
    if instance.M is None:
        raise ValueError("Project model requires 'M' field in instance")

    costi = instance.costi
    costs = instance.costs
    allowed = instance.allowed
    demand = instance.demand
    M = instance.M

    # Calculate superdemand: sum of demands in each node's coverage area
    superdemand = [[0 for _ in range(k)] for _ in range(n)]
    for i in range(n):
        for j in range(k):
            for l in range(len(d[i])):
                # Guard against invalid neighbor indices
                neighbor = d[i][l]
                if 0 <= neighbor < len(demand):
                    superdemand[i][j] += demand[neighbor][j]

    # Variables
    r = [m.add_var(var_type='C', name=f'r_{i}') for i in range(n)]
    x = [m.add_var(var_type=mip.BINARY, name=f'x_{i}') for i in range(n)]
    y = [
        [m.add_var(var_type='C', name=f'y_{i}_{j}') for j in range(k)]
        for i in range(n)
    ]
    z = [
        [m.add_var(var_type='C', name=f'z_{i}_{j}') for j in range(k)]
        for i in range(n)
    ]
    jalu = [m.add_var(var_type='C', name=f'jalu_{i}') for i in range(n)]
    nihar = [m.add_var(var_type='C', name=f'nihar_{i}') for i in range(n)]

    # Constraint: supply cannot exceed superdemand
    for i in range(n):
        for j in range(k):
            m += z[i][j] <= superdemand[i][j]  # cannot exceed demand
            m += z[i][j] <= y[i][j] * M  # cannot exceed capacity * M

    # Constraint: calculate total supply per node
    for i in range(n):
        m += jalu[i] == mip.xsum(z[i][j] for j in range(k))

    # Constraint: capacity limits
    for i in range(n):
        m += mip.xsum(y[i][j] for j in range(k)) <= x[i] * k  # requires node selection
        m += (
            mip.xsum(y[i][j] for j in range(k)) <= allowed[i] * k
        )  # capacity constraint

    # Budget constraint: total installation + variable cost
    q = mip.xsum(x[i] * costi[i] for i in range(n)) + mip.xsum(
        costs[i] * (mip.xsum(y[i][j] for j in range(k)) / k) for i in range(n)
    )
    m += q <= instance.budget

    # Non-overlap constraint
    V = range(n)
    for i in V:
        m += mip.xsum(x[d[i][j]] for j in range(len(d[i]))) <= 1

    # Auxiliary constraint
    for i in range(n):
        m += nihar[i] <= jalu[i]
        m += nihar[i] <= x[i] * M * n * k

    # Objective: maximize profit (supply - costs)
    m.objective = mip.maximize(mip.xsum(nihar[i] for i in range(n)) - q)

    handles = ModelHandles(
        model=m,
        x=x,
        y=y,
        z=z,
        other_vars={
            "jalu": jalu,
            "nihar": nihar,
            "costi": costi,
            "costs": costs,
            "demand": demand,
            "superdemand": superdemand,
        },
    )

    return m, handles


def solve_variant(
    variant: str,
    instance: Instance,
    solver_name: str = "CBC",
    time_limit: Optional[int] = None,
) -> tuple[mip.Model, ModelHandles]:
    """
    Build and solve a model variant.

    Args:
        variant: 'itr1', 'itr2', or 'project'
        instance: Instance object
        solver_name: Solver name (default 'CBC')
        time_limit: Optional time limit in seconds

    Returns:
        tuple of (model, handles)

    Raises:
        ValueError: For unknown variant names
    """
    variant = variant.lower()

    builders = {
        "itr1": build_model_variant_itr1,
        "itr2": build_model_variant_itr2,
        "project": build_model_variant_project,
    }

    if variant not in builders:
        raise ValueError(f"Unknown variant: {variant}. Choose from: {list(builders.keys())}")

    builder = builders[variant]
    model, handles = builder(instance, solver_name=solver_name, time_limit=time_limit)

    status = model.optimize()

    return model, handles