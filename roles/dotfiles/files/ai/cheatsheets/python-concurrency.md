# Concurrency Models in Python

Comparative architectural breakdown of Python's concurrency paradigms: `AsyncIO`, `Threading`, and `Multiprocessing`.

| Feature | AsyncIO | Threading | Multiprocessing |
| :--- | :--- | :--- | :--- |
| **Context Switch** | **Cooperative (Fast)** — code explicitly yields control via `await`. | **Preemptive (Slow)** — OS scheduler pauses and switches threads. | **Preemptive (Slow)** — OS scheduler pauses and switches processes. |
| **Best For** | **High-concurrency I/O** (WebSockets, 10k+ connections, non-blocking APIs). | **Blocking I/O** (delegating network/storage I/O so the main thread stays responsive). | **CPU-bound computation** (data processing, ML, cryptography). |
| **Memory & Data** | **Shared (Efficient)** — single event loop and address space. | **Shared (Careful)** — threads share memory; requires locks to prevent race conditions. | **Isolated (Expensive)** — separate process memory; data must be serialized/copied across IPC. |
| **Parallelism & GIL** | **None** — single-threaded; one coroutine executes at a time. | **Concurrent during I/O** — one thread executes Python bytecode at a time; GIL is released during blocking I/O. | **True parallelism** — multiple OS processes execute simultaneously across CPU cores. |
