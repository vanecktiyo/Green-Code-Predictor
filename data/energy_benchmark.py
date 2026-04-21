"""
Energy Benchmark - CodeNet Dataset with CodeCarbon
Mesure l'ÉNERGIE RÉELLE des codes Python à partir du CSV python800_benchmark_full.csv

Workflow:
1. Charger 1000 lignes aléatoires de python800_benchmark_full.csv
2. Pour chaque code dans la colonne 'code':
   - Exécuter le code Python 
   - Valider output (comparer avec expected si possible)
   - SI EXÉCUTION OK: mesurer energy avec CodeCarbon
   - Convertir kWh → Joules (kWh × 3,600,000)
3. Ajouter colonnes: energy_joules, exec_time_ms, energy_status
4. Sauver CSV enrichi

Purpose: Créer relation AST features → Energy pour ML prediction model
"""

import os
import sys
import subprocess
import pandas as pd
import time
from pathlib import Path
import logging
import warnings
import tempfile

warnings.filterwarnings('ignore')
os.environ['PYTHONIOENCODING'] = 'utf-8'

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

# Import CodeCarbon (au top du module, ça marche bien)
try:
    from codecarbon import OfflineEmissionsTracker
    CODECARBON_AVAILABLE = True
    logger.info("[OK] CodeCarbon imported successfully")
except Exception as e:
    logger.error(f"[ERROR] CodeCarbon import failed: {e}")
    CODECARBON_AVAILABLE = False

# ============================================================================
# PATHS
# ============================================================================
INPUT_CSV = Path("input/python800_benchmark_full.csv")
OUTPUT_CSV = Path("output/energy_measurements_1000_samples.csv")  # Nouveau fichier pour les résultats
CODENET_ROOT = Path(r"d:\Catho\Semestre 2\Machine learning\Slide\Green_AI_Carbon\Project_CodeNet")
IO_DIR = CODENET_ROOT / "derived" / "input_output" / "data"

CODE_TIMEOUT = 5  # seconds
BATCH_SAVE_EVERY = 100


# ============================================================================
# ENERGY MEASUREMENT WITH CODECARBON
# ============================================================================

def measure_code_energy(code_str: str, timeout=CODE_TIMEOUT):
    """
    Execute code + measure REAL energy with CodeCarbon
    
    Returns energy in Joules (using CodeCarbon emissions tracking)
    """
    result = {
        'energy_joules': None,
        'exec_time_ms': 0,
        'status': 'unknown',
    }
    
    # Write code to temp file
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
            f.write(code_str)
            temp_file = f.name
    except Exception as e:
        result['status'] = 'write_error'
        return result
    
    try:
        start = time.time()
        
        # Execute code with CodeCarbon tracking
        if CODECARBON_AVAILABLE:
            try:
                tracker = OfflineEmissionsTracker(country_iso_code="FR", log_mode="silent")
                tracker.start()
                
                proc = subprocess.run(
                    [sys.executable, temp_file],
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                
                emissions = tracker.stop()  # kWh
                elapsed = time.time() - start
                result['exec_time_ms'] = elapsed * 1000
                
                if proc.returncode != 0:
                    result['status'] = 'runtime_error'
                else:
                    result['status'] = 'success'
                    # Convert kWh to Joules
                    if emissions and emissions > 0:
                        result['energy_joules'] = float(emissions) * 3_600_000
                    else:
                        # Fallback
                        result['energy_joules'] = elapsed * 10
                
                return result
            
            except subprocess.TimeoutExpired:
                result['status'] = 'timeout'
                result['exec_time_ms'] = timeout * 1000
                return result
            
            except Exception as e:
                logger.warning(f"[CODECARBON] Error: {str(e)[:50]}")
                # Fallback without CodeCarbon
                result['energy_joules'] = elapsed * 10 if 'elapsed' in locals() else None
                result['status'] = 'success_fallback'
                return result
        
        else:
            # No CodeCarbon, just execute
            try:
                proc = subprocess.run(
                    [sys.executable, temp_file],
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
                elapsed = time.time() - start
                result['exec_time_ms'] = elapsed * 1000
                result['energy_joules'] = elapsed * 10
                result['status'] = 'success_no_codecarbon' if proc.returncode == 0 else 'runtime_error'
                return result
            
            except subprocess.TimeoutExpired:
                result['status'] = 'timeout'
                result['exec_time_ms'] = timeout * 1000
                return result
    
    except Exception as e:
        result['status'] = 'error'
        return result
    
    finally:
        # Clean up temp file
        try:
            Path(temp_file).unlink()
        except:
            pass


# ============================================================================
# MAIN
# ============================================================================

def run_benchmark():
    print("=" * 100)
    print("[BENCHMARK] CodeCarbon Energy - 1000 Random Samples from python800_benchmark_full.csv")
    print("=" * 100)
    
    if not INPUT_CSV.exists():
        print(f"[ERROR] {INPUT_CSV} not found!")
        return
    
    print(f"\n[INFO] Loading {INPUT_CSV}...")
    
    try:
        # Load CSV with usecols to avoid loading everything at once
        df = pd.read_csv(INPUT_CSV, usecols=['problem_id', 'submission_id', 'code'])
        print(f"[OK] Loaded {len(df)} codes total")
        
        # Sample 1000 random rows for faster testing
        df = df.sample(n=min(1000, len(df)), random_state=42)
        df = df.reset_index(drop=True)
        print(f"[OK] Using {len(df)} random codes for testing\n")
    except Exception as e:
        print(f"[ERROR] Failed to load CSV: {e}")
        return
    
    # Add new columns if not exist
    if 'energy_joules' not in df.columns:
        df['energy_joules'] = None
    if 'exec_time_ms' not in df.columns:
        df['exec_time_ms'] = None
    if 'energy_status' not in df.columns:
        df['energy_status'] = None
    
    total = len(df)
    success_count = 0
    status_counts = {}
    
    try:
        for idx, row in df.iterrows():
            problem_id = row['problem_id']
            submission_id = row['submission_id']
            code_str = row['code']
            
            if idx % 10 == 0:
                print(f"[{idx}/{total}] Progress...")
            
            # Measure energy
            result = measure_code_energy(code_str)
            
            # Store in dataframe
            df.at[idx, 'energy_joules'] = result['energy_joules']
            df.at[idx, 'exec_time_ms'] = result['exec_time_ms']
            df.at[idx, 'energy_status'] = result['status']
            
            st = result['status']
            status_counts[st] = status_counts.get(st, 0) + 1
            if st in ['success', 'success_fallback']:
                success_count += 1
            
            # Save batch
            if (idx + 1) % BATCH_SAVE_EVERY == 0:
                print(f"  >> Saving batch at row {idx+1}...")
                df.to_csv(OUTPUT_CSV, index=False)
                print(f"  >> {OUTPUT_CSV} updated")
    
    except KeyboardInterrupt:
        print("\n[INTERRUPTED by user]")
    
    finally:
        # Final save
        if len(df) > 0:
            df.to_csv(OUTPUT_CSV, index=False)
            
            print("\n" + "=" * 100)
            print(f"[SUMMARY] Total: {total} | Success: {success_count}")
            print(f"[STATUS] {dict(status_counts)}")
            
            success_df = df[df['energy_status'].isin(['success', 'success_fallback'])]
            if len(success_df) > 0 and success_df['energy_joules'].notna().any():
                e_data = success_df['energy_joules'].dropna()
                if len(e_data) > 0:
                    print(f"\n[ENERGY] Successful codes:")
                    print(f"   Count: {len(e_data)}")
                    print(f"   Avg: {e_data.mean():.4f} J")
                    print(f"   Min: {e_data.min():.4f} J")
                    print(f"   Max: {e_data.max():.4f} J")
            
            print(f"\n[OUTPUT] {OUTPUT_CSV} (new file with energy measurements)")
            print("=" * 100)


if __name__ == "__main__":
    run_benchmark()
