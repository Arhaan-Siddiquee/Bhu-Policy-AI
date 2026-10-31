"""Policy Scenario Simulation Engine."""

from typing import Any, Dict, List, Optional
from app.models.scenario import FormulaType


class ScenarioSimulator:
    """Computes transparent hypothetical policy scenarios with defined mathematical formulas."""

    DISCLAIMER = "Illustrative hypothetical scenario — not a validated prediction or official policy forecast."

    @classmethod
    def calculate_scenario(
        cls,
        baseline_value: float,
        baseline_period: str,
        formula_type: FormulaType,
        annual_increment: float,
        num_periods: int,
        upper_bound: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Calculates period-by-period projected outcomes based on the selected formula."""
        results: List[Dict[str, Any]] = []

        # Parse base year if available
        base_year = 2024
        try:
            if baseline_period.isdigit():
                base_year = int(baseline_period)
            elif "-" in baseline_period:
                base_year = int(baseline_period.split("-")[0])
        except Exception:
            base_year = 2024

        current_val = baseline_value

        for period in range(1, num_periods + 1):
            projected_year = str(base_year + period)

            if formula_type == FormulaType.absolute_increase:
                # ProjectedValue = BaselineValue + AnnualIncrement * period
                raw_val = baseline_value + (annual_increment * period)
                formula_desc = f"{baseline_value} + ({annual_increment} × {period})"

            elif formula_type == FormulaType.percentage_increase:
                # Linear percentage expansion
                raw_val = baseline_value * (1 + (annual_increment / 100.0) * period)
                formula_desc = f"{baseline_value} × (1 + {annual_increment}% × {period})"

            elif formula_type == FormulaType.compound_growth:
                # Compound annual growth rate
                raw_val = baseline_value * ((1 + (annual_increment / 100.0)) ** period)
                formula_desc = f"{baseline_value} × (1 + {annual_increment}%)^{period}"
            else:
                raw_val = baseline_value + (annual_increment * period)
                formula_desc = f"{baseline_value} + ({annual_increment} × {period})"

            # Enforce upper bound if defined
            if upper_bound is not None:
                final_val = min(float(upper_bound), raw_val)
            else:
                final_val = raw_val

            final_val = round(final_val, 2)
            abs_change = round(final_val - baseline_value, 2)
            pct_change = (
                round((abs_change / baseline_value) * 100.0, 2) if baseline_value != 0 else 0.0
            )

            results.append({
                "period": period,
                "year": projected_year,
                "projected_value": final_val,
                "baseline_value": baseline_value,
                "absolute_change": abs_change,
                "percentage_change": pct_change,
                "formula_step": formula_desc,
            })

        return {
            "baseline_value": baseline_value,
            "baseline_period": baseline_period,
            "formula_type": formula_type.value,
            "annual_increment": annual_increment,
            "num_periods": num_periods,
            "upper_bound": upper_bound,
            "period_results": results,
            "disclaimer": cls.DISCLAIMER,
        }
