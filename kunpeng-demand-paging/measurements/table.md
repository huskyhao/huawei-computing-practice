| MiB | policy | map ms | prepare ms | zero read ms | first write ms | second write ms | measured work to first write ms | paired lazy work speedup |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | lazy | 0.010 | 0.001 | 1.756 | 5.297 | 0.918 | 7.099 | 1.000 |
| 8 | populate_write | 0.010 | 2.708 | 1.051 | 0.906 | 0.940 | 4.682 | 1.513 |
| 8 | page_touch | 0.010 | 3.123 | 1.062 | 0.904 | 0.940 | 5.121 | 1.378 |
| 128 | lazy | 0.010 | 0.001 | 28.070 | 93.524 | 19.211 | 121.643 | 1.000 |
| 128 | populate_write | 0.010 | 52.153 | 20.173 | 19.126 | 19.282 | 91.509 | 1.327 |
| 128 | page_touch | 0.011 | 58.719 | 20.136 | 19.105 | 19.256 | 98.034 | 1.240 |

| MiB | policy | prepare / zero-read / first-write / second-write minor faults p50 | RSS after prepare / read / write KiB |
| ---: | --- | --- | --- |
| 8 | lazy | 0 / 2048 / 2048 / 0 | 0 / 0 / 8192 |
| 8 | populate_write | 2048 / 0 / 0 / 0 | 8192 / 8192 / 8192 |
| 8 | page_touch | 2048 / 0 / 0 / 0 | 8192 / 8192 / 8192 |
| 128 | lazy | 0 / 32768 / 32768 / 0 | 0 / 0 / 131072 |
| 128 | populate_write | 32768 / 0 / 0 / 0 | 131072 / 131072 / 131072 |
| 128 | page_touch | 32768 / 0 / 0 / 0 | 131072 / 131072 / 131072 |
