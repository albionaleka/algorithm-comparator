"""Dataset generation and benchmarking (GUI-independent)."""

from .benchmark import (
    REPETITIONS,
    RESULTS_CSV,
    BenchmarkCancelled,
    ExperimentResult,
    environment_info,
    run_experiment,
    run_experiment_isolated,
    save_results,
)
from .dataset_generator import DATASET_SIZES, DISTRIBUTIONS, generate_datasets

__all__ = [
    "DATASET_SIZES",
    "DISTRIBUTIONS",
    "REPETITIONS",
    "RESULTS_CSV",
    "BenchmarkCancelled",
    "ExperimentResult",
    "environment_info",
    "generate_datasets",
    "run_experiment",
    "run_experiment_isolated",
    "save_results",
]
