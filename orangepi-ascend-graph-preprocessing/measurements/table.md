| path | input bytes | prepare p50 us | copy p50 us | execute p50 us | output p50 us | complete p50 / p95 us | paired CPU speedup |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| cpu_normalize | 8192 | 20.854 | 9.459 | 66.355 | 11.146 | 107.450 / 120.752 | 1.000 |
| graph_u8 | 2048 | 2.104 | 6.875 | 63.126 | 11.458 | 83.303 / 89.814 | 1.329 |
| prepacked_f32 | 8192 | 0.750 | 9.354 | 62.626 | 11.708 | 83.595 / 91.231 | 1.318 |
