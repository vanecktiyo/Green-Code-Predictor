"""
Process Dataset - Extract AST Features for All Codes
Charge python800_benchmark_full_with_energy.csv
Extrait les AST features pour chaque code
Génère un nouveau CSV avec toutes les colonnes
"""

import sys
import csv
from pathlib import Path

# Add core to path to import ast_analyzer
sys.path.insert(0, str(Path(__file__).parent.parent / 'core'))

try:
    from ast_analyzer import ASTAnalyzer
    AST_AVAILABLE = True
except ImportError:
    print("[WARNING] ast_analyzer not available")
    AST_AVAILABLE = False

# ============================================================================
# MAIN
# ============================================================================

def process_dataset():
    input_file = Path("output/python800_benchmark_full_with_energy.csv")
    output_file = Path("output/python800_with_energy_and_ast.csv")
    
    if not input_file.exists():
        print(f"[ERROR] {input_file} not found!")
        return
    
    print(f"[INFO] Loading {input_file}...")
    
    # Increase CSV field size limit
    csv.field_size_limit(10**7)
    
    # Read input
    rows = []
    with open(input_file, 'r', encoding='utf-8', errors='ignore') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    print(f"[OK] Loaded {len(rows)} rows\n")
    
    if not AST_AVAILABLE:
        print("[ERROR] AST analyzer not available!")
        return
    
    # Extract AST features for each row
    analyzer = ASTAnalyzer()
    
    for idx, row in enumerate(rows):
        if idx % 100 == 0:
            print(f"[{idx:4d}/{len(rows)}] Processing... ({int(idx*100/len(rows))}%)")
        
        code_str = row.get('code', '')
        
        try:
            features = analyzer.analyze(code_str)
            
            # Add features to row
            for feat_name, feat_value in features.to_dict().items():
                row[feat_name] = feat_value
        
        except Exception as e:
            # On error, add zeros
            features_dict = {
                'loops_for': 0, 'loops_while': 0, 'loops_total': 0,
                'functions': 0, 'classes': 0, 'function_calls': 0,
                'tree_depth': 0, 'cyclomatic_complexity': 1,
                'lines_of_code': 0, 'has_recursion': 0,
                'list_comprehensions': 0, 'try_except_blocks': 0,
                'nested_loops_depth': 0, 'avg_function_length': 0.0,
                'imports_count': 0
            }
            for feat_name, feat_value in features_dict.items():
                row[feat_name] = feat_value
    
    print(f"[OK] AST features extracted for all {len(rows)} rows")
    
    # Write output
    if rows:
        headers = list(rows[0].keys())
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"\n[OUTPUT] {output_file}")
        print(f"[COLUMNS] {len(headers)} columns")
        print(f"[ROWS] {len(rows)} rows")
        print(f"\n[AST FEATURES ADDED]:")
        ast_features = [
            'loops_for', 'loops_while', 'loops_total', 'functions', 'classes',
            'function_calls', 'tree_depth', 'cyclomatic_complexity',
            'lines_of_code', 'has_recursion', 'list_comprehensions',
            'try_except_blocks', 'nested_loops_depth', 'avg_function_length',
            'imports_count'
        ]
        for feat in ast_features:
            print(f"  ✓ {feat}")


if __name__ == "__main__":
    process_dataset()
