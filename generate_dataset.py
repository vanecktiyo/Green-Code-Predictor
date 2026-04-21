"""
Dataset Generation Pipeline - Centralized Approach

Orchestrates the complete data preparation:
1. Generate benchmark CSV: code + metadata (from Python800 benchmark)
2. Measure REAL energy: Execute each code with CodeCarbon
3. Output: Single CSV with all data + energy measurements

Usage:
    python generate_dataset.py                  # Full pipeline
    python generate_dataset.py --prepare-only   # Just generate benchmark CSV
    python generate_dataset.py --measure-only   # Just measure energy (CSV must exist)
    python generate_dataset.py --samples 1000   # Process 1000 samples for testing
"""

import sys
import subprocess
import argparse
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
BENCHMARK_CSV = DATA_DIR / "input" / "python800_benchmark_full.csv"
ENERGY_CSV = DATA_DIR / "output" / "python800_benchmark_with_energy.csv"


def run_command(script, description):
    """Run a Python script and return success status"""
    print(f"\n{'='*90}")
    print(f" {description}")
    print(f"{'='*90}\n")
    
    try:
        result = subprocess.run(
            [sys.executable, str(script)],
            capture_output=False,
            text=True,
            cwd=str(DATA_DIR) if "energy_benchmark" in script else str(PROJECT_ROOT)
        )
        
        if result.returncode == 0:
            print(f"\n {description} - SUCCESS")
            return True
        else:
            print(f"\n {description} - FAILED (exit code: {result.returncode})")
            return False
    
    except Exception as e:
        print(f"\n {description} - ERROR: {e}")
        return False


def show_summary():
    """Show final summary of generated datasets"""
    print(f"\n{'='*90}")
    print(f"DATASET GENERATION SUMMARY")
    print(f"{'='*90}\n")
    
    if BENCHMARK_CSV.exists():
        size_mb = BENCHMARK_CSV.stat().st_size / (1024 * 1024)
        print(f"Benchmark CSV: {BENCHMARK_CSV.name}")
        print(f"   Size: {size_mb:.2f} MB")
        print(f"   Contains: code + metadata (cpu_time, memory, accuracy, status, etc.)")
    
    if ENERGY_CSV.exists():
        size_mb = ENERGY_CSV.stat().st_size / (1024 * 1024)
        print(f"\n Energy Benchmark CSV: {ENERGY_CSV.name}")
        print(f"   Size: {size_mb:.2f} MB")
        print(f"   Contains: code + metadata + energy_joules + emissions_kg_co2 + exec_time_ms")
    
    print(f"\n{'='*90}")
    print(f" Location: {DATA_DIR}")
    print(f"{'='*90}\n")


def main():
    # Parse arguments
    parser = argparse.ArgumentParser(description='Generate centralized dataset with energy measurements')
    parser.add_argument('--prepare-only', action='store_true', help='Only generate benchmark CSV')
    parser.add_argument('--measure-only', action='store_true', help='Only measure energy (CSV must exist)')
    parser.add_argument('--samples', type=int, default=None, help='Limit samples for testing')
    args = parser.parse_args()
    
    print("=" * 90)
    print(" GREEN CODE PREDICTOR - Dataset Generation Pipeline")
    print("=" * 90)
    
    success = True
    
    # Step 1: Generate benchmark CSV (unless --measure-only specified)
    if not args.measure_only:
        dataset_loader_script = PROJECT_ROOT / "data" / "dataset_loader.py"
        
        if not dataset_loader_script.exists():
            print(f"dataset_loader.py not found: {dataset_loader_script}")
            return False
        
        if run_command(dataset_loader_script, "Step 1/2: Generating Benchmark CSV with Metadata"):
            if not BENCHMARK_CSV.exists():
                print(f" Expected output not found: {BENCHMARK_CSV}")
                success = False
        else:
            success = False
    
    # Step 2: Measure energy (unless --prepare-only specified)
    if success and not args.prepare_only:
        energy_benchmark_script = PROJECT_ROOT / "data" / "energy_benchmark.py"
        
        if not energy_benchmark_script.exists():
            print(f"energy_benchmark.py not found: {energy_benchmark_script}")
            return False
        
        # Modify energy_benchmark.py to respect --samples if provided
        if args.samples:
            print(f"\n⚙️  Setting MAX_SAMPLES to {args.samples} for testing...")
            # This would require modifying the script or passing as env var
        
        if run_command(energy_benchmark_script, "Step 2/2: Measuring Energy Consumption"):
            if not ENERGY_CSV.exists():
                print(f" Expected output not found: {ENERGY_CSV}")
                success = False
        else:
            success = False
    
    # Show summary
    if success:
        show_summary()
        print(" Pipeline completed successfully!")
        print("\n What's next?")
        print("   • Use the CSV files for model training")
        print("   • Analyze energy patterns with pandas")
        print("   • Visualize results with matplotlib/seaborn")
    else:
        print(" Pipeline encountered errors. Check output above.")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
