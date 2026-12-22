"""Table F.4 of the paper (PDF page 72), typed by hand: O*NET leaf GWA element id, the baseline cluster (1 to 9, the
task numbers of Table 5) and the printed exposure (Eloundou et al. beta rubric averaged across DWAs within each leaf
GWA). Element ids matched to the printed names by the implementer (O*NET 27.2 Content Model Reference)."""
# cluster numbers: 1 Information Input, 2 Identifying Objects, 3 Information Processing, 4 Reasoning/Decision,
# 5 Manual Work Activities, 6 Technical Activities, 7 Communicating and Interacting, 8 Coordinating/Developing,
# 9 Administering (Table 5, PDF page 35)
CLUSTERS = {1: "Information Input", 2: "Identifying Objects", 3: "Information Processing", 4: "Reasoning/Decision",
            5: "Manual Work Activities", 6: "Technical Activities", 7: "Communicating and Interacting",
            8: "Coordinating/Developing", 9: "Administering"}
F4 = [  # element id, cluster, printed exposure
    ("4.A.3.a.1", 5, 0.008), ("4.A.3.a.4", 5, 0.013), ("4.A.3.a.2", 5, 0.036), ("4.A.3.b.4", 6, 0.053),
    ("4.A.3.a.3", 5, 0.108), ("4.A.4.b.5", 8, 0.126), ("4.A.4.a.5", 7, 0.132), ("4.A.1.b.2", 2, 0.193),
    ("4.A.4.b.3", 8, 0.226), ("4.A.4.a.4", 7, 0.267), ("4.A.1.a.2", 1, 0.290), ("4.A.1.b.1", 2, 0.335),
    ("4.A.4.b.4", 8, 0.356), ("4.A.4.a.6", 7, 0.360), ("4.A.4.c.3", 9, 0.360), ("4.A.1.b.3", 2, 0.365),
    ("4.A.4.a.2", 7, 0.377), ("4.A.4.a.8", 7, 0.378), ("4.A.4.b.6", 8, 0.389), ("4.A.4.a.7", 7, 0.402),
    ("4.A.4.c.2", 9, 0.406), ("4.A.2.b.5", 4, 0.415), ("4.A.2.b.6", 4, 0.432), ("4.A.2.a.1", 3, 0.457),
    ("4.A.1.a.1", 1, 0.474), ("4.A.2.b.1", 4, 0.483), ("4.A.4.c.1", 9, 0.485), ("4.A.2.a.2", 3, 0.509),
    ("4.A.4.a.3", 7, 0.513), ("4.A.2.a.4", 3, 0.516), ("4.A.2.b.3", 4, 0.516), ("4.A.2.a.3", 3, 0.519),
    ("4.A.4.a.1", 7, 0.551), ("4.A.2.b.2", 4, 0.556), ("4.A.2.b.4", 4, 0.623), ("4.A.3.b.6", 6, 0.797),
    ("4.A.3.b.1", 6, 0.798),
]
# Table 5, column Z_AI (PDF page 35), by cluster
ZAI_PRINTED = {1: 1.657, 2: 1.314, 3: 2.112, 4: 2.140, 5: 1.038, 6: 2.711, 7: 1.544, 8: 1.481, 9: 1.767}
