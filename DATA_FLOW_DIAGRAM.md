# Data Flow Diagram - FBMC Simulation Framework

## Overview
This diagram shows how data flows through the Flow-Based Market Coupling simulation framework, from raw input data through multiple stages of optimization and analysis.

---

## Complete Data Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          INPUT DATA (data/)                              │
├─────────────────────────────────────────────────────────────────────────┤
│  • df_bus_final.csv                    (Bus/Node definitions)           │
│  • df_branch_final.csv                 (Transmission lines)             │
│  • df_gen_final.csv                    (Generator data)                 │
│  • df_bus_load_added_abroad_final.csv  (Load profiles)                  │
│  • data_renew_2015.xlsx                (Renewable capacity factors)     │
│  • matrix_A_final.csv                  (Incidence matrix)               │
│  • matrix_Bd_final.csv                 (Susceptance matrix)             │
│  • X.csv                               (Features for ML training)       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│              STAGE 1: D-2 BASE CASE + D-1 MARKET COUPLING               │
│                    (Perfect Foresight Simulation)                       │
├─────────────────────────────────────────────────────────────────────────┤
│  Scripts:                                                                │
│    • D-2_base_case_D-1_MC.py           (D-2 DC-OPF optimization)        │
│    • input_data_and_functions_basecase_MC.py  (Helper functions)        │
│                                                                          │
│  Process:                                                                │
│    1. Read network data and load profiles                               │
│    2. Run DC-OPF for D-2 Common Grid Model                              │
│    3. Calculate flow-based domain (RAM/PTDF)                            │
│    4. Run D-1 Market Coupling economic dispatch                         │
│                                                                          │
│  Outputs → D-1_MC_results_flat/{Number_of_hours}_hours/                 │
│    • d_1_gen.csv               (Generation by unit)                     │
│    • d_1_curt.csv              (Curtailment by node)                    │
│    • d_1_nodal_price.csv       (Nodal prices)                           │
│    • d_1_line_f.csv            (Line flows)                             │
│    • Y_NP_FBMC.parquet         (Net Positions - ML target)              │
│    • Y_PTC_FBMC.parquet        (PTC flows - ML target)                  │
│    • PTC_mapping.csv           (PTC corridor definitions)               │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
┌─────────────────────────────────┐   ┌─────────────────────────────────┐
│  STAGE 2A: TRAIN NP FORECASTS   │   │ STAGE 2B: TRAIN PTC FORECASTS   │
├─────────────────────────────────┤   ├─────────────────────────────────┤
│  Script:                        │   │  Script:                        │
│    • Neural_Network_NP.py       │   │    • Neural_Network_PTC.py      │
│                                 │   │                                 │
│  Inputs:                        │   │  Inputs:                        │
│    • X.csv (features)           │   │    • X.csv (features)           │
│    • Y_NP_FBMC.parquet (target)│   │    • Y_PTC_FBMC.parquet (tgt)   │
│                                 │   │                                 │
│  Process:                       │   │  Process:                       │
│    1. Load feature/target data  │   │    1. Load feature/target data  │
│    2. Split train/val/test      │   │    2. Split train/val/test      │
│    3. Scale data                │   │    3. Scale data                │
│    4. Train neural network      │   │    4. Train neural network      │
│    5. Generate predictions      │   │    5. Generate predictions      │
│                                 │   │                                 │
│  Outputs → ML_results/          │   │  Outputs → ML_results/          │
│    {Number_of_hours}_hours/     │   │    {Number_of_hours}_hours/     │
│    • predictions_NP.csv         │   │    • predictions_PTC.csv        │
│    • trained_model_NP.pth       │   │    • trained_model_PTC.pth      │
│    • training_metrics.csv       │   │    • training_metrics.csv       │
└─────────────────────────────────┘   └─────────────────────────────────┘
                    │                               │
                    └───────────────┬───────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│        STAGE 3: D-2 CGM WITH FORECASTS (Forecast-Based D-2 CGM)        │
├─────────────────────────────────────────────────────────────────────────┤
│  Scripts:                                                                │
│    • full_pipeline_after_NN_NP.py         (Using NP forecasts)          │
│    • full_pipeline_after_NN_PTC.py        (Using PTC forecasts)         │
│    • full_pipeline_after_NN_NP_perfect.py (Perfect NP foresight)        │
│    • full_pipeline_after_NN_PTC_perfect.py (Perfect PTC foresight)      │
│    • full_pipeline_after_NN_NP_PD.py      (Partial derivatives)         │
│                                                                          │
│  Inputs:                                                                 │
│    • predictions_NP.csv or predictions_PTC.csv                           │
│    • PTC_mapping.csv                                                     │
│    • Network and generation data (from input_data_and_functions)        │
│                                                                          │
│  Process:                                                                │
│    1. Load ML predictions (NP or PTC)                                   │
│    2. Run D-2 DC-OPF with forecast constraints                          │
│    3. Calculate flow-based parameters (RAM/PTDF)                        │
│    4. Run D-1 Market Coupling with forecast constraints                 │
│    5. Apply slack variables to handle forecast deviations               │
│                                                                          │
│  Outputs → D-2_base_case_fixed_{NP/PTC}_results_flat/                   │
│           {Number_of_hours}_hours/                                       │
│    • d_2_gen.csv               (D-2 Generation)                         │
│    • d_2_line_f.csv            (D-2 Line flows)                         │
│    • d_2_np.csv                (D-2 Net Positions)                      │
│    • d_2_slack_pos/neg.csv     (Forecast slack variables)               │
│    • ptdf.csv                  (PTDFs for flow-based domain)            │
│    • ram.csv                   (RAMs for flow-based domain)             │
│    • d_1_results.csv           (D-1 Market coupling results)            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│          STAGE 4: D-1 CGM VALIDATION (Feasibility Check)                │
├─────────────────────────────────────────────────────────────────────────┤
│  Script:                                                                 │
│    • model_D-1_CGM.py                                                    │
│                                                                          │
│  Inputs:                                                                 │
│    • d_1_gen.csv               (from D-1 Market Coupling)               │
│    • d_1_curt.csv              (from D-1 Market Coupling)               │
│                                                                          │
│  Process:                                                                │
│    1. Load D-1 market coupling results                                  │
│    2. Fix generation and curtailment from MC                            │
│    3. Run DC load flow to check physical feasibility                    │
│    4. Identify line overloads and constraint violations                 │
│    5. Calculate slack variables needed for feasibility                  │
│                                                                          │
│  Outputs → D-1_CGM_{scenario}_results_flat/{Number_of_hours}_hours/     │
│    • d_1_line_f.csv            (Actual line flows)                      │
│    • d_1_line_f_slack_pos.csv  (Positive overloads)                     │
│    • d_1_line_f_slack_neg.csv  (Negative overloads)                     │
│    • d_1_nodal_price.csv       (Shadow prices)                          │
│    • d_1_delta.csv             (Voltage angles)                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│               STAGE 5: ANALYSIS AND METRICS CALCULATION                  │
├─────────────────────────────────────────────────────────────────────────┤
│  Scripts (in Analysis/):                                                 │
│    • Calculate_metrics.py                                                │
│    • FBME_and_partial_derivatives.py                                     │
│    • Fairness.py                                                         │
│    • Shapley_analysis.py                                                 │
│    • network_plot.py                                                     │
│                                                                          │
│  Inputs:                                                                 │
│    • All D-2 and D-1 results from various scenarios                     │
│    • Baseline (perfect foresight) results                               │
│                                                                          │
│  Process & Metrics:                                                      │
│    1. Calculate_metrics.py:                                              │
│       - Total system costs                                               │
│       - Generation costs by zone                                         │
│       - Curtailment levels                                               │
│       - Line overload statistics                                         │
│       - Market efficiency metrics                                        │
│                                                                          │
│    2. FBME_and_partial_derivatives.py:                                   │
│       - Flow-Based Model Error (FBME)                                    │
│       - Sensitivity analysis (partial derivatives)                       │
│       - Forecast error impact quantification                             │
│                                                                          │
│    3. Fairness.py:                                                       │
│       - Zonal price convergence                                          │
│       - RAM utilization by border                                        │
│       - Market fairness indicators                                       │
│                                                                          │
│    4. Shapley_analysis.py:                                               │
│       - SHAP values for FBME drivers                                     │
│       - Feature importance analysis                                      │
│       - Interpretability of forecast impacts                             │
│                                                                          │
│    5. network_plot.py:                                                   │
│       - Grid topology visualization                                      │
│       - Flow visualization                                               │
│       - Congestion maps                                                  │
│                                                                          │
│  Outputs → Analysis/FBME_{Number_of_hours}_hours_{scenario}/            │
│    • metrics_summary.csv                                                 │
│    • fbme_timeseries.csv                                                 │
│    • fairness_indicators.csv                                             │
│    • shapley_values.csv                                                  │
│    • plots/ (various visualizations)                                     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Scenario Comparison Matrix

The framework supports multiple scenarios that can be compared:

| Scenario | D-2 Forecast | Description | Output Folder |
|----------|--------------|-------------|---------------|
| **Base Case** | Perfect foresight | Ideal case with perfect information | `D-1_MC_results_flat/` |
| **NP Forecast** | Neural Network NP | Forecast Net Positions only | `D-2_base_case_fixed_NP_results_flat/` |
| **PTC Forecast** | Neural Network PTC | Forecast Power Transfer Corridors | `D-2_base_case_fixed_PTC_results_flat/` |
| **Perfect NP** | Perfect NP foresight | Perfect NP, realistic everything else | `D-1_CGM_perfect_NP_results_flat/` |
| **Perfect PTC** | Perfect PTC foresight | Perfect PTC, realistic everything else | `D-1_CGM_perfect_PTC_results_flat/` |
| **Partial Derivatives** | Sensitivity analysis | Test impact of individual NP changes | `D-1_CGM_PD_flat/` |

---

## Key Data Transformations

### 1. Feature Engineering (X.csv)
- Time features (hour, day, month)
- Load forecasts per zone
- Renewable capacity factors
- Historical generation patterns

### 2. Target Variables
- **NP (Net Positions)**: Net import/export per zone
- **PTC (Power Transfer Corridors)**: Flow on specific cross-border corridors

### 3. Flow-Based Parameters
- **RAM (Remaining Available Margin)**: Available capacity on critical network elements
- **PTDF (Power Transfer Distribution Factors)**: Sensitivity of line flows to zone injections

### 4. Performance Metrics
- **FBME (Flow-Based Model Error)**: Deviation between forecasted and actual flows
- **System Cost**: Total generation + curtailment costs
- **Overloads**: Physical constraint violations
- **Price Convergence**: Market integration efficiency

---

## Directory Structure Summary

```
project_root/
│
├── data/                          # Static input data
│   ├── df_bus_final.csv
│   ├── df_gen_final.csv
│   └── ...
│
├── ML_results/                    # Trained models & predictions
│   └── {hours}_hours/
│       ├── predictions_NP.csv
│       ├── predictions_PTC.csv
│       └── trained_model_*.pth
│
├── D-1_MC_results_flat/          # Base case (perfect foresight)
│   └── {hours}_hours/
│
├── D-2_base_case_fixed_NP_results_flat/   # NP forecast scenario
│   └── {hours}_hours/
│
├── D-2_base_case_fixed_PTC_results_flat/  # PTC forecast scenario
│   └── {hours}_hours/
│
├── D-1_CGM_*_results_flat/       # D-1 validation results
│   └── {hours}_hours/
│
└── Analysis/                      # Analysis outputs
    └── FBME_{hours}_hours_*/
```

---

## Execution Order

### For Full Analysis Pipeline:

1. **Generate Base Case Data** (Perfect foresight)
   ```bash
   python D-2_base_case_D-1_MC.py
   python model_D-1_CGM.py
   ```

2. **Train Forecast Models**
   ```bash
   python Neural_Network_NP.py
   python Neural_Network_PTC.py
   ```

3. **Run Forecast Scenarios**
   ```bash
   python full_pipeline_after_NN_NP.py
   python full_pipeline_after_NN_PTC.py
   python full_pipeline_after_NN_NP_perfect.py
   python full_pipeline_after_NN_PTC_perfect.py
   python full_pipeline_after_NN_NP_PD.py
   ```

4. **Calculate Metrics & Analyze**
   ```bash
   python Analysis/Calculate_metrics.py
   python Analysis/FBME_and_partial_derivatives.py
   python Analysis/Fairness.py
   python Analysis/Shapley_analysis.py
   ```

---

## Data Flow Summary

**Input Data** → **D-2 DC-OPF (Base Case)** → **Train ML Models** → **D-2 DC-OPF (with Forecasts)** → **D-1 Market Coupling** → **D-1 CGM Validation** → **Analysis & Metrics**

Each stage produces intermediate results that feed into the next stage, allowing for comprehensive comparison between perfect foresight and forecast-based market coupling approaches.
