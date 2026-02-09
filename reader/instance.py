"""
Instance schema and loaders for problem instances.

Supports JSON format with validation for all three model variants.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
import json
from pathlib import Path


@dataclass
class Instance:
    """
    Standardized problem instance format supporting all model variants.

    Core fields (required by all variants):
        d: Adjacency/coverage list - for each node, list of neighbor indices
        budget: Maximum total cost allowed
    """

    # Core problem data
    d: List[List[int]]  # adjacency/coverage list

    # Optional fields for different variants
    # For itr2 and project variants
    cost: Optional[List[float]] = None  # simple cost per node (itr2)

    # For project variant only
    costi: Optional[List[float]] = None  # installation cost per node
    costs: Optional[List[float]] = None  # variable cost coefficient
    allowed: Optional[List[float]] = None  # max capacity factor per node
    demand: Optional[List[List[float]]] = None  # demand matrix [node][item]
    M: Optional[float] = None  # Big-M constant for supply constraints

    # Budget constraint
    budget: float = float('inf')

    # Instance metadata (optional)
    name: str = "unnamed"
    description: str = ""

    def validate(self) -> tuple[bool, List[str]]:
        """
        Validate instance data consistency.
        Returns (is_valid, list_of_errors)
        """
        errors = []
        n = len(self.d)

        # Check d is non-empty and all entries are lists
        if n == 0:
            errors.append("Adjacency list 'd' cannot be empty")

        # Check cost dimensions if provided
        if self.cost is not None:
            if len(self.cost) != n:
                errors.append(f"cost length {len(self.cost)} != d length {n}")

        # Check costi dimensions if provided
        if self.costi is not None:
            if len(self.costi) != n:
                errors.append(f"costi length {len(self.costi)} != d length {n}")

        # Check costs dimensions if provided
        if self.costs is not None:
            if len(self.costs) != n:
                errors.append(f"costs length {len(self.costs)} != d length {n}")

        # Check allowed dimensions if provided
        if self.allowed is not None:
            if len(self.allowed) != n:
                errors.append(f"allowed length {len(self.allowed)} != d length {n}")

        # Check demand dimensions if provided
        if self.demand is not None:
            if len(self.demand) != n:
                errors.append(f"demand rows {len(self.demand)} != d length {n}")
            k = len(self.demand[0]) if self.demand else 0
            if k == 0:
                errors.append("demand matrix has zero columns")
            else:
                for i, row in enumerate(self.demand):
                    if len(row) != k:
                        errors.append(
                            f"demand row {i} length {len(row)} != expected {k}"
                        )

        # Check adjacency indices are valid
        for i, neighbors in enumerate(self.d):
            for j, neighbor in enumerate(neighbors):
                if not 0 <= neighbor < n:
                    errors.append(
                        f"d[{i}][{j}] = {neighbor} is out of bounds [0, {n})"
                    )

        # Check budget is non-negative
        if self.budget < 0:
            errors.append(f"budget {self.budget} cannot be negative")

        return len(errors) == 0, errors

    def get_num_nodes(self) -> int:
        """Number of nodes in the instance."""
        return len(self.d)

    def get_num_items(self) -> int:
        """Number of items (only for project variant)."""
        if self.demand:
            return len(self.demand[0]) if self.demand else 0
        return 0

    def summary(self) -> Dict[str, Any]:
        """Return a summary dict of the instance."""
        n = self.get_num_nodes()
        k = self.get_num_items()

        summary = {
            "name": self.name,
            "nodes": n,
            "items": k if k > 0 else None,
            "budget": self.budget,
            "has_cost": self.cost is not None,
            "has_costi": self.costi is not None,
            "has_costs": self.costs is not None,
            "has_allowed": self.allowed is not None,
            "has_demand": self.demand is not None,
        }

        if description := self.description:
            summary["description"] = description

        return summary


def load_instance_json(path: str) -> Instance:
    """
    Load an instance from a JSON file.

    Expected JSON structure:
    {
        "name": "instance_name",
        "description": "Description text",
        "d": [[neighbors_of_node_0], [neighbors_of_node_1], ...],
        "budget": 10.0,
        "cost": [1, 2, 3, ...],
        "costi": [1, 2, 3, ...],
        "costs": [0.5, 1, 1.5, ...],
        "allowed": [0.1, 0.1, ...],
        "demand": [[row0], [row1], ...],
        "M": 10
    }

    Fields are optional based on the model variant being used.
    """
    path_obj = Path(path)

    if not path_obj.exists():
        raise FileNotFoundError(f"Instance file not found: {path}")

    if not path_obj.suffix.lower() == ".json":
        raise ValueError(f"Expected .json file, got: {path_obj.suffix}")

    with open(path_obj, "r") as f:
        data = json.load(f)

    # Create instance with available fields
    instance = Instance(
        name=data.get("name", path_obj.stem),
        description=data.get("description", ""),
        d=data.get("d", []),
        budget=data.get("budget", float("inf")),
        cost=data.get("cost"),
        costi=data.get("costi"),
        costs=data.get("costs"),
        allowed=data.get("allowed"),
        demand=data.get("demand"),
        M=data.get("M", 10),
    )

    # Validate
    is_valid, errors = instance.validate()
    if not is_valid:
        error_msg = f"Instance validation failed:\n" + "\n".join(
            f"  - {e}" for e in errors
        )
        raise ValueError(error_msg)

    return instance


def save_instance_json(instance: Instance, path: str) -> None:
    """
    Save an instance to a JSON file.
    """
    data = {
        "name": instance.name,
        "description": instance.description,
        "d": instance.d,
        "budget": instance.budget,
    }

    # Add optional fields if present
    if instance.cost is not None:
        data["cost"] = instance.cost
    if instance.costi is not None:
        data["ocsti"] = instance.costi
    if instance.costs is not None:
        data["costs"] = instance.costs
    if instance.allowed is not None:
        data["allowed"] = instance.allowed
    if instance.demand is not None:
        data["demand"] = instance.demand
    if instance.M is not None:
        data["M"] = instance.M

    with open(path, "w") as f:
        json.dump(data, f, indent=2)