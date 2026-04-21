"""
Energy Measurement and CO2 Conversion Module
Measures energy consumption and converts to CO2 emissions.
"""

from typing import Dict, Optional, Tuple
from dataclasses import dataclass
import subprocess
import re


# Carbon intensity by country (gCO2/kWh) - Based on Wikipedia
# https://fr.wikipedia.org/wiki/Liste_des_pays_par_%C3%A9missions_de_dioxyde_de_carbone_li%C3%A9es_%C3%A0_l%27%C3%A9nergie
CARBON_INTENSITY = {
    'France': 52,           # ✅ TRÈS BAS - Nucléaire & Renouvelable
    'Brazil': 80,           # ✅ BAS - Hydroélectricité
    'UK': 220,              # 🟢 BON - Renouvelable + Gaz
    'Germany': 354,         # 🟡 MOYEN - Charbon & Renouvelable
    'USA': 385,             # 🟡 MOYEN - Gaz naturel & Charbon
    'Japan': 480,           # 🟠 ÉLEVÉ - Gaz & Charbon
    'World_Average': 475,   # 🟠 RÉFÉRENCE - Moyenne mondiale
    'India': 650,           # 🔴 TRÈS ÉLEVÉ - Charbon dominant
    'China': 537,           # 🔴 TRÈS ÉLEVÉ - Charbon dominant
    'Australia': 870,       # 🔴 MAXIMUM - Charbon exclusif
}

# Ecological references (CO2 amounts for meaningful comparisons)
ECOLOGICAL_REFERENCES = {
    'car_1km': 200,                           # g CO2 par km en voiture
    'tree_1day_absorption': 54.79,           # g CO2 par jour absorbés par un arbre
    'lightbulb_1hour': 25,                    # g CO2 pour 1h ampoule 100W
    'smartphone_charge': 5,                   # g CO2 pour charger un téléphone
    'flying_1km': 285,                        # g CO2 par km en avion
    'human_breathing_1day': 900,             # g CO2 émis par respiration humaine par jour
    'netflix_1hour': 36,                      # g CO2 pour 1h de streaming
}


@dataclass
class EnergyMetrics:
    """Energy and CO2 metrics"""
    joules: float = 0.0
    watts: float = 0.0
    duration_seconds: float = 0.0
    cpu_percent: float = 0.0
    co2_grams: float = 0.0
    carbon_intensity: float = CARBON_INTENSITY['France']
    region: str = 'France'
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary"""
        return {
            'joules': self.joules,
            'watts': self.watts,
            'duration_seconds': self.duration_seconds,
            'cpu_percent': self.cpu_percent,
            'co2_grams': self.co2_grams,
        }


class EnergyCO2Converter:
    """Converts Joules to CO2 emissions based on country carbon intensity"""
    
    @staticmethod
    def joules_to_kwh(joules: float) -> float:
        """Convert Joules to kWh"""
        return joules / 3_600_000
    
    @staticmethod
    def joules_to_co2(joules: float, country: str = 'World_Average') -> float:
        """
        Convert Joules to CO2 grams using country-specific carbon intensity
        
        Formula: CO2 (g) = Énergie (kWh) × Intensité Carbone (gCO2/kWh)
        
        Args:
            joules: Energy predicted by model
            country: Country name for carbon intensity lookup
            
        Returns:
            CO2 emissions in grams
        """
        if country not in CARBON_INTENSITY:
            country = 'World_Average'
        
        intensity = CARBON_INTENSITY[country]  # gCO2/kWh
        kwh = EnergyCO2Converter.joules_to_kwh(joules)
        co2_grams = kwh * intensity
        return co2_grams
    
    @staticmethod
    def get_ecological_comparison(co2_grams: float) -> Dict[str, str]:
        """
        Get meaningful ecological comparisons for the CO2 amount
        
        Returns:
            Dictionary with comparisons to recognizable activities
        """
        comparisons = {}
        
        # Comparaison voiture
        car_km = co2_grams / ECOLOGICAL_REFERENCES['car_1km']
        comparisons['car_distance'] = f"{car_km:.4f} km en voiture"
        
        # Comparaison ampoule
        lightbulb_hours = co2_grams / ECOLOGICAL_REFERENCES['lightbulb_1hour']
        comparisons['lightbulb_hours'] = f"{lightbulb_hours:.2f} heures d'ampoule 100W"
        
        # Comparaison arbre
        tree_absorption_days = co2_grams / ECOLOGICAL_REFERENCES['tree_1day_absorption']
        comparisons['tree_days'] = f"{tree_absorption_days:.4f} jours d'absorption d'un arbre"
        
        # Comparaison téléphone
        phone_charges = co2_grams / ECOLOGICAL_REFERENCES['smartphone_charge']
        comparisons['phone_charges'] = f"{phone_charges:.2f} charges de téléphone"
        
        # Comparaison streaming
        netflix_hours = co2_grams / ECOLOGICAL_REFERENCES['netflix_1hour']
        comparisons['netflix_hours'] = f"{netflix_hours:.2f} heures de Netflix"
        
        # Comparaison avion
        flight_km = co2_grams / ECOLOGICAL_REFERENCES['flying_1km']
        comparisons['flight_km'] = f"{flight_km:.6f} km en avion"
        
        return comparisons
    
    @staticmethod
    def get_country_list() -> list:
        """Get list of available countries"""
        return list(CARBON_INTENSITY.keys())
    
    @staticmethod
    def get_country_intensity(country: str) -> float:
        """Get carbon intensity for a specific country"""
        return CARBON_INTENSITY.get(country, CARBON_INTENSITY['World_Average'])
    
    @staticmethod
    def get_nutri_score(co2_grams: float, code_complexity: int) -> str:
        """
        Get "Nutri-Score" for code based on energy and complexity
        
        Scoring:
        - A: Very efficient (< 0.1g CO2, complexity < 5)
        - B: Efficient (0.1-0.5g CO2, complexity < 10)
        - C: Moderate (0.5-2g CO2, complexity < 15)
        - D: High (2-5g CO2, complexity < 25)
        - E: Very High (> 5g CO2 or complexity > 25)
        """
        score_sum = 0
        
        # CO2 score
        if co2_grams < 0.1:
            co2_score = 0
        elif co2_grams < 0.5:
            co2_score = 1
        elif co2_grams < 2:
            co2_score = 2
        elif co2_grams < 5:
            co2_score = 3
        else:
            co2_score = 4
        
        # Complexity score
        if code_complexity < 5:
            complexity_score = 0
        elif code_complexity < 10:
            complexity_score = 1
        elif code_complexity < 15:
            complexity_score = 2
        elif code_complexity < 25:
            complexity_score = 3
        else:
            complexity_score = 4
        
        score_sum = (co2_score + complexity_score) / 2
        
        if score_sum < 1:
            return 'A'
        elif score_sum < 2:
            return 'B'
        elif score_sum < 3:
            return 'C'
        elif score_sum < 4:
            return 'D'
        else:
            return 'E'
    
    @staticmethod
    def format_energy(joules: float) -> str:
        """Format energy in human readable format"""
        if joules < 1000:
            return f"{joules:.2f}J"
        kwh = EnergyCO2Converter.joules_to_kwh(joules)
        if kwh < 1:
            mwh = kwh * 1000
            return f"{mwh:.4f}mWh"
        else:
            return f"{kwh:.6f}kWh"
    
    @staticmethod
    def format_co2(co2_grams: float) -> str:
        """Format CO2 in human readable format"""
        if co2_grams < 1:
            return f"{co2_grams:.4f}g"
        elif co2_grams < 1000:
            return f"{co2_grams:.2f}g"
        else:
            kg = co2_grams / 1000
            return f"{kg:.6f}kg"


class CodeCarbonWrapper:
    """Wrapper for CodeCarbon library (optional - requires installation)"""
    
    @staticmethod
    def try_import_codecarbon() -> bool:
        """Try to import CodeCarbon"""
        try:
            import codecarbon
            return True
        except ImportError:
            return False
    
    @staticmethod
    def measure_code_execution(code: str, timeout: int = 5) -> Optional[EnergyMetrics]:
        """
        Measure code execution energy (requires codecarbon)
        
        Args:
            code: Python code to execute
            timeout: Timeout in seconds
            
        Returns:
            EnergyMetrics or None if codecarbon not available
        """
        try:
            from codecarbon import EmissionsTracker
            import tempfile
            import os
            
            metrics = EnergyMetrics()
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            try:
                # Run with tracker
                tracker = EmissionsTracker(country_iso_code="FRA")
                tracker.start()
                
                # Execute code with timeout
                import signal
                
                def timeout_handler(signum, frame):
                    raise TimeoutError("Code execution timeout")
                
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(timeout)
                
                try:
                    exec(code)
                except Exception as e:
                    print(f"Error executing code: {e}")
                
                signal.alarm(0)  # Cancel alarm
                
                emissions = tracker.stop()
                metrics.co2_grams = emissions if emissions else 0.0
                
            finally:
                os.unlink(temp_file)
            
            return metrics
            
        except ImportError:
            print("CodeCarbon not installed. Install with: pip install codecarbon")
            return None


# Example estimation function (when we don't have real measurements)
class EnergyEstimator:
    """Estimate energy based on code complexity (ML model will be trained on real data)"""
    
    @staticmethod
    def estimate_joules_from_complexity(
        cyclomatic_complexity: int,
        loops_total: int,
        function_calls: int,
        lines_of_code: int,
        tree_depth: int
    ) -> float:
        """
        Rough estimation of energy consumption from code metrics
        This is a placeholder - actual model will be trained on measured data
        
        Formula (simplified):
        Joules ≈ base + complexity_weight*CC + loop_weight*loops + call_weight*calls
        """
        base_energy = 100.0  # Base energy (Joules)
        
        # Weights (will be tuned)
        complexity_weight = 50.0
        loop_weight = 75.0
        call_weight = 10.0
        depth_weight = 20.0
        loc_weight = 0.5
        
        estimated = (
            base_energy +
            complexity_weight * cyclomatic_complexity +
            loop_weight * loops_total +
            call_weight * function_calls +
            depth_weight * tree_depth +
            loc_weight * lines_of_code
        )
        
        return max(100, estimated)  # Minimum 100J


if __name__ == "__main__":
    # Test conversions
    converter = EnergyCO2Converter()
    
    # Example: 1000 Joules
    joules = 1000
    regions = ['France', 'USA', 'China']
    
    print(f"Energy: {joules} Joules = {converter.format_energy(joules)}")
    print("\nCO2 emissions by region:")
    for region in regions:
        co2 = converter.joules_to_co2(joules, region)
        print(f"  {region}: {converter.format_co2(co2)}")
    
    # Test Nutri-Score
    print("\nNutri-Score examples:")
    test_cases = [
        (0.05, 4),   # A
        (0.3, 8),    # B
        (1.0, 12),   # C
        (3.0, 20),   # D
        (10.0, 30),  # E
    ]
    for co2, complexity in test_cases:
        score = converter.get_nutri_score(co2, complexity)
        print(f"  CO2={co2}g, Complexity={complexity} → Score: {score}")
