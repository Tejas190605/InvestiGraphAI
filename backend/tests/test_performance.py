import time
import networkx as nx
import pytest
from app.core.config import Settings
from app.services.graph_analytics import GraphAnalyticsService


def test_graph_analytics_benchmark_small_medium_large():
    # Small graph: 50 nodes
    g_small = nx.erdos_renyi_graph(50, 0.1, seed=42)
    start_s = time.perf_counter()
    pr_s = nx.pagerank(g_small, alpha=0.85)
    dur_s = (time.perf_counter() - start_s) * 1000

    # Medium graph: 250 nodes
    g_medium = nx.erdos_renyi_graph(250, 0.05, seed=42)
    start_m = time.perf_counter()
    pr_m = nx.pagerank(g_medium, alpha=0.85)
    dur_m = (time.perf_counter() - start_m) * 1000

    # Large graph: 1000 nodes
    g_large = nx.erdos_renyi_graph(1000, 0.01, seed=42)
    start_l = time.perf_counter()
    pr_l = nx.pagerank(g_large, alpha=0.85)
    dur_l = (time.perf_counter() - start_l) * 1000

    assert len(pr_s) == 50
    assert len(pr_m) == 250
    assert len(pr_l) == 1000
    assert dur_s < 2000.0  # Max 2 seconds for local benchmark
    assert dur_m < 5000.0
    assert dur_l < 10000.0
