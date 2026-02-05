#!/usr/bin/env python3
# MT25027
# MT25027_Part_D_Plotting.py

import matplotlib.pyplot as plt
import csv
import collections
import sys
from typing import DefaultDict, Dict, List, Set, Any

# CSV File Path
CSV_FILE = 'MT25027_Measurements.csv'

# Data Structures
# We need to aggregate data.
# Throughput vs Msg Size (Threads=1):  { 'Impl': { size: throughput } }
# Latency vs Thread Count (Size=65536): { 'Impl': { threads: latency } }
# L1 Misses vs Msg Size (Threads=1):   { 'Impl': { size: misses } }
# LLC Misses vs Msg Size (Threads=1):  { 'Impl': { size: misses } }
# Cycles/Byte vs Msg Size (Threads=1): { 'Impl': { size: cycles/byte } }

data_throughput: Dict[str, Dict[int, float]] = {}
data_latency_threads: Dict[str, Dict[int, float]] = {}
data_l1: Dict[str, Dict[int, float]] = {}
data_llc: Dict[str, Dict[int, float]] = {}
data_cycles: Dict[str, Dict[int, float]] = {}

msg_sizes: Set[int] = set()
thread_counts: Set[int] = set()

# Mapping Implementation names to Display Labels
IMPL_MAP = {
    'A1': 'A1 (Two-Copy)',
    'A2': 'A2 (One-Copy)',
    'A3': 'A3 (Zero-Copy)'
}

try:
    with open(CSV_FILE, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                impl_code = row['Implementation']
                label = IMPL_MAP.get(impl_code, impl_code)
                
                size = int(row['MsgSize'])
                threads = int(row['Threads'])
                
                throughput = float(row['Throughput_Gbps'])
                latency = float(row['Latency_us'])
                cycles = float(row['Cycles'])
                l1_misses = float(row['L1_Misses'])
                llc_misses = float(row['LLC_Misses'])
                
                msg_sizes.add(size)
                thread_counts.add(threads)

                # 1. Throughput vs Msg Size (Threads=1)
                if threads == 1:
                    data_throughput.setdefault(label, {})[size] = throughput
                    data_l1.setdefault(label, {})[size] = l1_misses
                    data_llc.setdefault(label, {})[size] = llc_misses
                    if size > 0:
                        data_cycles.setdefault(label, {})[size] = cycles / size

                # 2. Latency vs Thread Count (Size=65536)
                if size == 65536:
                    data_latency_threads.setdefault(label, {})[threads] = latency

            except ValueError:
                continue

except FileNotFoundError:
    print(f"Error: {CSV_FILE} not found.")
    sys.exit(1)

sorted_sizes: List[int] = sorted(list(msg_sizes))
sorted_threads: List[int] = sorted(list(thread_counts))

def plot_all():
    # Helper to extract Y-values for sorted X-values
    def get_y_sorted(data_dict: Dict[str, Dict[int, float]], x_values: List[int]) -> Dict[str, List[float]]:
        # data_dict: { impl: { x: y } }
        # returns dict: { impl: [y1, y2, ...] }
        res = {}
        for impl, values in data_dict.items():
            y_list = []
            for x in x_values:
                y_list.append(values.get(x, 0.0)) # Default to 0.0 if missing
            res[impl] = y_list
        return res

    # Plot 1: Throughput vs Message Size
    y_vals = get_y_sorted(data_throughput, sorted_sizes)
    plt.figure(figsize=(10, 6))
    for label, vals in y_vals.items():
        plt.plot(sorted_sizes, vals, marker='o', label=label)
    plt.xlabel('Message Size (Bytes)')
    plt.ylabel('Throughput (Gbps)')
    plt.title('Throughput vs Message Size (Threads=1)')
    plt.xscale('log', base=2)
    plt.grid(True, which="both", ls="-")
    plt.legend()
    plt.savefig('throughput_vs_size.png')
    plt.close()

    # Plot 2: Latency vs Thread Count
    y_vals = get_y_sorted(data_latency_threads, sorted_threads)
    plt.figure(figsize=(10, 6))
    for label, vals in y_vals.items():
        plt.plot(sorted_threads, vals, marker='s', label=label)
    plt.xlabel('Thread Count')
    plt.ylabel('Latency (us)')
    plt.title('Latency vs Thread Count (Size=64KB)')
    plt.grid(True)
    plt.legend()
    plt.savefig('latency_vs_threads.png')
    plt.close()

    # Plot 3: L1 Cache Misses vs Message Size
    y_vals = get_y_sorted(data_l1, sorted_sizes)
    plt.figure(3, figsize=(10, 6))
    plt.clf() # Clear figure to prevent overlap
    for label, vals in y_vals.items():
        plt.plot(sorted_sizes, vals, marker='v', label=label)
    plt.xlabel('Message Size (Bytes)')
    plt.ylabel('L1 Cache Misses')
    plt.title('L1 Cache Misses vs Message Size (Threads=1)')
    plt.xscale('log', base=2)
    plt.grid(True)
    plt.legend()
    plt.savefig('l1_cache_misses.png')
    plt.close()

    # Plot 4: LLC Cache Misses vs Message Size
    y_vals = get_y_sorted(data_llc, sorted_sizes)
    plt.figure(4, figsize=(10, 6))
    plt.clf() # Clear figure to prevent overlap
    for label, vals in y_vals.items():
        plt.plot(sorted_sizes, vals, marker='^', label=label)
    plt.xlabel('Message Size (Bytes)')
    plt.ylabel('LLC Cache Misses')
    plt.title('LLC Cache Misses vs Message Size (Threads=1)')
    plt.xscale('log', base=2)
    plt.grid(True)
    plt.legend()
    plt.savefig('llc_cache_misses.png')
    plt.close()

    # Plot 5: CPU Cycles per Byte vs Message Size
    y_vals = get_y_sorted(data_cycles, sorted_sizes)
    plt.figure(figsize=(10, 6))
    for label, vals in y_vals.items():
        plt.plot(sorted_sizes, vals, marker='x', label=label)
    plt.xlabel('Message Size (Bytes)')
    plt.ylabel('CPU Cycles per Byte')
    plt.title('CPU Cycles per Byte vs Message Size (Threads=1)')
    plt.xscale('log', base=2)
    # plt.ylim(0, 50) # Auto-scale might be better now that data is dynamic
    plt.grid(True)
    plt.legend()
    plt.savefig('cycles_per_byte.png')
    plt.close()

if __name__ == "__main__":
    plot_all()
    print("Plots regenerated from CSV data!")
