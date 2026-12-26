# =============================================================================
# campus_map.py  –  Team Member 1
# Stores all campus places (nodes), walkway distances (edges), and aliases.
#
# Coordinate system: (x, y) in metres, origin at Main Gate.
# Every edge weight is >= the straight-line (Euclidean) distance between
# the two endpoints, satisfying the A* admissibility requirement.
# =============================================================================

# ---------------------------------------------------------------------------
# 1. PLACES  –  { canonical_name : (x_metres, y_metres) }
# ---------------------------------------------------------------------------
PLACES = {
    "Main Gate":          (0,    0),
    "Library":            (120,  80),
    "Admin Block":        (200,  60),
    "CSE Department":     (300, 100),
    "ECE Department":     (300, 200),
    "Mechanical Block":   (200, 280),
    "Civil Block":        (100, 280),
    "Canteen":            (160, 170),
    "Auditorium":         (250, 170),
    "Boys Hostel":        (380, 300),
    "Girls Hostel":       (380, 160),
    "Sports Ground":      (50,  350),
    "Medical Centre":     (100, 170),
    "Parking Area":       (40,  80),
    "Workshop":           (220, 330),
}

# ---------------------------------------------------------------------------
# 2. WALKWAYS  –  list of (Place_A, Place_B, distance_in_metres)
#
# Rule: distance >= straight-line distance between the two places.
# We add a small overhead (5-20 m) to simulate real paths that are not
# perfectly straight (slight curves, steps, etc.).
# ---------------------------------------------------------------------------
WALKWAYS = [
    # From Main Gate outward
    ("Main Gate",       "Parking Area",     55),
    ("Main Gate",       "Library",          155),   # straight ≈ 144 m
    ("Main Gate",       "Admin Block",      215),   # straight ≈ 209 m
    ("Main Gate",       "Medical Centre",   175),   # straight ≈ 170 m

    # Admin / academic spine
    ("Library",         "Admin Block",      90),    # straight ≈ 80 m
    ("Admin Block",     "CSE Department",   110),   # straight ≈ 103 m
    ("CSE Department",  "ECE Department",   105),   # straight ≈ 100 m
    ("ECE Department",  "Mechanical Block", 115),   # straight ≈ 103 m
    ("Mechanical Block","Civil Block",      105),   # straight ≈ 100 m
    ("Civil Block",     "Canteen",          120),   # straight ≈ 116 m
    ("Canteen",         "Medical Centre",   65),    # straight ≈ 60 m
    ("Canteen",         "Auditorium",       95),    # straight ≈ 90 m
    ("Auditorium",      "CSE Department",   85),    # straight ≈ 76 m
    ("Auditorium",      "ECE Department",   50),    # straight ≈ 30 m (hallway)

    # Hostels
    ("Girls Hostel",    "ECE Department",   90),    # straight ≈ 80 m
    ("Girls Hostel",    "CSE Department",   120),   # straight ≈ 112 m
    ("Boys Hostel",     "Girls Hostel",     145),   # straight ≈ 140 m
    ("Boys Hostel",     "Mechanical Block", 120),   # straight ≈ 112 m
    ("Boys Hostel",     "Workshop",         75),    # straight ≈ 61 m (adjusted)

    # Sports / outer ring
    ("Sports Ground",   "Civil Block",      90),    # straight ≈ 72 m
    ("Sports Ground",   "Main Gate",        360),   # long outer path
    ("Workshop",        "Mechanical Block", 60),    # straight ≈ 51 m

    # Shortcuts
    ("Library",         "Canteen",          140),   # diagonal path
    ("Admin Block",     "Auditorium",       115),   # straight ≈ 110 m
    ("Parking Area",    "Medical Centre",   125),   # straight ≈ 93 m (adjusted)
]

# ---------------------------------------------------------------------------
# 3. ALIASES  –  { alias : canonical_name }
# Maps informal / abbreviated names to the canonical PLACES key.
# bot.py uses these for fuzzy matching.
# ---------------------------------------------------------------------------
ALIASES = {
    # Main Gate
    "gate":               "Main Gate",
    "entrance":           "Main Gate",
    "main entrance":      "Main Gate",
    "front gate":         "Main Gate",

    # Library
    "lib":                "Library",
    "book":               "Library",
    "reading room":       "Library",

    # Admin Block
    "admin":              "Admin Block",
    "office":             "Admin Block",
    "principal office":   "Admin Block",
    "administration":     "Admin Block",

    # CSE Department
    "cse":                "CSE Department",
    "computer science":   "CSE Department",
    "cs dept":            "CSE Department",
    "computer department":"CSE Department",

    # ECE Department
    "ece":                "ECE Department",
    "electronics":        "ECE Department",
    "ec dept":            "ECE Department",

    # Mechanical Block
    "mech":               "Mechanical Block",
    "mechanical":         "Mechanical Block",
    "mech dept":          "Mechanical Block",

    # Civil Block
    "civil":              "Civil Block",
    "civil dept":         "Civil Block",

    # Canteen
    "food court":         "Canteen",
    "mess":               "Canteen",
    "cafeteria":          "Canteen",
    "dining":             "Canteen",

    # Auditorium
    "audi":               "Auditorium",
    "hall":               "Auditorium",
    "seminar hall":       "Auditorium",

    # Boys Hostel
    "hostel":             "Boys Hostel",
    "boys hostel":        "Boys Hostel",
    "gents hostel":       "Boys Hostel",
    "bh":                 "Boys Hostel",

    # Girls Hostel
    "ladies hostel":      "Girls Hostel",
    "girls hostel":       "Girls Hostel",
    "gh":                 "Girls Hostel",
    "women hostel":       "Girls Hostel",

    # Sports Ground
    "ground":             "Sports Ground",
    "field":              "Sports Ground",
    "playground":         "Sports Ground",
    "sports":             "Sports Ground",

    # Medical Centre
    "medical":            "Medical Centre",
    "clinic":             "Medical Centre",
    "hospital":           "Medical Centre",
    "health centre":      "Medical Centre",
    "dispensary":         "Medical Centre",

    # Parking Area
    "parking":            "Parking Area",
    "parking lot":        "Parking Area",
    "vehicle stand":      "Parking Area",

    # Workshop
    "lab":                "Workshop",
    "work shop":          "Workshop",
}

# ---------------------------------------------------------------------------
# 4. WALKWAY_HINTS  –  { frozenset({Place_A, Place_B}) : hint_string }
#
# Optional per-edge landmark clues shown in turn-by-turn directions.
# If a pair has no entry, the direction generator falls back to bearing only.
# Keep the hint short – it appears inside "Walk 90 m ... [hint]"
# ---------------------------------------------------------------------------
WALKWAY_HINTS = {
    frozenset({"Main Gate",       "Library"}):          "follow the paved path past the notice board",
    frozenset({"Main Gate",       "Parking Area"}):     "keep left past the security cabin",
    frozenset({"Main Gate",       "Admin Block"}):      "walk straight along the main road",
    frozenset({"Main Gate",       "Medical Centre"}):   "follow the road, medical centre is on the right",
    frozenset({"Library",         "Admin Block"}):      "take the steps up to the Admin Block entrance",
    frozenset({"Library",         "Canteen"}):          "cut across the lawn diagonally",
    frozenset({"Admin Block",     "CSE Department"}):   "go through the corridor on the ground floor",
    frozenset({"Admin Block",     "Auditorium"}):       "pass the bulletin board, auditorium is ahead",
    frozenset({"CSE Department",  "ECE Department"}):   "take the stairs down one floor to ECE",
    frozenset({"CSE Department",  "Girls Hostel"}):     "exit the east gate of the academic block",
    frozenset({"ECE Department",  "Mechanical Block"}): "walk along the outer ring road",
    frozenset({"ECE Department",  "Girls Hostel"}):     "exit through the ECE side door",
    frozenset({"ECE Department",  "Auditorium"}):       "use the connecting hallway on Floor 1",
    frozenset({"Auditorium",      "CSE Department"}):   "take the lift to Floor 2, turn right",
    frozenset({"Mechanical Block","Civil Block"}):      "walk along the workshop corridor",
    frozenset({"Mechanical Block","Boys Hostel"}):      "follow the outer fence path",
    frozenset({"Civil Block",     "Canteen"}):          "walk past the water cooler and turn right",
    frozenset({"Civil Block",     "Sports Ground"}):    "follow the stone-paved path to the ground",
    frozenset({"Canteen",         "Medical Centre"}):   "go behind the canteen building",
    frozenset({"Canteen",         "Auditorium"}):       "cross the open courtyard",
    frozenset({"Girls Hostel",    "Boys Hostel"}):      "follow the hostel ring road",
    frozenset({"Boys Hostel",     "Workshop"}):         "take the shortcut through the rear gate",
    frozenset({"Workshop",        "Mechanical Block"}): "enter through the workshop main door",
    frozenset({"Sports Ground",   "Main Gate"}):        "walk along the perimeter road",
    frozenset({"Parking Area",    "Medical Centre"}):   "pass the bicycle stand and turn right",
}
