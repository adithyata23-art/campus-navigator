# =============================================================================
# bot.py  –  Team Member 3
# The "brain" of the chatbot.  No external APIs – pure Python standard library.
#
# Responsibilities:
#   1. Parse user messages (regex + difflib fuzzy matching)
#   2. Resolve aliases and spelling mistakes to canonical place names
#   3. Manage conversation state (pending places, route selection)
#   4. Handle intents: greeting, places list, route query, compare, bye
#   5. Present ALL possible routes (A, B, C…), suggest the best one
#   6. When user confirms, give full turn-by-turn directions
#   7. respond_image() – identify starting place from an uploaded image filename
# =============================================================================

import re
import difflib
import math

from campus_map import PLACES, ALIASES, WALKWAY_HINTS
from search    import astar, bfs, find_all_routes

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
WALKING_SPEED_MPS = 1.4          # average human walking speed ≈ 1.4 m/s
FUZZY_CUTOFF      = 0.55         # minimum similarity score (0-1) for a match


# ---------------------------------------------------------------------------
# Conversation State
# ---------------------------------------------------------------------------
# _pending  : remembers partial start/goal across turns
# _routes   : last presented multi-route list (waiting for confirmation)
# _suggested: index of the recommended route in _routes
# ---------------------------------------------------------------------------
_pending = {
    "start": None,
    "goal":  None,
}

_routes    = []     # list of route dicts from find_all_routes()
_suggested = 0      # index of the best/suggested route


# ---------------------------------------------------------------------------
# Helper: build a flat list of all recognisable names
# ---------------------------------------------------------------------------
def _all_names():
    names = list(PLACES.keys())
    names += list(ALIASES.keys())
    return names


# ---------------------------------------------------------------------------
# Helper: resolve ANY name string → canonical PLACES key (or None)
# ---------------------------------------------------------------------------
def _resolve(text, fuzzy=True):
    t = text.strip().lower()

    if t in ALIASES:
        return ALIASES[t]

    for name in PLACES:
        if name.lower() == t:
            return name

    if not fuzzy:
        return None

    if len(t) < 4:
        return None

    all_names_lower = {n.lower(): n for n in _all_names()}
    matches = difflib.get_close_matches(
        t, all_names_lower.keys(), n=1, cutoff=FUZZY_CUTOFF
    )
    if matches:
        matched_key = all_names_lower[matches[0]]
        if matched_key in ALIASES:
            return ALIASES[matched_key]
        return matched_key

    return None


# ---------------------------------------------------------------------------
# Helper: scan the user's raw message and extract up to two place names
# ---------------------------------------------------------------------------
def _extract_places(message):
    filler = r"""
        \b(take\s+me\s+to|how\s+(do\s+i|to)\s+(get|go|reach)\s+to|
        navigate\s+to|find\s+|show\s+(me\s+)?|path\s+(from|to)|
        route\s+(from|to)|way\s+(from|to)|from|to|and|the|a|an)\b
    """
    cleaned = re.sub(filler, " ", message, flags=re.IGNORECASE | re.VERBOSE)
    words   = cleaned.split()

    found = []

    i = 0
    while i < len(words) and len(found) < 2:
        hit_window = 0
        resolved   = None
        for window in (4, 3, 2, 1):
            if i + window > len(words):
                continue
            candidate = " ".join(words[i: i + window]).strip()
            if not candidate:
                continue
            r = _resolve(candidate, fuzzy=(window == 1))
            if r and r not in found:
                resolved   = r
                hit_window = window
                break
        if resolved:
            found.append(resolved)
            i += hit_window
        else:
            i += 1

    return found


# ---------------------------------------------------------------------------
# Helper: bearing angle in degrees (compass)
# ---------------------------------------------------------------------------
def _bearing(from_place, to_place):
    x1, y1 = PLACES[from_place]
    x2, y2 = PLACES[to_place]
    dx, dy = x2 - x1, y2 - y1
    angle = math.degrees(math.atan2(dx, -dy))
    return angle % 360


def _bearing_to_compass(deg):
    dirs = ["North", "North-East", "East", "South-East",
            "South", "South-West", "West", "North-West"]
    idx = round(deg / 45) % 8
    return dirs[idx]


def _turn_word(prev_bearing, next_bearing):
    diff = (next_bearing - prev_bearing + 180) % 360 - 180
    if diff < -135 or diff > 135:
        return "turn around (U-turn)"
    elif diff < -45:
        return "turn left"
    elif diff > 45:
        return "turn right"
    elif -45 <= diff <= -15:
        return "bear left"
    elif 15 <= diff <= 45:
        return "bear right"
    else:
        return "continue straight"


# ---------------------------------------------------------------------------
# Helper: build step-by-step direction instructions for a path
# ---------------------------------------------------------------------------
def _build_directions(path):
    if len(path) < 2:
        return []

    from campus_map import WALKWAYS
    dist_lookup = {}
    for a, b, d in WALKWAYS:
        dist_lookup[(a, b)] = d
        dist_lookup[(b, a)] = d

    steps = []
    prev_bearing = None

    for i in range(len(path) - 1):
        current   = path[i]
        nxt       = path[i + 1]
        edge_dist = dist_lookup.get((current, nxt), 0)
        bearing   = _bearing(current, nxt)
        compass   = _bearing_to_compass(bearing)
        hint      = WALKWAY_HINTS.get(frozenset({current, nxt}), "")

        if prev_bearing is None:
            action = f"Head {compass}"
        else:
            turn   = _turn_word(prev_bearing, bearing)
            action = f"At {current}, {turn} heading {compass}"

        line = f"  {i + 1}. {action}  →  {nxt}  ({edge_dist} m)"
        if hint:
            line += f"\n       💡 {hint}"
        steps.append(line)
        prev_bearing = bearing

    return steps


# ---------------------------------------------------------------------------
# Helper: pick the "best" route index from a list of route dicts
#
# Scoring: shortest distance is primary, fewest hops is tiebreaker.
# Route A (index 0) is already the shortest because find_all_routes sorts
# by distance.  We just return 0 unless there's a hop-count tie to resolve.
# ---------------------------------------------------------------------------
def _best_route_index(routes):
    if not routes:
        return 0
    # Routes are pre-sorted by distance; Route A is always the shortest.
    return 0


# ---------------------------------------------------------------------------
# Helper: format the multi-route overview card
# ---------------------------------------------------------------------------
def _format_all_routes(start, goal, routes):
    best_idx = _best_route_index(routes)
    best     = routes[best_idx]

    lines = [
        f"🗺  Routes from  {start}  →  {goal}\n",
        "━" * 55,
    ]

    for r in routes:
        mins  = r["dist"] / (WALKING_SPEED_MPS * 60)
        stops = " → ".join(r["path"])
        tag   = "  ⭐ BEST" if r["label"] == best["label"] else ""
        lines.append(
            f"\n  Route {r['label']}{tag}\n"
            f"  {'─' * 50}\n"
            f"  📍 Path  : {stops}\n"
            f"  📏 Dist  : {r['dist']} m   (~{mins:.1f} min)\n"
            f"  🔢 Hops  : {r['hops']} stops"
        )

    lines += [
        "\n" + "━" * 55,
        f"\n💡 Suggested  →  Route {best['label']}",
        f"   Shortest distance ({best['dist']} m) with {best['hops']} stops.",
        f"\n👉 Say  \"go with Route {best['label']}\"  or  \"yes\"  to get",
        f"   turn-by-turn directions.",
        f"   Or pick any route:  \"Route A\" / \"Route B\" / …",
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helper: format full turn-by-turn reply for a chosen route
# ---------------------------------------------------------------------------
def _format_chosen_route(route):
    path       = route["path"]
    dist       = route["dist"]
    label      = route["label"]
    mins       = dist / (WALKING_SPEED_MPS * 60)
    overview   = " → ".join(path)
    directions = _build_directions(path)
    dir_block  = "\n".join(directions)

    return (
        f"✅  Route {label}  –  Turn-by-turn directions\n"
        f"{'━' * 55}\n"
        f"🗺  Overview : {overview}\n\n"
        f"📋  Steps:\n"
        f"{dir_block}\n\n"
        f"  🏁  You have arrived at  {path[-1]}\n\n"
        f"📏  Total distance : {dist} m\n"
        f"⏱  Walking time   : ~{mins:.1f} min\n"
        f"🔢  Stops          : {route['hops']}"
    )


# ---------------------------------------------------------------------------
# Helper: format a single route reply (legacy, used for compare)
# ---------------------------------------------------------------------------
def _format_route(start, goal, algorithm_label="A*"):
    if algorithm_label == "A*":
        path, dist, nodes = astar(start, goal)
    else:
        path, dist, nodes = bfs(start, goal)

    if not path:
        return f"Sorry, I couldn't find a path from {start} to {goal}."

    minutes    = dist / (WALKING_SPEED_MPS * 60)
    overview   = " → ".join(path)
    directions = _build_directions(path)
    dir_block  = "\n".join(directions)

    return (
        f"🗺  Route ({algorithm_label}):\n"
        f"   {overview}\n\n"
        f"📋  Turn-by-turn directions:\n"
        f"{dir_block}\n\n"
        f"  ✅  You have arrived at  {goal}\n\n"
        f"📏  Total distance : {dist} m\n"
        f"⏱  Walking time   : ~{minutes:.1f} min\n"
        f"🔍  Nodes explored : {nodes}"
    )


# ---------------------------------------------------------------------------
# Main entry point: respond(user_message) → reply_string
# ---------------------------------------------------------------------------
def respond(user_message):
    global _pending, _routes, _suggested
    msg = user_message.strip()
    low = msg.lower()

    # ------------------------------------------------------------------
    # Intent 1: Greeting
    # ------------------------------------------------------------------
    greetings = {"hello", "hi", "hey", "good morning", "good afternoon",
                 "good evening", "howdy", "namaste"}
    if low in greetings or re.match(r"^(hi|hello|hey)\b", low):
        return (
            "👋 Hello! I'm the Campus Navigation Bot.\n\n"
            "I can help you with:\n"
            "  • All routes between two places  (e.g. 'library to hostel')\n"
            "  • List all places                (type 'places')\n"
            "  • Compare A* vs BFS              (type 'compare')\n"
            "  • Exit                           (type 'bye')\n\n"
            "Where would you like to go?"
        )

    # ------------------------------------------------------------------
    # Intent 2: List all places
    # ------------------------------------------------------------------
    if re.search(r"\b(places|locations|buildings|where|list)\b", low):
        place_list = "\n".join(f"  • {p}" for p in sorted(PLACES.keys()))
        return f"📍 Places on campus:\n{place_list}"

    # ------------------------------------------------------------------
    # Intent 3: Goodbye
    # ------------------------------------------------------------------
    if re.search(r"\b(bye|goodbye|exit|quit|see\s+you|thanks?)\b", low):
        _pending["start"] = _pending["goal"] = None
        _routes = []
        return "👋 Goodbye! Have a safe walk on campus. 😊"

    # ------------------------------------------------------------------
    # Intent 4: User is confirming / selecting a route
    # ------------------------------------------------------------------
    if _routes:
        # "yes" / "ok" / "sure" / "go" → use the suggested route
        yes_patterns = r"^(yes|yeah|yep|ok|okay|sure|go|proceed|confirm|yup|affirmative)[\s.!]*$"
        if re.match(yes_patterns, low):
            chosen = _routes[_suggested]
            _routes = []
            return _format_chosen_route(chosen)

        # "Route A" / "go with B" / "take route C"
        route_pick = re.search(r"\b(?:route\s+)?([a-eA-E])\b", low)
        if route_pick:
            letter = route_pick.group(1).upper()
            match  = next((r for r in _routes if r["label"] == letter), None)
            if match:
                _routes = []
                return _format_chosen_route(match)

        # "no" → cancel
        if re.match(r"^(no|nope|cancel|never mind|nah)[\s.!]*$", low):
            _routes = []
            return "🚫 Route selection cancelled. Ask me again whenever you're ready!"

    # ------------------------------------------------------------------
    # Intent 5: Compare A* vs BFS
    # ------------------------------------------------------------------
    if re.search(r"\bcompare\b", low):
        places = _extract_places(msg)
        start  = places[0] if len(places) >= 1 else _pending.get("start")
        goal   = places[1] if len(places) >= 2 else _pending.get("goal")

        if not start:
            _pending["goal"] = goal
            return "🔍 Compare which route? Please tell me the start place."
        if not goal:
            _pending["start"] = start
            return f"🔍 Compare route from {start} to where?"

        a_path,  a_dist,  a_nodes = astar(start, goal)
        b_path,  b_dist,  b_nodes = bfs(start, goal)

        a_steps = " → ".join(a_path) if a_path else "No path found"
        b_steps = " → ".join(b_path) if b_path else "No path found"
        a_min   = a_dist / (WALKING_SPEED_MPS * 60) if a_path else 0
        b_min   = b_dist / (WALKING_SPEED_MPS * 60) if b_path else 0

        reply = (
            f"⚖  Comparing  {start}  →  {goal}\n"
            f"\n━━━ A* (heuristic search) ━━━\n"
            f"  Path  : {a_steps}\n"
            f"  Dist  : {a_dist} m   (~{a_min:.1f} min)\n"
            f"  Nodes : {a_nodes} explored\n"
            f"\n━━━ BFS (blind search) ━━━━━\n"
            f"  Path  : {b_steps}\n"
            f"  Dist  : {b_dist} m   (~{b_min:.1f} min)\n"
            f"  Nodes : {b_nodes} explored\n"
            f"\n💡 A* explored {b_nodes - a_nodes} fewer node(s)."
        )
        _pending["start"] = _pending["goal"] = None
        return reply

    # ------------------------------------------------------------------
    # Intent 6: Route query  (default)
    # ------------------------------------------------------------------
    places = _extract_places(msg)

    # Merge with pending state
    if len(places) >= 1 and _pending["start"] and not _pending["goal"]:
        start = _pending["start"]
        goal  = places[0]
        _pending["start"] = _pending["goal"] = None
    elif len(places) >= 1 and _pending["goal"] and not _pending["start"]:
        start = places[0]
        goal  = _pending["goal"]
        _pending["start"] = _pending["goal"] = None
    elif len(places) >= 2:
        start, goal = places[0], places[1]
        _pending["start"] = _pending["goal"] = None
    elif len(places) == 1:
        _pending["start"] = places[0]
        return (
            f"📍 Got it – starting from  {places[0]}.\n"
            f"Where would you like to go?"
        )
    else:
        return (
            "🤔 I didn't recognise any campus place in your message.\n"
            "Type 'places' to see all locations, or try something like:\n"
            "  'library to canteen'  or  'main gate to hostel'"
        )

    # Find all routes and present them
    routes = find_all_routes(start, goal, max_routes=5)

    if not routes:
        return f"❌ Sorry, I couldn't find any path from {start} to {goal}."

    if len(routes) == 1:
        # Only one path exists – skip the menu, give directions directly
        _routes = []
        return _format_chosen_route(routes[0])

    # Store for confirmation
    _routes    = routes
    _suggested = _best_route_index(routes)
    return _format_all_routes(start, goal, routes)


# ---------------------------------------------------------------------------
# Image-based start detection
# ---------------------------------------------------------------------------
# respond_image(filepath) is called by app.py when the user uploads a photo.
#
# Strategy (no external API needed):
#   1. Extract the filename (without path / extension).
#   2. Try to resolve it as a place name using the same _resolve() pipeline
#      (exact alias → exact canonical → fuzzy match).
#   3. If a place is found → set it as the pending start and ask for the goal.
#   4. If nothing is found → list all campus places and ask the user to type
#      their current location.
# ---------------------------------------------------------------------------
def respond_image(filepath):
    """
    Called when the user uploads an image of their current location.

    Parameters
    ----------
    filepath : str  –  full path to the uploaded image file

    Returns
    -------
    reply : str  –  bot message to show in chat
    """
    global _pending

    import os
    # Strip directory and extension; replace separators with spaces
    raw = os.path.splitext(os.path.basename(filepath))[0]
    # Normalise underscores/hyphens → spaces
    raw = raw.replace("_", " ").replace("-", " ").strip()

    place = _resolve(raw, fuzzy=True)

    if place:
        _pending["start"] = place
        _pending["goal"]  = None
        return (
            f"📷 Got it! I can see you're at  {place}.\n\n"
            f"Where would you like to go from here?\n"
            f"(Type the destination name or use 'places' to see all options.)"
        )

    # Could not identify – fall back gracefully
    place_list = "\n".join(f"  • {p}" for p in sorted(PLACES.keys()))
    return (
        f"📷 I received your photo, but I couldn't identify the location\n"
        f"   from the filename  \"{raw}\".\n\n"
        f"Please type your current location from the list below:\n"
        f"{place_list}"
    )
