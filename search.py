# =============================================================================
# search.py  –  Team Member 2
# Implements search algorithms on the campus graph:
#   1. A* Search        – optimal shortest path using f(n) = g(n) + h(n)
#   2. BFS              – breadth-first (fewest hops), used as comparison
#   3. find_all_routes  – finds up to K distinct routes (Yen-style loopless DFS)
#
# All single-route functions return:
#   (path_as_list_of_names, total_distance_in_metres, nodes_explored_count)
#
# find_all_routes returns:
#   list of dicts: [{"label": "A", "path": [...], "dist": int, "hops": int}, ...]
#   sorted from shortest distance to longest.
# =============================================================================

import heapq   # min-heap for A* priority queue
import math    # for Euclidean distance heuristic
from campus_map import PLACES, WALKWAYS


# ---------------------------------------------------------------------------
# Helper: build an adjacency list from the WALKWAYS list
# { place_name : [(neighbour, distance), ...] }
# ---------------------------------------------------------------------------
def _build_graph():
    graph = {place: [] for place in PLACES}
    for place_a, place_b, dist in WALKWAYS:
        graph[place_a].append((place_b, dist))
        graph[place_b].append((place_a, dist))   # undirected walkways
    return graph


# ---------------------------------------------------------------------------
# Heuristic: straight-line (Euclidean) distance between two places
# ---------------------------------------------------------------------------
def _euclidean(place_a, place_b):
    x1, y1 = PLACES[place_a]
    x2, y2 = PLACES[place_b]
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


# ---------------------------------------------------------------------------
# A* SEARCH
# ---------------------------------------------------------------------------
def astar(start, goal):
    graph = _build_graph()

    start_h = _euclidean(start, goal)
    heap = [(start_h, 0, start, [start])]   # (f, g, node, path)
    visited = {}
    nodes_explored = 0

    while heap:
        f, g, current, path = heapq.heappop(heap)
        nodes_explored += 1

        if current == goal:
            return path, g, nodes_explored

        if current in visited and visited[current] <= g:
            continue
        visited[current] = g

        for neighbour, edge_weight in graph[current]:
            new_g = g + edge_weight
            new_h = _euclidean(neighbour, goal)
            new_f = new_g + new_h
            heapq.heappush(heap, (new_f, new_g, neighbour, path + [neighbour]))

    return [], 0, nodes_explored


# ---------------------------------------------------------------------------
# BFS (Breadth-First Search)
# ---------------------------------------------------------------------------
def bfs(start, goal):
    graph = _build_graph()

    weight = {}
    for place_a, place_b, dist in WALKWAYS:
        weight[(place_a, place_b)] = dist
        weight[(place_b, place_a)] = dist

    queue = [(start, [start])]
    visited = set()
    nodes_explored = 0

    while queue:
        current, path = queue.pop(0)
        nodes_explored += 1

        if current == goal:
            total = sum(weight[(path[i], path[i + 1])]
                        for i in range(len(path) - 1))
            return path, total, nodes_explored

        if current in visited:
            continue
        visited.add(current)

        for neighbour, _ in graph[current]:
            if neighbour not in visited:
                queue.append((neighbour, path + [neighbour]))

    return [], 0, nodes_explored


# ---------------------------------------------------------------------------
# FIND ALL ROUTES  –  Loopless DFS to discover up to `max_routes` distinct paths
#
# Strategy:
#   - DFS with backtracking; never revisit a node already in the current path
#     (guarantees loop-free, simple paths).
#   - Prune early if current accumulated distance already exceeds the best
#     known path × `cutoff_factor` (avoids exploring wildly suboptimal detours).
#   - After collecting all candidates, deduplicate by path signature and sort
#     by distance.
#   - Label the results A, B, C … in distance order.
#
# Returns:
#   list of dicts  [{"label", "path", "dist", "hops"}, ...]
#   An empty list means no path exists.
# ---------------------------------------------------------------------------
def find_all_routes(start, goal, max_routes=5, cutoff_factor=2.5):
    """
    Discover multiple distinct loop-free routes from `start` to `goal`.

    Parameters
    ----------
    start          : canonical place name
    goal           : canonical place name
    max_routes     : maximum number of distinct routes to return
    cutoff_factor  : stop collecting if dist > best_dist * cutoff_factor
                     (keeps results reasonably short)

    Returns
    -------
    list of dicts, sorted by distance ascending:
        [
          {"label": "A", "path": [...], "dist": 320, "hops": 4},
          {"label": "B", "path": [...], "dist": 395, "hops": 3},
          ...
        ]
    """
    if start == goal:
        return [{"label": "A", "path": [start], "dist": 0, "hops": 0}]

    graph = _build_graph()

    # Build weight lookup
    weight = {}
    for place_a, place_b, dist in WALKWAYS:
        weight[(place_a, place_b)] = dist
        weight[(place_b, place_a)] = dist

    found_paths = []   # list of (dist, path)
    best_dist = [float("inf")]

    def dfs(current, path_so_far, visited_set, acc_dist):
        # Prune: already worse than best * cutoff
        if acc_dist > best_dist[0] * cutoff_factor:
            return

        if current == goal:
            if acc_dist <= best_dist[0] * cutoff_factor:
                found_paths.append((acc_dist, list(path_so_far)))
                if acc_dist < best_dist[0]:
                    best_dist[0] = acc_dist
            return

        # Expand neighbours sorted by edge weight (greedy order = better first)
        neighbours = sorted(graph[current], key=lambda x: x[1])
        for neighbour, edge_w in neighbours:
            if neighbour not in visited_set:
                visited_set.add(neighbour)
                path_so_far.append(neighbour)
                dfs(neighbour, path_so_far, visited_set, acc_dist + edge_w)
                path_so_far.pop()
                visited_set.remove(neighbour)

    visited_set = {start}
    dfs(start, [start], visited_set, 0)

    if not found_paths:
        return []

    # Sort by distance, then deduplicate by path content
    found_paths.sort(key=lambda x: x[0])

    seen_paths = set()
    unique = []
    for dist, path in found_paths:
        sig = tuple(path)
        if sig not in seen_paths:
            seen_paths.add(sig)
            unique.append((dist, path))
        if len(unique) >= max_routes:
            break

    # Build labelled result dicts
    labels = "ABCDEFGHIJ"
    result = []
    for i, (dist, path) in enumerate(unique):
        result.append({
            "label": labels[i],
            "path":  path,
            "dist":  dist,
            "hops":  len(path) - 1,
        })

    return result
