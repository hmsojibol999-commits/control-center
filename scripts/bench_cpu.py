"""Small CPU benchmark: cores, RAM, single-core and all-core speed."""
import json, os, platform, time
from multiprocessing import Pool


def work(_):
    x = 0
    for i in range(20_000_000):
        x = (x + i * i) % 1_000_003
    return x


def main():
    n = os.cpu_count() or 1
    t = time.time()
    work(0)
    single = time.time() - t
    t = time.time()
    with Pool(n) as p:
        p.map(work, range(n))
    multi = time.time() - t
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    out = {"cpus": n, "ram_gb": round(ram, 1), "single_s": round(single, 2), "all_core_s": round(multi, 2),
           "throughput_vs_one_core": round(n * single / multi, 2), "machine": platform.processor() or platform.machine()}
    print("BENCH", json.dumps(out))
    with open("bench.json", "w") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
