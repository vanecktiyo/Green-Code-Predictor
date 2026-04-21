import pandas as pd

df = pd.read_csv('output/energy_measurements_codecarbon.csv')

print("=" * 80)
print("[BENCHMARK RESULTS]")
print("=" * 80)

print("\nStatus Distribution:")
print(df['status'].value_counts())

print(f"\nTotal rows: {len(df)}")
print(f"Successful codes: {(df['status'] == 'success').sum()}")
print(f"Success rate: {100 * (df['status'] == 'success').sum() / len(df):.1f}%")

success_df = df[df['status'] == 'success']
if len(success_df) > 0:
    print(f"\n[ENERGY STATS] (for successful codes)")
    print(f"  Average: {success_df['energy_joules'].mean():.4f} J")
    print(f"  Min: {success_df['energy_joules'].min():.4f} J")
    print(f"  Max: {success_df['energy_joules'].max():.4f} J")
    print(f"  Std Dev: {success_df['energy_joules'].std():.4f} J")

print(f"\n[EXECUTION TIME STATS]")
print(f"  Average: {df['exec_time_ms'].mean():.2f} ms")
print(f"  Min: {df['exec_time_ms'].min():.2f} ms")
print(f"  Max: {df['exec_time_ms'].max():.2f} ms")

print(f"\n[FIRST 10 ROWS]")
print(df.head(10).to_string())

print("\n" + "=" * 80)
