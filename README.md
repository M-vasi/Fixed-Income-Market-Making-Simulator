# Fixed-Income Market-Making Simulator

A Python-based simulation tool that models a fixed-income trading desk making markets on 5-Year US Treasury bonds (DGS5), managing inventory risk, and accounting for federal funds repo financing costs (DFF).

## Key Features
- **Dynamic Pricing & Spreads:** Calculates DV01 and modified duration dynamically, widening spreads based on order size and market volatility.
- **Inventory Risk Management:** Implements skew pricing and hard inventory limits (±500 bonds) to prevent runaway directional exposure.
- **Varying Amount of Orders:** Implements varying orders per day based on market volatility.
- **Funding & Repo Integration:** Tracks daily overnight repo financing costs when cash balances drop below zero.
- **Robust Data Pipeline:** Integrates with the FRED API to fetch historical yields, computes rolling volatility indexes, and enforces strict date boundaries.
- **Interactive CLI:** Features custom validation for date ranges (YYYYMMDD) and reproducible test runs via seed control.

## Tech Stack
- **Language:** Python 3.x
- **Libraries:** `pandas`, `fredapi`, `python-dotenv`, `datetime`, `random`

## How to Run

1. Install dependencies:
```bash
pip install pandas fredapi python-dotenv
```

2. Configure your API key:
Create a file named `.env` in your project's root folder and add your FRED API key:
```env
FRED_API_KEY='your_actual_key_here'
```

3. Run the simulator:
```bash
python sim.py
```

## Project Structure
```text
Treasury-Yield-Curve-Rate-Shock-Simulator/
├── sim.py          # Main simulation script containing pricing, risk, and loop logic
├── .env            # Local environment file for secure API key storage (ignored by git)
├── .gitignore      # Git exclusion rules protecting credentials and cache
└── README.md       # Project documentation
```