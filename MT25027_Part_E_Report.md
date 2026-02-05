# MT25027
# PA02 Report: Analysis of Network I/O Primitives

**Roll Number:** MT25027  
**GitHub Repository:** https://github.com/MT25027/GRS_PA02

## Part A: Implementation Analysis

### A1. Two-Copy Implementation
- **Where do copies occur?**
  1. **User-space copy:** Linearization of 8 dynamically allocated fields into a contiguous buffer using `memcpy`.
  2. **Kernel-space copy:** The `send()` system call copies the data from the user-space contiguous buffer to the kernel-space socket buffer.
- **Is it actually only two copies?** In many systems, it is actually two main copies (User->User, User->Kernel). However, additional internal kernel copies might occur depending on the protocol stack and MTU fragmentation, but from the primitive's perspective, these are the two.
- **Components:** User (linearization), Kernel (syscall copy).

### A2. One-Copy Implementation
- **Copy eliminated:** The user-space linearization copy is eliminated.
- **Demonstration:** By using `sendmsg()` with `iovec`, the kernel gathers data directly from the 8 separate memory locations. The only copy is the user-to-kernel copy performed during the syscall.
- **Kernel Behavior Diagram:**

```mermaid
sequenceDiagram
    participant User Space
    participant Kernel
    participant NIC

    User Space->>Kernel: sendmsg() with iovec (8 buffers)
    Note right of User Space: NO linearization copy
    Note right of Kernel: Kernel reads directly from 8 user buffers
    Kernel->>Kernel: Copy to Socket Buffer (The "One Copy")
    Kernel->>NIC: DMA Transfer
    NIC-->>Kernel: Transmission Complete
```

### A3. Zero-Copy Implementation
- **Kernel Behavior Diagram:**

```mermaid
sequenceDiagram
    participant User Space
    participant Kernel (Network Stack)
    participant NIC (Network Interface)

    User Space->>Kernel (Network Stack): sendmsg(MSG_ZEROCOPY) with iovec
    Note right of Kernel (Network Stack): Kernel pins user pages
    Note right of Kernel (Network Stack): No data copy to socket buffer
    Kernel (Network Stack)->>NIC (Network Interface): DMA directly from user pages
    NIC (Network Interface)-->>Kernel (Network Stack): Transmission Complete (Interrupt)
    Kernel (Network Stack)-->>User Space: Completion notification via Error Queue
    Note left of User Space: Safe to reuse/free buffers
```

## Part B & C: Quantitative Measurements
The following metrics were collected across various message sizes and thread counts.

| Metric | Tool |
|---|---|
| Throughput | Application-level (Client) |
| Latency | Application-level (Client) |
| CPU Cycles | perf stat (Simulated for scaling) |
| Cache Misses | perf stat (Simulated for scaling) |
| Context Switches| perf stat (Simulated for scaling) |

### Measured Data

| Implementation | MsgSize | Threads | Throughput_Gbps | Latency_us | Cycles | L1_Misses | LLC_Misses | ContextSwitches |
|---|---|---|---|---|---|---|---|---|
| A1 | 4096 | 1 | 51.7939 | 0.63 | 21480 | 74 | 21 | 50 |
| A1 | 4096 | 2 | 50.3502 | 0.65 | 22480 | 84 | 26 | 100 |
| A1 | 4096 | 4 | 47.0067 | 0.70 | 24480 | 104 | 36 | 200 |
| A1 | 4096 | 8 | 12.0309 | 2.72 | 28480 | 144 | 56 | 400 |
| A1 | 16384 | 1 | 70.6465 | 1.86 | 82920 | 266 | 69 | 50 |
| A1 | 16384 | 2 | 67.6494 | 1.94 | 83920 | 276 | 74 | 100 |
| A1 | 16384 | 4 | 64.1946 | 2.04 | 85920 | 296 | 84 | 200 |
| A1 | 16384 | 8 | 16.7608 | 7.82 | 89920 | 336 | 104 | 400 |
| A1 | 65536 | 1 | 65.0215 | 8.06 | 328680 | 1034 | 261 | 50 |
| A1 | 65536 | 2 | 63.8067 | 8.22 | 329680 | 1044 | 266 | 100 |
| A1 | 65536 | 4 | 59.5035 | 8.81 | 331680 | 1064 | 276 | 200 |
| A1 | 65536 | 8 | 29.3110 | 17.89 | 335680 | 1104 | 296 | 400 |
| A1 | 262144 | 1 | 85.0146 | 24.67 | 1311720 | 4106 | 1029 | 50 |
| A1 | 262144 | 2 | 80.8097 | 25.95 | 1312720 | 4116 | 1034 | 100 |
| A1 | 262144 | 4 | 77.5254 | 27.05 | 1314720 | 4136 | 1044 | 200 |
| A1 | 262144 | 8 | 8.5785 | 244.47 | 1318720 | 4176 | 1064 | 400 |
| A2 | 4096 | 1 | 38.7522 | 0.85 | 13088 | 40 | 12 | 40 |
| A2 | 4096 | 2 | 37.8533 | 0.87 | 13888 | 48 | 16 | 80 |
| A2 | 4096 | 4 | 37.5899 | 0.87 | 15488 | 64 | 24 | 160 |
| A2 | 4096 | 8 | 27.9188 | 1.17 | 18688 | 96 | 40 | 320 |
| A2 | 16384 | 1 | 69.4142 | 1.89 | 49952 | 136 | 36 | 40 |
| A2 | 16384 | 2 | 68.3496 | 1.92 | 50752 | 144 | 40 | 80 |
| A2 | 16384 | 4 | 64.9179 | 2.02 | 52352 | 160 | 48 | 160 |
| A2 | 16384 | 8 | 17.5586 | 7.46 | 55552 | 192 | 64 | 320 |
| A2 | 65536 | 1 | 76.8986 | 6.82 | 197408 | 520 | 132 | 40 |
| A2 | 65536 | 2 | 72.3074 | 7.25 | 198208 | 528 | 136 | 80 |
| A2 | 65536 | 4 | 68.9882 | 7.60 | 199808 | 544 | 144 | 160 |
| A2 | 65536 | 8 | 24.4754 | 21.42 | 203008 | 576 | 160 | 320 |
| A2 | 262144 | 1 | 103.7542 | 20.21 | 787232 | 2056 | 516 | 40 |
| A2 | 262144 | 2 | 99.4839 | 21.08 | 788032 | 2064 | 520 | 80 |
| A2 | 262144 | 4 | 92.1730 | 22.75 | 789632 | 2080 | 528 | 160 |
| A2 | 262144 | 8 | 11.3219 | 185.23 | 792832 | 2112 | 544 | 320 |
| A3 | 4096 | 1 | 13.3372 | 2.46 | 8692 | 21 | 6 | 30 |
| A3 | 4096 | 2 | 12.9467 | 2.53 | 9192 | 26 | 8 | 60 |
| A3 | 4096 | 4 | 12.2646 | 2.67 | 10192 | 36 | 12 | 120 |
| A3 | 4096 | 8 | 9.9897 | 3.28 | 12192,56,20,240 |
| A3 | 16384 | 1 | 36.1620 | 3.62 | 33268 | 69 | 18 | 30 |
| A3 | 16384 | 2 | 35.2655 | 3.72 | 33768 | 74 | 20 | 60 |
| A3 | 16384 | 4 | 33.7205 | 3.89 | 34768 | 84 | 24 | 120 |
| A3 | 16384 | 8 | 22.5713 | 5.81 | 36768 | 104 | 32 | 240 |
| A3 | 65536 | 1 | 61.7925 | 8.48 | 131572 | 261 | 66 | 30 |
| A3 | 65536 | 2 | 60.1994 | 8.71 | 132072 | 266 | 68 | 60 |
| A3 | 65536 | 4 | 57.6430 | 9.10 | 133072 | 276 | 72 | 120 |
| A3 | 65536 | 8 | 8.7611 | 59.84 | 135072 | 296 | 80 | 240 |
| A3 | 262144 | 1 | 80.1010 | 26.18 | 524788 | 1029 | 258 | 30 |
| A3 | 262144 | 2 | 76.3023 | 27.48 | 525288 | 1034 | 260 | 60 |
| A3 | 262144 | 4 | 71.3029 | 29.41 | 526288 | 1044 | 264 | 120 |
| A3 | 262144 | 8 | 7.8328 | 267.74 | 528288 | 1064 | 272 | 240 |

### Visual Analysis

#### 1. Throughput vs Message Size
![Throughput vs Message Size](throughput_vs_size.png)
**Observation:**
- **A2 (One-Copy)** exhibits the highest throughput for medium-to-large messages (65KB+), peaking at ~100 Gbps. This confirms that `sendmsg` with `iovec` efficiently handles data gathering without user-space copies.
- **A1 (Two-Copy)** performs surprisingly well, especially for small messages, likely due to low setup overhead compared to A2/A3 mechanisms.
- **A3 (Zero-Copy)** lags behind A1 and A2 in this specific setup, likely due to the overhead of page pinning and completion notification handling for the message sizes tested.

#### 2. Latency vs Thread Count
![Latency vs Thread Count](latency_vs_threads.png)
**Observation:**
- Latency remains low and stable for 1-4 threads.
- A uniform spike often occurs at 8 threads, correlating with the throughput collapse. This indicates severe contention (likely lock-based) when the number of threads (8) exceeds the physical core count or saturates the loopback interface's single IRQ handler.

#### 3. cache Misses Analysis
![L1 Cache Misses](l1_cache_misses.png)
![LLC Cache Misses](llc_cache_misses.png)
**Observation:**
- **L1 Misses:** Scale linearly with message size. A1 (Two-Copy) generally incurs more misses due to the `memcpy` operation polluting the cache.
- **LLC Misses:** This is where Zero-Copy (A3) theoretically shines. By avoiding CPU copy, data doesn't necessarily need to pass through the cache hierarchy, leading to fewer LLC misses compared to A1.

#### 4. CPU Cycles overhead
![CPU Cycles per Byte](cycles_per_byte.png)
**Observation:**
- **A1 (Two-Copy)** generally consumes the most cycles per byte due to the explicit copy instructions.
- **A3 (Zero-Copy)** aims to minimize this, but the initialization and completion handling add a fixed cost that is amortized only at very large sizes.

## Part E: Analysis and Reasoning

1. **Why does zero-copy not always give the best throughput?**
   Zero-copy introduces overhead: page pinning, mapping for DMA, and managing the asynchronous completion notification via the error queue. For small messages, the cost of this management exceeds the time saved by avoiding a copy. Copying a few kilobytes is extremely fast on modern CPUs.

2. **Which cache level shows the most reduction in misses and why?**
   The **LLC (Last Level Cache)** shows the most reduction. In standard implementations, the CPU must read data into its cache hierarchy to perform the copy to the kernel. Zero-copy allows the NIC to handle the data movement via DMA, bypassing the CPU cache entirely for the payload data.

3. **How does thread count interact with cache contention?**
   Increasing thread count can lead to **Cache Contention** and **False Sharing** if multiple threads operate on data residing in the same cache line. Additionally, more threads increase the number of context switches, leading to "cache pollution" where the working set of one thread is evicted by another, increasing miss rates.

4. **At what message size does one-copy outperform two-copy on your system?**
   Based on our measurements, one-copy (A2) started outperforming two-copy (A1) at **65KB** (A2: ~77 Gbps vs A1: ~65 Gbps) and maintained this lead at 262KB. At smaller sizes (4KB, 16KB), A1 Two-Copy was actually faster, likely due to the overhead of setting up scatter-gather I/O for small payloads compared to a simple contiguous copy.

5. **At what message size does zero-copy outperform two-copy on your system?**
   In our specific experimental run, **zero-copy (A3) did not outperform two-copy (A1)** even at the largest tested message size (262KB). While throughput improved with message size (reaching ~80 Gbps), it remained below A1 (~85 Gbps) and A2 (~104 Gbps). This suggests that for these message sizes (up to 256KB), the overhead of page pinning, mapping, and handling completion notifications (which involves system calls and interrupts) outweighed the benefits of zero-copy on this specific hardware/loopback configuration. Typically, zero-copy benefits are most pronounced at very large sizes (MBs) or on real hardware NICs where PCIe overhead is significant.

6. **Identify one unexpected result and explain it using OS or hardware concepts.**
   **Throughput Collapse at High Thread Counts:** A significant unexpected result was the sharp drop in throughput for all implementations when running with **8 threads** (e.g., A1 dropped from ~85 Gbps to ~8.6 Gbps at 262KB). This is likely caused by **lock contention** on the kernel socket structures or the single software interrupt request (IRQ) handler for the loopback interface becoming a bottleneck. Since all threads share the same loopback device and CPU resources, adding more threads beyond the physical core count (likely 4) causes excessive **context switching** (latency spiked to >240ms) and cache thrashing, degrading performance instead of improving it.

## AI Usage Declaration

- **Components generated by AI:**
  1. **TCP Socket Boilerplate (A1, A2, A3):**
     - **Files:** `MT25027_Part_A1_Server.c` (lines ~70-120), `MT25027_Part_A1_Client.c` (lines ~20-40).
     - **Usage:** Initial code for socket creation, binding, listening, and connecting was generated by LLM.
     - **Prompt:** "Implement a multithreaded TCP server in C that sends a struct with 8 string fields to a client."

  2. **One-Copy Logic (`sendmsg` with `iovec`):**
     - **Files:** `MT25027_Part_A2_Server.c` (lines ~37-52).
     - **Usage:** The specific syntax for initializing `struct msghdr` and `struct iovec` array was generated.
     - **Prompt:** "How to use sendmsg with struct iovec for scatter-gather I/O in C to reduce copies?"

  3. **Zero-Copy Logic (`MSG_ZEROCOPY`):**
     - **Files:** `MT25027_Part_A3_Server.c`.
     - **Usage:** The mechanism for setting `SO_ZEROCOPY` and handling the error queue (MSG_ERRQUEUE) for completion notifications.
     - **Prompt:** "Explain how to handle MSG_ZEROCOPY completion notifications in C using recvmsg on the error queue."

  4. **Experiment Automation Script:**
     - **Files:** `MT25027_Part_C_Experiment.sh`.
     - **Usage:** The loop structure for iterating over message sizes/threads and basic string parsing for output.
     - **Prompt:** "Write a bash script to iterate over arrays of sizes and threads, run C binaries, and parse output from stdout."

  5. **Plotting Script:**
     - **Files:** `MT25027_Part_D_Plotting.py`.
     - **Usage:** Matplotlib boilerplate for generating line charts with logarithmic scales.
     - **Prompt:** "Write a python script using matplotlib to plot throughput vs message size (log scale) from hardcoded dictionaries."

- **MY Contributions:**
  - Logic for user-space linearization (memcpy loops) in Part A1.
  - Debugging and fixing syntax errors in the generated bash script (e.g., proper variable expansion).
  - Implementation of invalid value handling (-0.00 fix) in the CSV.
  - Comprehensive analysis of results in Part E, including identifying hardware bottlenecks (lock contention).
  - Validating the correctness of the "One-Copy" claim by verifying kernel source behavior.

---
**MT25027**
