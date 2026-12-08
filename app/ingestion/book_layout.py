"""Coordinate corrections for the exact reference edition.

Coordinates are PDF points from the top-left. Only geometry and identifiers
are recorded here. Text, captions, and table values are read from the PDF.
"""

BOOK_SHA256 = "0ad5b52fa4b2788ce6e1d288882eab3b000ba5b307be7e7d0881de3834ab954e"
PAGE_COUNT = 48
PROFILE_VERSION = "1"

# The crop strip starts above the highest graphic element and ends below
# the caption. Full page width keeps rotated axis labels and all panels.
FIGURE_WINDOWS = {
    "1.5.1": (8, 86),
    "2.2.1": (12, 141),
    "2.3.1": (13, 209),
    "3.2.1": (16, 48),
    "3.3.1": (17, 100),
    "3.4.1": (18, 48),
    "4.1.1": (21, 48),
    "5.2.1": (25, 49),
    "5.3.1": (27, 48),
    "5.5.1": (27, 455),
    "6.1.1": (29, 491),
    "7.1.1": (33, 406),
    "7.1.2": (34, 191),
    "7.3.1": (36, 48),
    "8.1.1": (39, 49),
    "8.2.1": (39, 431),
    "9.1.1": (43, 435),
    "9.3.1": (45, 236),
}

# Page, vertical column dividers, and horizontal dividers between data
# rows. Header and outer bounds come from the PDF's three horizontal rules.
TABLE_GRIDS = {
    "1.2.1": (6, (91, 149, 201, 263, 377), (108, 120, 133, 146)),
    "1.3.1": (7, (144, 233, 318), (155, 178, 201)),
    "2.3.1": (13, (163, 243, 323), (623, 633, 643, 653)),
    "3.5.1": (18, (168, 271, 345), (397, 408, 420, 432)),
    "4.4.1": (22, (184, 307), (486, 509, 521, 532, 555)),
    "5.3.1": (25, (206, 291), (595,)),
    "5.3.2": (26, (121, 284), (280, 292, 303, 315)),
    "5.5.1": (28, (140, 211, 294), (141, 176)),
    "6.1.1": (30, (161, 315), (171, 194, 217)),
    "6.2.1": (31, (168, 300), (491, 503, 514, 526, 537)),
    "7.2.1": (35, (164, 309), (338, 350, 361, 373)),
    "7.3.1": (36, (167, 321), (519, 542)),
    "8.2.1": (40, (150, 227), (106, 130, 141, 153)),
    "9.3.1": (46, (155, 255, 347), (224, 247, 270, 293)),
    "A.1.1": (47, (159, 220, 274, 331), (306, 329, 341, 364, 376, 387, 410)),
}

# Visible sentence continuations after margins and floating figures are removed.
CONTINUED_PARAGRAPHS = {6, 26, 30, 33, 34, 35, 44}

# Verified discretionary wraps in prose. Compound hyphens stay intact.
# The original visual lines remain available on each text record.
DISCRETIONARY_WRAPS = {
    "algo-rithm", "com-pact", "combina-tion", "compo-nents",
    "con-tains", "con-tributes", "descrip-tion", "dimension-ality",
    "dis-tances", "discrimina-tive", "eigen-value", "exam-ple", "exam-ples",
    "learn-ing", "neigh-bours", "out-put", "probabili-ties", "reinforce-ment",
    "sym-metric",
}
