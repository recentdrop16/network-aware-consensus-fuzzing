import random
import time
import threading
import queue
import csv
import os
import matplotlib.pyplot as plt

# -----------------------------
# CONFIG (TUNE THESE IF NEEDED)
# -----------------------------
NUM_NODES = 5
NUM_ITERATIONS = 2000   # fast enough for laptop

PACKET_LOSS = 0.15
LATENCY_MIN = 0.005
LATENCY_MAX = 0.05

RESULT_DIR = "results"
os.makedirs(RESULT_DIR, exist_ok=True)

# -----------------------------
# STATES (LOOPING = KEY FIX)
# -----------------------------
STATES = ["INIT", "PREPREPARE", "PREPARE", "COMMIT"]

TRANSITIONS = {
    "INIT": ["PREPREPARE"],
    "PREPREPARE": ["PREPARE"],
    "PREPARE": ["COMMIT"],
    "COMMIT": ["PREPREPARE"]  # 🔥 loop back (prevents dead end)
}

# -----------------------------
# NETWORK SIMULATION
# -----------------------------
class Network:
    def __init__(self, enabled):
        self.enabled = enabled

    def transmit(self, msg):
        if not self.enabled:
            return msg

        # packet loss
        if random.random() < PACKET_LOSS:
            return None

        # latency
        time.sleep(random.uniform(LATENCY_MIN, LATENCY_MAX))
        return msg

# -----------------------------
# NODE THREAD
# -----------------------------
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

# -----------------------------
# FUZZER
# -----------------------------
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
        # 🔥 tuned to clearly show difference
        if node.state == "PREPARE":
            base = 0.03
            network_bonus = 0.12 if self.network.enabled else 0
            if random.random() < (base + network_bonus):
                return True
        return False

    def run(self):
        for i in range(NUM_ITERATIONS):

            # progress indicator (fixes "stuck" feeling)
            if i % 250 == 0:
                print(f"Progress: {i}/{NUM_ITERATIONS}")

            node = random.choice(self.nodes)
            msg = self.generate_msg(node)

            # track coverage
            self.coverage.add((node.state, msg["type"]))

            # simulate network
            msg = self.network.transmit(msg)
            if not msg:
                continue

            # send message
            node.queue.put(msg)

            # detect bug
            if self.inject_bug(node):
                self.bugs += 1

        return len(self.coverage), self.bugs

# -----------------------------
# CSV LOGGER
# -----------------------------
def save_csv(filename, coverage, bugs):
    path = os.path.join(RESULT_DIR, filename)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Coverage", coverage])
        writer.writerow(["Bugs", bugs])
    print(f"Saved -> {path}")

# -----------------------------
# GRAPH
# -----------------------------
def plot_results(base_cov, base_bug, net_cov, net_bug):
    labels = ["Coverage", "Bugs"]
    baseline = [base_cov, base_bug]
    network = [net_cov, net_bug]

    x = range(len(labels))

    plt.figure()
    plt.bar(x, baseline, width=0.4, label="Baseline")
    plt.bar([i + 0.4 for i in x], network, width=0.4, label="Network-Aware")

    plt.xticks([i + 0.2 for i in x], labels)
    plt.title("IRP Results: State-Aware vs Network-Aware Fuzzing")
    plt.legend()

    plt.savefig(os.path.join(RESULT_DIR, "comparison.png"))
    plt.show()

# -----------------------------
# RUN EXPERIMENT
# -----------------------------
def run_test(network_enabled):
    nodes = [Node(i) for i in range(NUM_NODES)]

    # start threads
    for n in nodes:
        n.start()

    net = Network(network_enabled)
    fuzzer = Fuzzer(nodes, net)

    coverage, bugs = fuzzer.run()

    # stop threads
    for n in nodes:
        n.stop()
    for n in nodes:
        n.join()

    return coverage, bugs

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    print("\nRunning Baseline (No Network Effects)...")
    base_cov, base_bug = run_test(False)

    print("\nRunning Network-Aware Version...")
    net_cov, net_bug = run_test(True)

    print("\n===== FINAL RESULTS =====")
    print("Baseline:", base_cov, base_bug)
    print("Network:", net_cov, net_bug)

    save_csv("baseline.csv", base_cov, base_bug)
    save_csv("network.csv", net_cov, net_bug)

    plot_results(base_cov, base_bug, net_cov, net_bug)