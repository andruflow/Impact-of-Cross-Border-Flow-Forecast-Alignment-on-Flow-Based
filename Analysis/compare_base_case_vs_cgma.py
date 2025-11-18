"""
Comparison of D-1 MC Error between Base Case and CGMA Pipeline

This script compares the Flow-Based Model Error (FBME) between:
1. Base Case Pipeline (no forecast alignment)
2. CGMA Pipeline (with NP forecast alignment)

FBME measures the error in predicting flow changes between D-2 and D-1:
FBME = Actual Flow Change - Predicted Flow Change using PTDF
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Configuration
Number_of_days = 30 * 6
Number_of_hours = Number_of_days * 24
script_dir = os.path.dirname(os.path.abspath(__file__))

print("=" * 80)
print("D-1 MC ERROR COMPARISON: BASE CASE vs CGMA (NP Alignment)")
print("=" * 80)
print(f"\nAnalyzing {Number_of_hours} hours ({Number_of_days} days) of data\n")

# ============================================================================
# 1. LOAD FBME DATA
# ============================================================================

def load_parquet(file_path):
    full_path = os.path.abspath(os.path.join(script_dir, file_path))
    return pd.read_parquet(full_path)

print("Loading FBME data...")
FBME_basecase = load_parquet(f"FBME_{Number_of_hours}_hours_flat_base_case/FBME_flat.parquet")
FBME_cgma = load_parquet(f"FBME_{Number_of_hours}_hours_flat_fixed_NP/FBME_flat.parquet")

print(f"  Base Case FBME shape: {FBME_basecase.shape}")
print(f"  CGMA FBME shape: {FBME_cgma.shape}")

# Align the data by taking the intersection of indices
common_index = FBME_basecase.index.intersection(FBME_cgma.index)
print(f"  Common timesteps: {len(common_index)}")
FBME_basecase = FBME_basecase.loc[common_index]
FBME_cgma = FBME_cgma.loc[common_index]
print(f"  Aligned Base Case FBME shape: {FBME_basecase.shape}")
print(f"  Aligned CGMA FBME shape: {FBME_cgma.shape}")

# ============================================================================
# 2. CALCULATE STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("FBME STATISTICS COMPARISON")
print("=" * 80)

def calculate_fbme_stats(fbme_df, label):
    """Calculate comprehensive statistics for FBME"""
    fbme_abs = fbme_df.abs()
    fbme_flat = fbme_df.values.flatten()
    fbme_abs_flat = fbme_abs.values.flatten()

    stats = {
        'Mean Absolute FBME (MW)': fbme_abs.mean().mean(),
        'Std Dev FBME (MW)': fbme_flat.std(),
        'Max Absolute FBME (MW)': fbme_abs_flat.max(),
        'Median Absolute FBME (MW)': np.median(fbme_abs_flat),
        '95th Percentile Abs FBME (MW)': np.percentile(fbme_abs_flat, 95),
        '99th Percentile Abs FBME (MW)': np.percentile(fbme_abs_flat, 99),
        'Mean FBME per hour (MW)': fbme_abs.mean(axis=1).mean(),
        'Mean FBME per CNEC (MW)': fbme_abs.mean(axis=0).mean(),
    }
    return stats

stats_basecase = calculate_fbme_stats(FBME_basecase, "Base Case")
stats_cgma = calculate_fbme_stats(FBME_cgma, "CGMA")

# Create comparison dataframe
comparison_df = pd.DataFrame({
    'Base Case': stats_basecase,
    'CGMA (NP Aligned)': stats_cgma,
})
comparison_df['Absolute Difference'] = comparison_df['CGMA (NP Aligned)'] - comparison_df['Base Case']
comparison_df['Relative Change (%)'] = (
    (comparison_df['CGMA (NP Aligned)'] - comparison_df['Base Case']) /
    comparison_df['Base Case'] * 100
)

print("\n" + comparison_df.round(2).to_string())

# ============================================================================
# 3. LOAD OVERLOAD DATA
# ============================================================================

print("\n" + "=" * 80)
print("OVERLOAD COMPARISON")
print("=" * 80)

def load_csv(file_path):
    full_path = os.path.abspath(os.path.join(script_dir, file_path))
    return pd.read_csv(full_path, index_col=0)

overload_basecase = load_csv(f"../D-1_CGM_results_flat/{Number_of_hours}_hours/overload_df.csv")
overload_cgma = load_csv(f"../D-1_CGM_fixed_NP_results_flat/{Number_of_hours}_hours/overload_df.csv")

# Align overload data
overload_basecase = overload_basecase.loc[common_index]
overload_cgma = overload_cgma.loc[common_index]

def calculate_overload_stats(overload_df):
    return {
        'Number of Overloads': overload_df.count().sum(),
        'Summed Overloads (MW)': overload_df.abs().sum().sum(),
        'Max Overload (MW)': overload_df.abs().max().max(),
        'Mean Overload (MW)': overload_df.abs().mean().mean(),
    }

overload_stats_basecase = calculate_overload_stats(overload_basecase)
overload_stats_cgma = calculate_overload_stats(overload_cgma)

overload_comparison = pd.DataFrame({
    'Base Case': overload_stats_basecase,
    'CGMA (NP Aligned)': overload_stats_cgma,
})
overload_comparison['Absolute Difference'] = (
    overload_comparison['CGMA (NP Aligned)'] - overload_comparison['Base Case']
)
overload_comparison['Relative Change (%)'] = (
    (overload_comparison['CGMA (NP Aligned)'] - overload_comparison['Base Case']) /
    overload_comparison['Base Case'] * 100
)

print("\n" + overload_comparison.round(2).to_string())

# ============================================================================
# 4. TEMPORAL ANALYSIS
# ============================================================================

print("\n" + "=" * 80)
print("TEMPORAL ANALYSIS")
print("=" * 80)

# Calculate mean absolute FBME per hour for both pipelines
fbme_per_hour_basecase = FBME_basecase.abs().mean(axis=1)
fbme_per_hour_cgma = FBME_cgma.abs().mean(axis=1)

temporal_stats = pd.DataFrame({
    'Base Case': [
        fbme_per_hour_basecase.mean(),
        fbme_per_hour_basecase.std(),
        fbme_per_hour_basecase.max(),
        fbme_per_hour_basecase.min(),
    ],
    'CGMA (NP Aligned)': [
        fbme_per_hour_cgma.mean(),
        fbme_per_hour_cgma.std(),
        fbme_per_hour_cgma.max(),
        fbme_per_hour_cgma.min(),
    ]
}, index=['Mean (MW)', 'Std Dev (MW)', 'Max (MW)', 'Min (MW)'])

temporal_stats['Absolute Difference'] = temporal_stats['CGMA (NP Aligned)'] - temporal_stats['Base Case']
temporal_stats['Relative Change (%)'] = (
    (temporal_stats['CGMA (NP Aligned)'] - temporal_stats['Base Case']) /
    temporal_stats['Base Case'] * 100
)

print("\nMean Absolute FBME per Hour:")
print(temporal_stats.round(2).to_string())

# ============================================================================
# 5. SPATIAL ANALYSIS (PER CNEC)
# ============================================================================

print("\n" + "=" * 80)
print("SPATIAL ANALYSIS (PER CNEC)")
print("=" * 80)

fbme_per_cnec_basecase = FBME_basecase.abs().mean(axis=0)
fbme_per_cnec_cgma = FBME_cgma.abs().mean(axis=0)

spatial_stats = pd.DataFrame({
    'Base Case': [
        fbme_per_cnec_basecase.mean(),
        fbme_per_cnec_basecase.std(),
        fbme_per_cnec_basecase.max(),
        fbme_per_cnec_basecase.min(),
    ],
    'CGMA (NP Aligned)': [
        fbme_per_cnec_cgma.mean(),
        fbme_per_cnec_cgma.std(),
        fbme_per_cnec_cgma.max(),
        fbme_per_cnec_cgma.min(),
    ]
}, index=['Mean (MW)', 'Std Dev (MW)', 'Max (MW)', 'Min (MW)'])

spatial_stats['Absolute Difference'] = spatial_stats['CGMA (NP Aligned)'] - spatial_stats['Base Case']
spatial_stats['Relative Change (%)'] = (
    (spatial_stats['CGMA (NP Aligned)'] - spatial_stats['Base Case']) /
    spatial_stats['Base Case'] * 100
)

print("\nMean Absolute FBME per CNEC:")
print(spatial_stats.round(2).to_string())

# ============================================================================
# 6. VISUALIZATIONS
# ============================================================================

print("\n" + "=" * 80)
print("GENERATING VISUALIZATIONS")
print("=" * 80)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (15, 10)

fig, axes = plt.subplots(2, 3, figsize=(18, 12))
fig.suptitle('D-1 MC Error Comparison: Base Case vs CGMA (NP Alignment)',
             fontsize=16, fontweight='bold')

# 1. Distribution comparison (histograms)
ax1 = axes[0, 0]
fbme_base_flat = FBME_basecase.values.flatten()
fbme_cgma_flat = FBME_cgma.values.flatten()
ax1.hist(np.abs(fbme_base_flat), bins=100, alpha=0.5, label='Base Case', color='blue', density=True)
ax1.hist(np.abs(fbme_cgma_flat), bins=100, alpha=0.5, label='CGMA', color='orange', density=True)
ax1.set_xlabel('Absolute FBME (MW)')
ax1.set_ylabel('Density')
ax1.set_title('Distribution of Absolute FBME')
ax1.legend()
ax1.set_xlim(0, np.percentile(np.abs(fbme_base_flat), 99))

# 2. Time series comparison (mean per hour)
ax2 = axes[0, 1]
hours_to_plot = min(500, len(fbme_per_hour_basecase))
ax2.plot(fbme_per_hour_basecase[:hours_to_plot], label='Base Case', alpha=0.7, linewidth=1)
ax2.plot(fbme_per_hour_cgma[:hours_to_plot], label='CGMA', alpha=0.7, linewidth=1)
ax2.set_xlabel('Hour')
ax2.set_ylabel('Mean Absolute FBME (MW)')
ax2.set_title(f'Mean Absolute FBME per Hour (First {hours_to_plot} hours)')
ax2.legend()
ax2.grid(True, alpha=0.3)

# 3. Box plot comparison
ax3 = axes[0, 2]
box_data = [np.abs(fbme_base_flat), np.abs(fbme_cgma_flat)]
bp = ax3.boxplot(box_data, tick_labels=['Base Case', 'CGMA'], patch_artist=True, showfliers=False)
bp['boxes'][0].set_facecolor('blue')
bp['boxes'][1].set_facecolor('orange')
ax3.set_ylabel('Absolute FBME (MW)')
ax3.set_title('Box Plot Comparison (outliers hidden)')
ax3.grid(True, alpha=0.3, axis='y')

# 4. Scatter plot: Base Case vs CGMA (per hour)
ax4 = axes[1, 0]
max_val = max(fbme_per_hour_basecase.max(), fbme_per_hour_cgma.max())
ax4.scatter(fbme_per_hour_basecase, fbme_per_hour_cgma, alpha=0.5, s=10)
ax4.plot([0, max_val], [0, max_val], 'r--', label='y=x', linewidth=2)
ax4.set_xlabel('Base Case Mean Absolute FBME (MW)')
ax4.set_ylabel('CGMA Mean Absolute FBME (MW)')
ax4.set_title('Hour-by-Hour Comparison')
ax4.legend()
ax4.grid(True, alpha=0.3)

# 5. CDF comparison
ax5 = axes[1, 1]
sorted_base = np.sort(np.abs(fbme_base_flat))
sorted_cgma = np.sort(np.abs(fbme_cgma_flat))
cdf_base = np.arange(1, len(sorted_base) + 1) / len(sorted_base)
cdf_cgma = np.arange(1, len(sorted_cgma) + 1) / len(sorted_cgma)
ax5.plot(sorted_base, cdf_base, label='Base Case', linewidth=2)
ax5.plot(sorted_cgma, cdf_cgma, label='CGMA', linewidth=2)
ax5.set_xlabel('Absolute FBME (MW)')
ax5.set_ylabel('Cumulative Probability')
ax5.set_title('Cumulative Distribution Function')
ax5.legend()
ax5.grid(True, alpha=0.3)
ax5.set_xlim(0, np.percentile(sorted_base, 99))

# 6. Improvement metric (difference)
ax6 = axes[1, 2]
improvement = fbme_per_hour_basecase - fbme_per_hour_cgma
ax6.hist(improvement, bins=100, alpha=0.7, color='green', edgecolor='black')
ax6.axvline(x=0, color='red', linestyle='--', linewidth=2, label='No change')
ax6.axvline(x=improvement.mean(), color='blue', linestyle='--', linewidth=2,
            label=f'Mean: {improvement.mean():.2f} MW')
ax6.set_xlabel('FBME Reduction (Base Case - CGMA) (MW)')
ax6.set_ylabel('Frequency')
ax6.set_title('FBME Change per Hour (positive = CGMA better)')
ax6.legend()
ax6.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
output_path = os.path.join(script_dir, f'comparison_base_case_vs_cgma_{Number_of_hours}h.png')
plt.savefig(output_path, dpi=300, bbox_inches='tight')
print(f"\nVisualization saved to: {output_path}")

# ============================================================================
# 7. SUMMARY STATISTICS
# ============================================================================

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

improvement_stats = {
    'Mean FBME Reduction (MW)': improvement.mean(),
    'Median FBME Reduction (MW)': improvement.median(),
    'Std Dev of Reduction (MW)': improvement.std(),
    'Hours with Improvement': (improvement > 0).sum(),
    'Hours with Degradation': (improvement < 0).sum(),
    'Percentage Hours Improved (%)': (improvement > 0).sum() / len(improvement) * 100,
}

print("\nImprovement Statistics (Base Case - CGMA):")
for key, value in improvement_stats.items():
    print(f"  {key:<35}: {value:>12.2f}")

# Overall conclusion
overall_mean_reduction = improvement.mean()
overall_percent_change = (stats_cgma['Mean Absolute FBME (MW)'] -
                          stats_basecase['Mean Absolute FBME (MW)']) / stats_basecase['Mean Absolute FBME (MW)'] * 100

print("\n" + "=" * 80)
if overall_mean_reduction > 0:
    print(f"CONCLUSION: CGMA reduces mean absolute FBME by {overall_mean_reduction:.2f} MW")
    print(f"            ({overall_percent_change:.2f}% reduction)")
elif overall_mean_reduction < 0:
    print(f"CONCLUSION: CGMA increases mean absolute FBME by {abs(overall_mean_reduction):.2f} MW")
    print(f"            ({abs(overall_percent_change):.2f}% increase)")
else:
    print("CONCLUSION: CGMA has no significant impact on mean absolute FBME")
print("=" * 80)

# Save summary to CSV
summary_csv_path = os.path.join(script_dir, f'comparison_summary_{Number_of_hours}h.csv')
comparison_df.to_csv(summary_csv_path)
print(f"\nFBME statistics saved to: {summary_csv_path}")

overload_csv_path = os.path.join(script_dir, f'overload_comparison_{Number_of_hours}h.csv')
overload_comparison.to_csv(overload_csv_path)
print(f"Overload statistics saved to: {overload_csv_path}")

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)
