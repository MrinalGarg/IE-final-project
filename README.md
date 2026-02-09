# IE Final Project - MIP Optimization Models

Course project implementing Mixed-Integer Programming models for facility location and coverage optimization.

## Overview

This project contains three MIP optimization variants:
- **ITR1**: Coverage minimization - minimize number of facilities while covering all nodes
- **ITR2**: Profit maximization with budget constraint
- **PROJECT**: Full model with capacity, demand, and cost constraints

## Comprehensive Reader

The project includes a comprehensive "reader" system for loading instances, running variants, and analyzing results.

### Features

- **Instance Loading**: Load problem data from JSON files (no hardcoding required)
- **Multiple Variants**: Run one or all model variants in a single command
- **Comprehensive Reporting**: Detailed solutions including status, objective, selected facilities, costs, and supply
- **Export Options**: Save results to JSON (detailed) or CSV (tabular) formats
- **CLI Interface**: Easy-to-use command-line interface for batch runs

### Instance JSON Format

```json
{
  "name": "instance_name",
  "description": "Description of the problem",
  "d": [[0, 1, 2], [1, 2, 3], ...],      // Adjacency/coverage list (required)
  "budget": 10.0,                          // Budget constraint (optional)
  "cost": [1, 2, 3, ...],                  // Cost per node for itr2 (optional)
  "costi": [1, 2, 3, ...],                 // Installation cost for project (optional)
  "costs": [0.5, 1, ...],                  // Variable cost coefficient for project (optional)
  "allowed": [0.1, 0.1, ...],              // Capacity factor per node for project (optional)
  "demand": [[row0], [row1], ...],         // Demand matrix for project (optional)
  "M": 10                                   // Big-M constant for project (optional)
}
```

### CLI Usage

Run a single variant:
```bash
python -m reader.cli --instance instances/sample.json --variant itr1
```

Run all variants with detailed output:
```bash
python -m reader.cli -i instances/sample.json --variant all --verbose
```

Export results to JSON and CSV:
```bash
python -m reader.cli -i instances/sample.json --variant all --export results.json --export-csv results.csv
```

Use a different solver and time limit:
```bash
python -m reader.cli -i instances/sample.json --variant project --solver CBC --time-limit 30
```

### CLI Options

```
  -i, --instance PATH       Path to instance JSON file
  -v, --variant VARIANTS    Model variant: itr1, itr2, project, or all (default: all)
  -e, --export PATH         Export results to JSON file
  --export-csv PATH         Export results to CSV file
  --verbose                 Print detailed variable and constraint information
  --solver SOLVER           MIP solver: CBC, GUROBI, CPLEX, SCIP (default: CBC)
  --time-limit SECONDS      Time limit per solve in seconds
  --quiet                   Suppress console output
```

## Sample Instances

The project includes two sample instances:

- **instances/sample.json**: Small 2-node instance for quick testing
- **instances/sample_9node.json**: 9-node instance matching original hardcoded data

## Original Scripts

The original scripts (`itr1.py`, `itr2.py`, `project.py`) have been refactored to use the comprehensive reader library but remain runnable:

```bash
python itr1.py      # Run ITR1 variant
python itr2.py      # Run ITR2 variant
python project.py   # Run Project variant
```

## Example Workflow

1. Create an instance file (`my_instance.json`) following the JSON format
2. Run all variants and export results:
   ```bash
   python -m reader.cli -i my_instance.json --variant all --export my_results.json --verbose
   ```
3. Analyze the exported JSON results or read the console output

## Programmatic Usage

You can also use the reader library in your own Python code:

```python
from reader import load_instance_json, build_model_variant_itr2
from reader.report import summarize_solution, print_summary

# Load instance
instance = load_instance_json("instances/sample.json")

# Build and solve model
model, handles = build_model_variant_itr2(instance)
model.optimize()

# Get comprehensive summary
summary = summarize_solution(model, handles, instance, "itr2")

# Print or export
print_summary(summary)
```

## Requirements

- Python 3.8+
- `mip` library: `pip install mip`

## Project Structure

```
IE-final-project/
├── README.md
├── itr1.py                     # Refactored ITR1 script
├── itr2.py                     # Refactored ITR2 script
├── project.py                  # Refactored Project script
├── reader/                     # Comprehensive reader package
│   ├── __init__.py
│   ├── instance.py            # Instance schema and loaders
│   ├── models.py              # Model builders for all variants
│   ├── report.py              # Reporting and export utilities
│   └── cli.py                 # Command-line interface
└── instances/
    ├── sample.json            # Small 2-node example
    └── sample_9node.json      # 9-node example
```