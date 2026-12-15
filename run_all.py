"""Run all six projects in order and then the tests.

    python run_all.py
"""
import subprocess
import sys

STEPS = [
    "01_retirement_monte_carlo/run.py",
    "02_portfolio_builder/run.py",
    "03_client_dashboard/build_dataset.py",
    "04_rebalancing_tax_loss_harvesting/run.py",
    "05_roth_conversion/run.py",
    "06_backtester/run.py",
]

for step in STEPS:
    result = subprocess.run([sys.executable, step])
    if result.returncode != 0:
        sys.exit(f"\nStopped: {step} failed. Copy the error above into Claude Code.")

subprocess.run([sys.executable, "-m", "pytest", "-q"])
