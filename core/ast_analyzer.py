"""
AST Analyzer Module
Extracts static code features from Python source code using Abstract Syntax Tree analysis.
Features extracted:
  - Number of loops (for, while)
  - Number of functions
  - Number of classes
  - Tree depth (nesting level)
  - Cyclomatic complexity
  - Code lines
  - Function calls count
  - Recursion indicators
"""

import ast
import re
from typing import Dict, Any
from dataclasses import dataclass


@dataclass
class CodeFeatures:
    """Data class for code features"""
    loops_for: int = 0
    loops_while: int = 0
    loops_total: int = 0
    functions: int = 0
    classes: int = 0
    function_calls: int = 0
    tree_depth: int = 0
    cyclomatic_complexity: int = 1  # Minimum 1
    lines_of_code: int = 0
    has_recursion: bool = False
    list_comprehensions: int = 0
    try_except_blocks: int = 0
    nested_loops_depth: int = 0
    avg_function_length: float = 0.0
    imports_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'loops_for': self.loops_for,
            'loops_while': self.loops_while,
            'loops_total': self.loops_total,
            'functions': self.functions,
            'classes': self.classes,
            'function_calls': self.function_calls,
            'tree_depth': self.tree_depth,
            'cyclomatic_complexity': self.cyclomatic_complexity,
            'lines_of_code': self.lines_of_code,
            'has_recursion': int(self.has_recursion),
            'list_comprehensions': self.list_comprehensions,
            'try_except_blocks': self.try_except_blocks,
            'nested_loops_depth': self.nested_loops_depth,
            'avg_function_length': self.avg_function_length,
            'imports_count': self.imports_count,
        }


class ASTWalker(ast.NodeVisitor):
    """AST Visitor to extract code metrics"""
    
    def __init__(self):
        self.features = CodeFeatures()
        self.current_depth = 0
        self.max_depth = 0
        self.function_lengths = []
        self.function_names = set()
        self.current_function = None
        self.nested_loop_depth = 0
        
    def visit_For(self, node):
        self.features.loops_for += 1
        self.features.loops_total += 1
        self.nested_loop_depth += 1
        self.features.nested_loops_depth = max(
            self.features.nested_loops_depth, 
            self.nested_loop_depth
        )
        self.generic_visit(node)
        self.nested_loop_depth -= 1
        
    def visit_While(self, node):
        self.features.loops_while += 1
        self.features.loops_total += 1
        self.nested_loop_depth += 1
        self.features.nested_loops_depth = max(
            self.features.nested_loops_depth,
            self.nested_loop_depth
        )
        self.generic_visit(node)
        self.nested_loop_depth -= 1
        
    def visit_FunctionDef(self, node):
        self.features.functions += 1
        self.function_names.add(node.name)
        prev_function = self.current_function
        self.current_function = node.name
        
        # Track function length
        if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
            length = (node.end_lineno or node.lineno) - node.lineno
            self.function_lengths.append(length)
            
        self.current_depth += 1
        self.max_depth = max(self.max_depth, self.current_depth)
        self.generic_visit(node)
        self.current_depth -= 1
        
        self.current_function = prev_function
        
    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)
        
    def visit_ClassDef(self, node):
        self.features.classes += 1
        self.current_depth += 1
        self.max_depth = max(self.max_depth, self.current_depth)
        self.generic_visit(node)
        self.current_depth -= 1
        
    def visit_Call(self, node):
        self.features.function_calls += 1
        
        # Check for recursion
        if isinstance(node.func, ast.Name):
            if node.func.id == self.current_function:
                self.features.has_recursion = True
                
        self.generic_visit(node)
        
    def visit_ListComp(self, node):
        self.features.list_comprehensions += 1
        self.generic_visit(node)
        
    def visit_Try(self, node):
        self.features.try_except_blocks += 1
        self.generic_visit(node)
        
    def visit_Import(self, node):
        self.features.imports_count += len(node.names)
        self.generic_visit(node)
        
    def visit_ImportFrom(self, node):
        self.features.imports_count += len(node.names)
        self.generic_visit(node)
        
    def finalize(self):
        """Finalize metrics after tree walk"""
        self.features.tree_depth = self.max_depth
        
        # Calculate average function length
        if self.function_lengths:
            self.features.avg_function_length = sum(self.function_lengths) / len(self.function_lengths)
            
        # Calculate cyclomatic complexity (simplified)
        # CC = 1 + number of decision points
        decision_points = (
            self.features.loops_total +
            self.features.try_except_blocks +
            self.features.classes +
            self.features.functions
        )
        # Count if/elif/else nodes
        decision_points += self._count_decisions()
        self.features.cyclomatic_complexity = 1 + decision_points
        
    def _count_decisions(self) -> int:
        """Count decision points in the tree"""
        count = 0
        for node in ast.walk(self.tree if hasattr(self, 'tree') else self):
            if isinstance(node, (ast.If, ast.IfExp)):
                count += 1
        return count


class ASTAnalyzer:
    """Main analyzer for Python code"""
    
    @staticmethod
    def analyze(code: str) -> CodeFeatures:
        """
        Analyze Python code and extract features
        
        Args:
            code: Python source code as string
            
        Returns:
            CodeFeatures object with extracted metrics
        """
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            print(f"Syntax error in code: {e}")
            return CodeFeatures()
        
        # Count lines
        lines = code.split('\n')
        non_empty_lines = [l for l in lines if l.strip() and not l.strip().startswith('#')]
        
        walker = ASTWalker()
        walker.tree = tree
        walker.visit(tree)
        walker.finalize()
        
        features = walker.features
        features.lines_of_code = len(non_empty_lines)
        
        # Count decisions in the tree
        decision_count = sum(1 for _ in ast.walk(tree) if isinstance(_, (ast.If, ast.IfExp)))
        features.cyclomatic_complexity = 1 + decision_count + features.loops_total
        
        return features
    
    @staticmethod
    def analyze_file(filepath: str) -> CodeFeatures:
        """
        Analyze Python file
        
        Args:
            filepath: Path to Python file
            
        Returns:
            CodeFeatures object
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                code = f.read()
            return ASTAnalyzer.analyze(code)
        except Exception as e:
            print(f"Error reading file {filepath}: {e}")
            return CodeFeatures()
    
    @staticmethod
    def get_feature_names() -> list:
        """Get list of feature names in order"""
        return list(CodeFeatures().to_dict().keys())
    
    @staticmethod
    def extract_vector(features: CodeFeatures) -> list:
        """
        Extract feature vector from CodeFeatures
        
        Args:
            features: CodeFeatures object
            
        Returns:
            List of feature values
        """
        feature_dict = features.to_dict()
        return list(feature_dict.values())


# Example usage
if __name__ == "__main__":
    test_code = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)

def sum_list(lst):
    total = 0
    for item in lst:
        total += item
    return total

class Calculator:
    def __init__(self):
        self.result = 0
    
    def add(self, a, b):
        self.result = a + b
        return self.result
"""
    
    analyzer = ASTAnalyzer()
    features = analyzer.analyze(test_code)
    print("Extracted Features:")
    print(features.to_dict())
    print(f"\nFeature Vector: {analyzer.extract_vector(features)}")
