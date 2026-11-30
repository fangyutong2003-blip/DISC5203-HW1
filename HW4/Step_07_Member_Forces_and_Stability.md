# Step 07 - Member forces, gravity and stability interpretation

All demands below are read from each building results.json. CQC component peaks are nonconcurrent magnitudes. No reinforcement capacity, ULS combination or code acceptance is claimed. Gravity loads and prescribed seismic mass intentionally have different accounting conventions.

| Building | Representative perimeter column | Gravity N (kN) | CQC earthquake N (kN) | G+Q minus N (kN) | G+Q plus N (kN) | Largest individual wall-base My peak (kN m) |
|---|---|---:|---:|---:|---:|---:|
| Plan3 | C5 | 221.666 | 92.661 | 129.005 | 314.327 | 424.258 (T4) |
| Eccentric_Core_Demonstrator | C01 | 1663.416 | 81.927 | 1581.490 | 1745.343 | 5197.116 (W3) |
| NIST_Conditional | NC01 | 2790.029 | 34.649 | 2755.380 | 2824.678 | 11618.596 (NW02) |

## Stability screen

For each storey the script forms P (known G+Q above), q times the maximum corner drift ratio, and the CQC storey shear. Their ratio is a sensitivity screen, not a simultaneous EN1998 stability coefficient: the ingredients are separate peak envelopes and the retained G+Q is not a certified seismic combination. A small value supports further first-order review but does not validate missing foundation, section or hazard data. A full geometric-stiffness rerun would settle the second-order contribution.

| Building | Maximum indicative theta |
|---|---:|
| Plan3 | 0.025964 |
| Eccentric_Core_Demonstrator | 0.025634 |
| NIST_Conditional | 0.024602 |

C5 is the Plan3 upper-right perimeter column adjacent to the P5/P13 edge. The first listed perimeter column is used for each comparative rectangular plan. The full schedules remain in results.json. Compression is positive for the reported gravity base-end axial force. G+Q +/- earthquake is an explanatory unfactored envelope, not a prescribed design load combination.
