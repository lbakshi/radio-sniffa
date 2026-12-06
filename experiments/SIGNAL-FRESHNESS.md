# How often do signals refresh on the actual Seeed?

A 25-second sample of the existing passive scanner produced 124 consecutive host windows over 24.6 seconds, at a 0.2000-second median interval. The receiver remained in place, but the environment and individual emitters were not controlled. Only aggregate statistics were saved; identifiers and individual readings were kept in process memory and discarded.

Among identifiers observed at least eight times during the sample:

| Statistic, median across eligible identifiers | BLE (26 identifiers) | Wi-Fi (20 identifiers) |
| --- | ---: | ---: |
| Fraction of windows with an observation | 26.6% | 6.9% |
| Probability of being observed in the next window, conditional on being observed now | 31.9% | 0% |
| Median gap between observations, approximate | 0.4 s | 2.7 s |
| Absolute RSSI change for consecutive observations | 1 dB | No eligible consecutive observations |

The eight-observation inclusion rule excludes rarer signals, so these are not representative of all nearby transmitters. The inter-observation statistic is a median of per-identifier medians, approximated from 0.2-second windows. Identifiers may rotate or refer to the same physical device. Wi-Fi scan results arrive asynchronously and can describe an earlier scan, so the timestamp is delivery time rather than a verified fresh observation at that instant. The measured conditional BLE presence does not by itself describe longer-range correlation or a causal model.

Several synthetic experiments assumed each of 12 channels was available independently in 75% of windows. This sample does not justify that assumption; in particular, treating Wi-Fi readings as fresh at every 0.2-second decision would be misleading. It also cannot establish spatial navigation or identify the phone.

Reproduce with [measure_signal_freshness.py](measure_signal_freshness.py) while the local monitor is running; the saved aggregate is [signal-freshness.json](signal-freshness.json).
