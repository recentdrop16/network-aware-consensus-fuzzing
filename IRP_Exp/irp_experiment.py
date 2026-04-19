import random
import time
import matplotlib.pyplot as plt

# -----------------------------
# CONFIG
# -----------------------------
NUM_NODES = 5
NUM_ITERATIONS = 5000

PACKET_LOSS_PROB = 0.1
LATENCY_RANGE = (0.01, 0.2)

ENABLE_NETWORK_CONDITIONS = True  # toggle for your experiment

# -----------------------------
# CONSENSUS STATES (SIMPLIFIED)
# -----------------------------
STATES = ["INIT", "PREPREPARE", "PREPARE", "COMMIT", "DONE"]

TRANSITIONS = {
    "INIT": ["PREPREPARE"],
    "PREPREPARE": ["PREPARE"],
    "PREPARE": ["COMMIT"],
    "COMMIT": ["DONE"],
    "DONE": []
}

# -----------------------------
# NODE CLASS
# -----------------------------
class Node:
    def __init__(self, node_id):
        self.node_id = node_id
        self.state = "INIT"
        self.history = []

    def receive_message(self, msg):
        if msg["type"] in TRANSITIONS[self.state]:
            self.state = msg["type"]
            self.history.append(self.state)

# -----------------------------
# FUZZER
# -----------------------------
class Fuzzer:
    def __init__(self, nodes, use_network=False):
        self.nodes = nodes
        self.use_network = use_network
        self.coverage = set()
        self.bugs_found = 0

    def simulate_network(self):
        if not self.use_network:
            return True

        # packet loss
        if random.random() < PACKET_LOSS_PROB:
            return False

        # latency
        delay = random.uniform(*LATENCY_RANGE)
        time.sleep(delay)

        return True

    def generate_message(self, node):
        possible = TRANSITIONS[node.state]

        if not possible:
            return None

        # state-aware choice
        next_state = random.choice(possible)

        return {
            "from": "fuzzer",
            "to": node.node_id,
            "type": next_state
        }

    def inject_fault(self, node):
        # simulate a bug condition (invalid transition or timing issue)
        if node.state == "PREPARE":
            # random failure chance increases with network conditions
            prob = 0.02 if not self.use_network else 0.08
            if random.random() < prob:
                return True
        return False

    def run(self, iterations):
        for _ in range(iterations):
            node = random.choice(self.nodes)

            msg = self.generate_message(node)
            if msg is None:
                continue

            if not self.simulate_network():
                continue

            # coverage tracking
            self.coverage.add((node.state, msg["type"]))

            # send message
            node.receive_message(msg)

            # bug detection
            if self.inject_fault(node):
                self.bugs_found += 1

        return len(self.coverage), self.bugs_found


# -----------------------------
# RUN EXPERIMENT
# -----------------------------
def run_experiment():
    # baseline (no network)
    nodes_baseline = [Node(i) for i in range(NUM_NODES)]
    fuzzer_baseline = Fuzzer(nodes_baseline, use_network=False)

    coverage_base, bugs_base = fuzzer_baseline.run(NUM_ITERATIONS)

    # extended (with network)
    nodes_network = [Node(i) for i in range(NUM_NODES)]
    fuzzer_network = Fuzzer(nodes_network, use_network=True)

    coverage_net, bugs_net = fuzzer_network.run(NUM_ITERATIONS)

    print("\n===== RESULTS =====")
    print("Baseline (LOKI-style):")
    print(f"Coverage: {coverage_base}")
    print(f"Bugs Found: {bugs_base}")

    print("\nWith Network Conditions (Your IRP Idea):")
    print(f"Coverage: {coverage_net}")
    print(f"Bugs Found: {bugs_net}")

    return coverage_base, bugs_base, coverage_net, bugs_net


# -----------------------------
# VISUALIZATION
# -----------------------------
def plot_results(base_cov, base_bug, net_cov, net_bug):
    labels = ["Coverage", "Bugs Found"]
    baseline = [base_cov, base_bug]
    network = [net_cov, net_bug]

    x = range(len(labels))

    plt.figure()
    plt.bar(x, baseline, width=0.4, label="Baseline (LOKI)", align='center')
    plt.bar([i + 0.4 for i in x], network, width=0.4, label="With Network Conditions")

    plt.xticks([i + 0.2 for i in x], labels)
    plt.title("IRP Experiment Results")
    plt.legend()
    plt.show()


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    base_cov, base_bug, net_cov, net_bug = run_experiment()
    plot_results(base_cov, base_bug, net_cov, net_bug)