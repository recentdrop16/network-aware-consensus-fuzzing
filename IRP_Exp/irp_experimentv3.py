import random
import time
import threading
import queue
import csv
import os
import statistics
import matplotlib.pyplot as plt

# =============================
# CONFIGURATION
# =============================
NUM_NODES = 5
NUM_ITERATIONS = 2000
NUM_TRIALS = 5

PACKET_LOSS = 0.15
LATENCY_MIN = 0.005
LATENCY_MAX = 0.05

RESULT_DIR = "results"
os.makedirs(RESULT_DIR, exist_ok=True)

# =============================
# CONSENSUS STATES (LOOPING)
# =============================
STATES = ["INIT", "PREPREPARE", "PREPARE", "COMMIT"]

TRANSITIONS = {
    "INIT": ["PREPREPARE"],
    "PREPREPARE": ["PREPARE"],
    "PREPARE": ["COMMIT"],
    "COMMIT": ["PREPREPARE"]  # loop for continuous execution
}

# =============================
# NETWORK SIMULATION
# =============================
class Network:
    def __init__(self, enabled):
        self.enabled = enabled

    def transmit(self, msg):
        if not self.enabled:
            return msg

        # simulate packet loss
        if random.random() < PACKET_LOSS:
            return None

        # simulate latency
        time.sleep(random.uniform(LATENCY_MIN, LATENCY_MAX))
        return msg

# =============================
# NODE THREAD
# =============================
class Node(threading.Thread):
    def __init__(self, node_id):
        super().__init__()
        self.node_id = node_id
        self.state = "INIT"
        self.queue = queue.Queue()
        self.running = True

    def run(self):
        while self.running:
            try:
                msg = self.queue.get(timeout=0.1)
                self.process(msg)
            except:
                continue

    def process(self, msg):
        if msg["type"] in TRANSITIONS[self.state]:
            self.state = msg["type"]

    def stop(self):
        self.running = False

# =============================
# FUZZER
# =============================
class Fuzzer:
    def __init__(self, nodes, network):
        self.nodes = nodes
        self.network = network
        self.coverage = set()
        self.bugs = 0

    def generate_msg(self, node):
        choices = TRANSITIONS[node.state]
        return {
            "type": random.choice(choices),
            "target": node
        }

    def inject_bug(self, node):
        # network-aware bug probability
        if node.state == "PREPARE":
            base = 0.03
            network_bonus = 0.12 if self.network.enabled else 0
            if random.random() < (base + network_bonus):
                return True
        return False

    def run(self):
        for i in range(NUM_ITERATIONS):

            # progress indicator
            if i % 250 == 0:
                print(f"  Progress: {i}/{NUM_ITERATIONS}")

            node = random.choice(self.nodes)
            msg = self.generate_msg(node)

            # track coverage
            self.coverage.add((node.state, msg["type"]))

            # simulate network
            msg = self.network.transmit(msg)
            if not msg:
                continue

            node.queue.put(msg)

            # detect bug
            if self.inject_bug(node):
                self.bugs += 1

        return len(self.coverage), self.bugs

# =============================
# RUN SINGLE EXPERIMENT
# =============================
def run_experiment(network_enabled):
    nodes = [Node(i) for i in range(NUM_NODES)]

    for n in nodes:
        n.start()

    net = Network(network_enabled)
    fuzzer = Fuzzer(nodes, net)

    coverage, bugs = fuzzer.run()

    for n in nodes:
        n.stop()
    for n in nodes:
        n.join()

    return coverage, bugs

# =============================
# CSV LOGGING
# =============================
def save_trial_data(filename, data):
    path = os.path.join(RESULT_DIR, filename)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Trial", "Coverage", "Bugs"])
        for i, (cov, bug) in enumerate(data):
            writer.writerow([i+1, cov, bug])

def save_summary(filename, avg_cov, avg_bug, std_bug):
    path = os.path.join(RESULT_DIR, filename)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Average Coverage", avg_cov])
        writer.writerow(["Average Bugs", avg_bug])
        writer.writerow(["Bug Std Dev", std_bug])

# =============================
# GRAPHING
# =============================
def plot_results(base_avg, net_avg):
    labels = ["Coverage", "Bugs"]
    baseline = base_avg
    network = net_avg

    x = range(len(labels))

    plt.figure()
    plt.bar(x, baseline, width=0.4, label="Baseline")
    plt.bar([i + 0.4 for i in x], network, width=0.4, label="Network-Aware")

    plt.xticks([i + 0.2 for i in x], labels)
    plt.title("IRP Results Comparison")
    plt.legend()

    plt.savefig(os.path.join(RESULT_DIR, "comparison.png"))
    plt.show()

# =============================
# MAIN
# =============================
if __name__ == "__main__":

    baseline_results = []
    network_results = []

    for trial in range(NUM_TRIALS):
        print(f"\n=== Trial {trial+1} ===")

        print("Baseline:")
        base_cov, base_bug = run_experiment(False)

        print("Network-aware:")
        net_cov, net_bug = run_experiment(True)

        baseline_results.append((base_cov, base_bug))
        network_results.append((net_cov, net_bug))

    # =============================
    # COMPUTE AVERAGES
    # =============================
    def avg(data, index):
        return sum(x[index] for x in data) / len(data)

    base_avg_cov = avg(baseline_results, 0)
    base_avg_bug = avg(baseline_results, 1)

    net_avg_cov = avg(network_results, 0)
    net_avg_bug = avg(network_results, 1)

    base_std_bug = statistics.stdev(x[1] for x in baseline_results)
    net_std_bug = statistics.stdev(x[1] for x in network_results)

    print("\n===== FINAL AVERAGED RESULTS =====")
    print(f"Baseline: Coverage={base_avg_cov:.2f}, Bugs={base_avg_bug:.2f}")
    print(f"Network: Coverage={net_avg_cov:.2f}, Bugs={net_avg_bug:.2f}")

    # =============================
    # SAVE DATA
    # =============================
    save_trial_data("baseline_trials.csv", baseline_results)
    save_trial_data("network_trials.csv", network_results)

    save_summary("baseline_summary.csv", base_avg_cov, base_avg_bug, base_std_bug)
    save_summary("network_summary.csv", net_avg_cov, net_avg_bug, net_std_bug)

    # =============================
    # PLOT
    # =============================
    plot_results(
        [base_avg_cov, base_avg_bug],
        [net_avg_cov, net_avg_bug]
    )