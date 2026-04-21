"""
CodeNet Dataset Loader
Loads Project CodeNet Python800 benchmark WITH REAL METADATA from CSV files.
- Code: From Project_CodeNet_Python800/ directory
- Metadata: From Project_CodeNet/metadata/ CSV files (cpu_time, memory, accuracy, status, etc.)
"""

import pandas as pd
import os
from pathlib import Path
from typing import List, Tuple, Optional, Dict
import logging
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CodeNetLoader:
    """Loader for Project CodeNet Python800 benchmark dataset"""
    
    def __init__(self, base_path: str):
        """
        Initialize loader using Python800 benchmark + metadata CSVs
        
        Args:
            base_path: Path to Project_CodeNet directory
        """
        self.base_path = Path(base_path)
        # Benchmark: ~240K verified Python files
        self.benchmark_path = self.base_path / "derived" / "benchmarks" / "Project_CodeNet_Python800"
        # Metadata: CSV files with cpu_time, memory, accuracy, status, etc.
        self.metadata_path = self.base_path / "metadata"
        
        # Verify paths exist
        if not self.benchmark_path.exists():
            raise FileNotFoundError(
                f"Python800 benchmark not found: {self.benchmark_path}\n"
                f"Expected: {self.base_path}/derived/benchmarks/Project_CodeNet_Python800"
            )
        
        if not self.metadata_path.exists():
            raise FileNotFoundError(
                f"Metadata directory not found: {self.metadata_path}\n"
                f"Expected: {self.base_path}/metadata"
            )
        
        # Cache for metadata CSVs (load once, reuse)
        self._metadata_cache = {}
        
        logger.info(f"✓ Using Python800 benchmark: {self.benchmark_path}")
        logger.info(f"  ✓ ~240K verified Python files")
        logger.info(f"✓ Using metadata: {self.metadata_path}")
        logger.info(f"  ✓ CSV files with cpu_time, memory, accuracy, status")
    
    def get_all_benchmark_files(self) -> List[Tuple[str, str]]:
        """
        Get all Python files from Python800 benchmark (pre-accepted)
        
        Returns:
            List of (problem_id, filename) tuples. NO filtering needed - already Python + Accepted!
        """
        submissions = []
        
        # Iterate through problem folders in Python800 benchmark
        for problem_dir in sorted(self.benchmark_path.glob("p*")):
            if not problem_dir.is_dir():
                continue
            
            problem_id = problem_dir.name
            
            # Get all .py files in this problem folder (already pre-accepted!)
            for code_file in problem_dir.glob("*.py"):
                submissions.append((problem_id, code_file.name))
        
        logger.info(f"✓ Found {len(submissions)} pre-filtered Python submissions in benchmark")
        return submissions
    
    def load_code(self, problem_id: str, filename: str) -> Optional[str]:
        """
        Load source code from benchmark
        
        Args:
            problem_id: Problem ID (e.g., "p00001")
            filename: Python filename (e.g., "s300682070.py")
            
        Returns:
            Source code as string or None if not found
        """
        code_path = self.benchmark_path / problem_id / filename
        
        if not code_path.exists():
            logger.warning(f"Code file not found: {code_path}")
            return None
        
        try:
            with open(code_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading code: {e}")
            return None
    
    def load_metadata_for_problem(self, problem_id: str) -> Dict[str, Dict]:
        """
        Load metadata CSV for a specific problem
        Returns a dict mapping submission_id -> row data
        
        Args:
            problem_id: Problem ID (e.g., "p00000")
            
        Returns:
            Dict with submission_id as key, metadata dict as value
        """
        # Check cache first
        if problem_id in self._metadata_cache:
            return self._metadata_cache[problem_id]
        
        csv_path = self.metadata_path / f"{problem_id}.csv"
        
        if not csv_path.exists():
            return {}
        
        try:
            df = pd.read_csv(csv_path, usecols=['submission_id', 'problem_id', 'user_id', 'date', 
                                                  'language', 'status', 'cpu_time', 'memory', 
                                                  'code_size', 'accuracy'])
            
            # Create dict: submission_id -> row as dict
            metadata_dict = {}
            for _, row in df.iterrows():
                submission_id = row['submission_id']
                metadata_dict[submission_id] = {
                    'problem_id': row['problem_id'],
                    'user_id': row['user_id'],
                    'date': row['date'],
                    'language': row['language'],
                    'status': row['status'],
                    'cpu_time': row['cpu_time'],
                    'memory': row['memory'],
                    'code_size': row['code_size'],
                    'accuracy': row['accuracy']
                }
            
            # Cache it
            self._metadata_cache[problem_id] = metadata_dict
            return metadata_dict
            
        except Exception as e:
            logger.error(f"Error reading metadata CSV {csv_path}: {e}")
            return {}
    
    def create_python_benchmark(self, limit: int = None, seed: int = 42) -> pd.DataFrame:
        """
        Create a benchmark dataset from Python800 WITH REAL METADATA
        
        Args:
            limit: Maximum number of submissions (None = all ~240K verified samples)
            seed: Random seed for reproducibility
            
        Returns:
            DataFrame with columns: 
            - problem_id, filename, submission_id, code
            - metadata: cpu_time, memory, accuracy, status, language, etc.
        """
        
        # Get all benchmark files (already Python + Accepted!)
        all_files = self.get_all_benchmark_files()
        
        # Sample dynamically or use all
        if limit and len(all_files) > limit:
            random.seed(seed)
            sampled = random.sample(all_files, limit)
            logger.info(f"  Sampling {limit} / {len(all_files)} files randomly")
        else:
            sampled = all_files
            if limit is None:
                logger.info(f"  ✓ Loading ALL {len(sampled)} benchmark files")
            else:
                logger.info(f"  ✓ Using all {len(sampled)} available files (limit not reached)")
        
        # Load ACTUAL SOURCE CODE + METADATA from disk
        records = []
        current_problem_id = None
        problem_metadata = {}
        
        for problem_id, filename in sampled:
            # Load metadata CSV for this problem (cached)
            if problem_id != current_problem_id:
                problem_metadata = self.load_metadata_for_problem(problem_id)
                current_problem_id = problem_id
            
            # Extract submission_id from filename (s123456.py -> s123456)
            submission_id = Path(filename).stem
            
            # Load code
            code = self.load_code(problem_id, filename)
            if code:
                # Try to find metadata for this submission
                metadata = problem_metadata.get(submission_id, {})
                
                # Only include if it's marked as "Accepted" in metadata
                if metadata.get('status') == 'Accepted':
                    records.append({
                        'problem_id': problem_id,
                        'submission_id': submission_id,
                        'filename': filename,
                        'code': code,  # ← Real Python source code
                        'code_size': len(code),
                        # Metadata from CSV
                        'user_id': metadata.get('user_id', 'Unknown'),
                        'date': metadata.get('date', 0),
                        'language': metadata.get('language', 'Python'),
                        'status': metadata.get('status', 'Unknown'),
                        'cpu_time': metadata.get('cpu_time', 0),
                        'memory': metadata.get('memory', 0),
                        'accuracy': metadata.get('accuracy', '0/0'),
                    })
        
        df = pd.DataFrame(records)
        logger.info(f"✓ Benchmark loaded: {len(df)} valid Python files with metadata")
        
        if len(df) > 0:
            avg_size = df['code_size'].mean()
            logger.info(f"  Average file size: {avg_size:.0f} bytes")
            logger.info(f"  Memory range: {df['memory'].min()} - {df['memory'].max()} KB")
            logger.info(f"  CPU time stats: min={df['cpu_time'].min()}, max={df['cpu_time'].max()}")
        
        return df
    
    def export_to_csv(self, df: pd.DataFrame, output_path: str = "python800_benchmark.csv"):
        """
        Export benchmark dataset to CSV for energy measurement.
        Includes: problem_id, submission_id, filename, code, all metadata
        
        Args:
            df: DataFrame from create_python_benchmark()
            output_path: Where to save the CSV
        """
        try:
            df.to_csv(output_path, index=False, encoding='utf-8')
            logger.info(f"✓ Exported to CSV: {output_path}")
            logger.info(f"  • Size: {len(df):,} rows × {len(df.columns)} columns")
            return output_path
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return None



# Example usage - Test with METADATA
if __name__ == "__main__":
    base_path = (
        r"d:\Catho\Semestre 2\Machine learning\Slide\Green_AI_Carbon\Project_CodeNet"
    )
    
    print("=" * 100)
    print("PYTHON800 BENCHMARK LOADER - WITH REAL METADATA")
    print("=" * 100)
    
    # Initialize loader
    print("\n Initializing CodeNetLoader...")
    loader = CodeNetLoader(base_path)
    
    # Load benchmark WITH METADATA
    # For quick testing: use limit=100 or 1000
    # For full dataset: use limit=None
    print("\n Loading ALL benchmark files with metadata...")
    print("   Loading 240K+ samples (this will take 5-10 minutes)...\n")
    
    benchmark = loader.create_python_benchmark(limit=None)  # ← LOAD ALL 240K+ samples
    
    # Display DataFrame
    print("\n" + "=" * 100)
    print("BENCHMARK LOADED - WITH REAL METADATA")
    print("=" * 100)
    
    print(f"\n DataFrame Shape: {benchmark.shape[0]:,} rows × {benchmark.shape[1]} columns")
    print(f"\n Columns: {list(benchmark.columns)}")
    
    print(f"\n Dataset Statistics:")
    print(f"   • Total samples: {len(benchmark):,}")
    print(f"   • Unique problems: {benchmark['problem_id'].nunique()}")
    print(f"   • Code size - Min: {benchmark['code_size'].min():,} bytes")
    print(f"   • Code size - Max: {benchmark['code_size'].max():,} bytes")
    print(f"   • Code size - Mean: {benchmark['code_size'].mean():,.0f} bytes")
    print(f"   • Memory - Min: {benchmark['memory'].min()} KB")
    print(f"   • Memory - Max: {benchmark['memory'].max()} KB")
    print(f"   • Memory - Mean: {benchmark['memory'].mean():,.0f} KB")
    print(f"   • CPU Time - Min: {benchmark['cpu_time'].min()} ms")
    print(f"   • CPU Time - Max: {benchmark['cpu_time'].max()} ms")
    
    print(f"\n Sample of First 3 Rows:")
    print("-" * 100)
    for idx, row in benchmark.head(3).iterrows():
        print(f"\n   Row {idx}:")
        print(f"   - Problem: {row['problem_id']} | Submission: {row['submission_id']}")
        print(f"   - Status: {row['status']} | CPU: {row['cpu_time']}ms | Memory: {row['memory']}KB")
        print(f"   - Code size: {row['code_size']} bytes")
        print(f"   - Accuracy: {row['accuracy']}")
        print(f"   - Code preview: {row['code'][:60]}...")
    
    # Export to single CSV
    print(f"\n Exporting to CSV...")
    csv_path = loader.export_to_csv(benchmark, "input/python800_benchmark_full.csv")
    
    print(f"\n" + "=" * 100)
    print(" Full benchmark with metadata loaded and exported successfully!")
    print(f"   CSV saved to: {csv_path}")
    print("=" * 100 + "\n")

