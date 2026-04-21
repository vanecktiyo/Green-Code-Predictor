"""
Green Code Predictor - Main Interface

Loads trained model from notebook and provides GUI for predictions.

Usage:
    python main.py
    
Workflow:
    1. Load trained model (model.pkl from notebook training)
    2. Accept Python code input
    3. Extract AST features + energy patterns
    4. Predict energy (Joules) and CO2 emissions
    5. Display results
"""

import sys
import tkinter as tk
from tkinter import scrolledtext, messagebox
from pathlib import Path
import ast
import logging

# Setup paths
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.ast_analyzer import ASTAnalyzer
from core.energy_co2 import EnergyCO2Converter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GreenCodePredictorGUI:
    """GUI for Green Code Predictor"""
    
    def __init__(self, root, model, scaler, feature_names):
        """
        Initialize GUI
        
        Args:
            root: Tkinter root window
            model: Trained ML model
            scaler: Feature scaler
            feature_names: List of feature names
        """
        self.root = root
        self.model = model
        self.scaler = scaler
        self.feature_names = feature_names
        self.ast_analyzer = ASTAnalyzer()
        
        self.root.title(" Green Code Predictor - Energy & CO2 Estimator")
        self.root.geometry("1000x700")
        
        self._build_ui()
    
    def _build_ui(self):
        """Build UI components"""
        
        # Title
        title_frame = tk.Frame(self.root, bg="#2c3e50", pady=10)
        title_frame.pack(fill=tk.X)
        
        title_label = tk.Label(
            title_frame,
            text=" Green Code Predictor",
            font=("Arial", 18, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack()
        
        subtitle = tk.Label(
            title_frame,
            text="Estimate energy consumption and CO2 emissions for your Python code",
            font=("Arial", 10),
            bg="#2c3e50",
            fg="#ecf0f1"
        )
        subtitle.pack()
        
        # Main content
        content_frame = tk.Frame(self.root)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Input section
        input_label = tk.Label(content_frame, text="Paste your Python code:", font=("Arial", 11, "bold"))
        input_label.pack(anchor=tk.W)
        
        self.code_input = scrolledtext.ScrolledText(
            content_frame,
            height=15,
            width=80,
            font=("Courier", 10),
            bg="#f8f9fa",
            borderwidth=1,
            relief=tk.SOLID
        )
        self.code_input.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Example button
        example_btn = tk.Button(
            content_frame,
            text="📋 Show Example",
            command=self._load_example,
            bg="#3498db",
            fg="white",
            font=("Arial", 10)
        )
        example_btn.pack(anchor=tk.W, pady=5)
        
        # Country selection frame
        country_frame = tk.Frame(content_frame, bg="#ecf0f1", relief=tk.SOLID, borderwidth=1)
        country_frame.pack(fill=tk.X, pady=5, padx=2)
        
        country_label = tk.Label(
            country_frame,
            text="🌍 Select deployment region for CO2 calculation:",
            font=("Arial", 10, "bold"),
            bg="#ecf0f1"
        )
        country_label.pack(anchor=tk.W, padx=5, pady=(5, 2))
        
        self.country_var = tk.StringVar(value="World_Average")
        country_options = EnergyCO2Converter.get_country_list()
        country_dropdown = tk.OptionMenu(
            country_frame,
            self.country_var,
            *country_options,
            command=self._on_country_changed
        )
        country_dropdown.pack(anchor=tk.W, padx=5, pady=(2, 5))
        country_dropdown.config(bg="white", font=("Arial", 9))
        
        # Intensity info label
        self.intensity_label = tk.Label(
            country_frame,
            text="",
            font=("Arial", 9),
            bg="#ecf0f1",
            fg="#27ae60",
            justify=tk.LEFT
        )
        self.intensity_label.pack(anchor=tk.W, padx=5, pady=(0, 5))
        self._on_country_changed(self.country_var.get())
        
        # Predict button
        predict_btn = tk.Button(
            content_frame,
            text="⚡ Predict Energy & CO2",
            command=self._predict,
            bg="#27ae60",
            fg="white",
            font=("Arial", 12, "bold"),
            height=2
        )
        predict_btn.pack(fill=tk.X, pady=10)
        
        # Results section
        results_label = tk.Label(content_frame, text=" Results:", font=("Arial", 11, "bold"))
        results_label.pack(anchor=tk.W, pady=(10, 5))
        
        self.results_display = scrolledtext.ScrolledText(
            content_frame,
            height=12,
            width=80,
            font=("Courier", 10),
            bg="#f0f7ff",
            borderwidth=1,
            relief=tk.SOLID,
            state=tk.DISABLED
        )
        self.results_display.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg="#ecf0f1",
            fg="#2c3e50",
            font=("Arial", 9),
            anchor=tk.W,
            padx=10,
            pady=5
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    
    def _load_example(self):
        """Load example code"""
        example_code = '''# Example: Simple loop
def calculate_sum(n):
    """Calculate sum of first n numbers"""
    total = 0
    for i in range(n):
        total += i
    return total

result = calculate_sum(1000)
print(f"Sum: {result}")
'''
        self.code_input.delete("1.0", tk.END)
        self.code_input.insert("1.0", example_code)
    
    def _on_country_changed(self, country):
        """Update intensity display when country changes"""
        intensity = EnergyCO2Converter.get_country_intensity(country)
        self.intensity_label.config(
            text=f"  🔬 Carbon intensity: {intensity} g CO2/kWh"
        )
    
    def _validate_python_code(self, code):
        """
        Validate that code is Python (not another language)
        Returns error message if not Python, None if valid
        """
        
        # Detect common non-Python patterns
        non_python_patterns = {
            # JavaScript indicators
            r'^\s*function\s+\w+\s*\(': "Detected JavaScript syntax (function keyword)",
            r'^\s*const\s+\w+\s*=': "Detected JavaScript syntax (const keyword)",
            r'^\s*let\s+\w+\s*=': "Detected JavaScript syntax (let keyword)",
            r'{\s*$': "Detected C-like syntax (curly braces)",
            
            # Java indicators
            r'^\s*public\s+class\s+': "Detected Java syntax (public class)",
            r'^\s*private\s+\w+': "Detected Java syntax (private/public keywords)",
            
            # C/C++ indicators
            r'#include\s*[<"]': "Detected C/C++ syntax (#include)",
            r'int\s+main\s*\(\s*\)': "Detected C/C++ syntax (main function)",
            r'\w+\s+\*\w+': "Detected C/C++ syntax (pointer notation)",
            
            # Go indicators
            r'^\s*package\s+\w+': "Detected Go syntax (package declaration)",
            r'func\s+\w+\s*\(': "Detected Go syntax (func keyword)",
            
            # Rust indicators
            r'fn\s+\w+\s*\(': "Detected Rust syntax (fn keyword)",
            r'mut\s+\w+': "Detected Rust syntax (mut keyword)",
        }
        
        import re
        for pattern, message in non_python_patterns.items():
            if re.search(pattern, code, re.MULTILINE):
                return f" {message}\n\nThis interface only supports Python code.\nPlease paste valid Python code."
        
        # Check for Python-specific keywords to ensure it looks like Python
        python_keywords_count = len(re.findall(
            r'\b(def|class|import|from|if|else|for|while|try|except|with|return|print)\b',
            code
        ))
        
        # Very short code without Python keywords might not be Python
        if len(code) > 20 and python_keywords_count == 0:
            # Allow simple expressions, but warn if it's very suspicious
            if not re.search(r'[=\[\]{}().]', code):
                return " Code doesn't look like Python.\n\nPlease paste valid Python code with:\n- Variable assignments (=)\n- Function calls\n- Control structures (if, for, while, etc.)\n- Imports\nor any other Python syntax"
        
        return None  # Valid Python code
    
    def _predict(self):
        """Extract features and predict energy/CO2"""
        
        code = self.code_input.get("1.0", tk.END).strip()
        
        if not code:
            messagebox.showwarning("Input Error", "Please paste Python code first")
            return
        
        # Validate Python language
        validation_error = self._validate_python_code(code)
        if validation_error:
            messagebox.showerror("Language Error", validation_error)
            self.status_var.set(" Error - Not Python")
            return
        
        try:
            self.status_var.set("Processing...")
            self.root.update()
            
            # Parse AST
            try:
                tree = ast.parse(code)
            except SyntaxError as e:
                messagebox.showerror("Syntax Error", f"Invalid Python syntax:\n{e}")
                self.status_var.set(" Syntax Error")
                return
            
            # Extract features
            features_obj = self.ast_analyzer.analyze(code)
            features = features_obj.to_dict()
            
            # Prepare feature vector (must match training features)
            feature_vector = []
            for fname in self.feature_names:
                feature_vector.append(features.get(fname, 0))
            
            # Scale and predict
            import numpy as np
            X = np.array([feature_vector])
            X_scaled = self.scaler.transform(X)
            
            energy_joules = self.model.predict(X_scaled)[0]
            
            # Get selected country and calculate CO2
            selected_country = self.country_var.get()
            emissions_grams = EnergyCO2Converter.joules_to_co2(energy_joules, country=selected_country)
            comparisons = EnergyCO2Converter.get_ecological_comparison(emissions_grams)
            
            # Display results
            self._display_results(code, features, energy_joules, emissions_grams, selected_country, comparisons)
            
            self.status_var.set(" Prediction complete")
        
        except Exception as e:
            messagebox.showerror("Error", f"Prediction failed:\n{str(e)}")
            self.status_var.set(" Error")
            logger.error(f"Prediction error: {e}", exc_info=True)
    
    def _display_results(self, code, features, energy_joules, emissions_grams, selected_country, comparisons):
        """Display prediction results with ecological comparisons"""
        
        intensity = EnergyCO2Converter.get_country_intensity(selected_country)
        
        results_text = f"""
╔════════════════════════════════════════════════════════════════════╗
║                    PREDICTION RESULTS                             ║
╚════════════════════════════════════════════════════════════════════╝

 CODE METRICS
───────────────────────────────────────────────────────────────────
  • Lines of code:        {features.get('lines_of_code', 0)}
  • Functions:            {features.get('functions', 0)}
  • Classes:              {features.get('classes', 0)}
  • Total Loops:          {features.get('loops_total', 0)}
  • Loop Types:           {features.get('loops_for', 0)} for, {features.get('loops_while', 0)} while
  • Function calls:       {features.get('function_calls', 0)}
  • Tree depth:           {features.get('tree_depth', 0)}
  • Cyclomatic complexity: {features.get('cyclomatic_complexity', 1)}
  • Recursion:            {'Yes' if features.get('has_recursion', 0) else 'No'}
  • List comprehensions:  {features.get('list_comprehensions', 0)}
  • Try/Except blocks:    {features.get('try_except_blocks', 0)}
  • Nested loops depth:   {features.get('nested_loops_depth', 0)}
  • Avg function length:  {features.get('avg_function_length', 0):.1f}
  • Imports:              {features.get('imports_count', 0)}

 ENERGY CONSUMPTION
───────────────────────────────────────────────────────────────────
   Predicted Energy:    {energy_joules:.4f} Joules (J)
  
  Equivalent to:
    • {energy_joules/1000:.6f} kilojoules (kJ)
    • {energy_joules/3600:.8f} watt-hours (Wh)
    • {energy_joules/3600/1000:.10f} kilowatt-hours (kWh)

 CARBON EMISSIONS - {selected_country.upper()} ({intensity} g CO2/kWh)
───────────────────────────────────────────────────────────────────
   Estimated CO2:       {emissions_grams:.4f} g CO2 equivalents
  
 WHAT DOES THIS MEAN? Ecological Comparisons:
  ✓ {comparisons['car_distance']} 
  ✓ {comparisons['lightbulb_hours']} 
  ✓ {comparisons['tree_days']} 
  ✓ {comparisons['phone_charges']} 
  ✓ {comparisons['netflix_hours']} 
  ✓ {comparisons['flight_km']} 

 EFFICIENCY RATING
───────────────────────────────────────────────────────────────────
  {'EXCELLENT (< 0.1g)' if emissions_grams < 0.1 else 'GOOD (0.1-0.5g)' if emissions_grams < 0.5 else ' MODERATE (0.5-2g)' if emissions_grams < 2 else ' HIGH (> 2g)'}

╚════════════════════════════════════════════════════════════════════╝
"""
        
        self.results_display.config(state=tk.NORMAL)
        self.results_display.delete("1.0", tk.END)
        self.results_display.insert("1.0", results_text)
        self.results_display.config(state=tk.DISABLED)


def main():
    """Main - Load model and launch GUI"""
    
    logger.info("=" * 70)
    logger.info("🌱 GREEN CODE PREDICTOR - Interface")
    logger.info("=" * 70)
    
    MODEL_PATH = PROJECT_ROOT / "models" / "best_model_Linear_Regression.pkl"
    SCALER_PATH = PROJECT_ROOT / "models" / "scaler.pkl"
    METADATA_PATH = PROJECT_ROOT / "models" / "model_metadata.json"
    
    # Check if models exist
    for path, name in [(MODEL_PATH, "model"), (SCALER_PATH, "scaler"), (METADATA_PATH, "metadata")]:
        if not path.exists():
            logger.error(f" {name} not found at {path}")
            logger.error("\n SOLUTION:")
            logger.error("   1. Run the notebook: notebooks/energy_ml_CLEAN.ipynb")
            logger.error("   2. The notebook will train and save the model")
            logger.error("   3. Then run this script again")
            messagebox.showerror(
                "Model Not Found",
                f"Model files not found.\n\nPlease run the notebook first:\n"
                f"jupyter notebook notebooks/energy_ml_CLEAN.ipynb"
            )
            sys.exit(1)
    
    # Load model components
    try:
        logger.info(" Loading trained model...")
        import pickle
        import json
        
        model = pickle.load(open(MODEL_PATH, 'rb'))
        scaler = pickle.load(open(SCALER_PATH, 'rb'))
        
        with open(METADATA_PATH, 'r') as f:
            metadata = json.load(f)
        
        feature_names = metadata['selected_features']
        logger.info(f" Model loaded successfully")
        logger.info(f"   Model: {metadata['model_name']}")
        logger.info(f"   Features: {len(feature_names)}/{metadata['feature_count_original']}")
        logger.info(f"   R² Score: {metadata['r2_score']:.4f}")
    except Exception as e:
        logger.error(f" Failed to load model: {e}")
        messagebox.showerror("Load Error", f"Failed to load model:\n{e}")
        sys.exit(1)
    
    # Launch GUI
    logger.info(" Launching interface...")
    root = tk.Tk()
    app = GreenCodePredictorGUI(root, model, scaler, feature_names)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Critical error: {e}", exc_info=True)
        sys.exit(1)
