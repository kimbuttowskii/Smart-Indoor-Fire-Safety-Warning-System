# Lab evidence and limits

[Back to README](../README.md)

These observations come from the Group 3 lab session on 31 December 2026 MYT. They describe the original deployment. The public package was checked offline separately.

| Scenario | Observed result |
| --- | --- |
| Unknown device | Synthetic unknown01 produced a high-severity alert. |
| Publishing burst | The 21st message in 60 seconds crossed the threshold of 20. |
| Implausible temperature | 99.9 °C exceeded the configured upper bound of 60 °C. |
| Statistical outlier | 45 °C triggered a statistical alert. The baseline remained at 34 samples. Training itself produced six alerts in that session. |
| MQTT ACL event | A simulated denial triggered the monitoring rule. Broker rejection was not exercised by that injection. |
| SSH correlation | Six simulated failures produced one additional correlated alert at the fifth failure within 60 seconds. |
| Gas warning | Synthetic ADC 2500 was counted as a safety warning and excluded from baseline learning. |
| Stale and recovery | The dashboard showed stale readings after publishing stopped and fresh data after publishing resumed. |
| ST10 and ST11 | ADC 4096 and inconsistent actuator flags produced separate invalid-telemetry alerts. |
| ST12 | The live log sample contained 179 physical records and zero identified demonstration records. Latest Mobius content was physical. |
| ST13 | Dashboard read returned 200/2000. Dashboard creation returned 403/4103. Bridge creation returned 201/2001. The direct denial was absent from the 100 recent Node-RED events checked. |
| Certificate checks | Client verification with the CRL passed. Broker hostname and IP checks passed. The listed revoked serial differed from the device serial. No live revoked-client rejection was demonstrated. |

## Interpreting the results

- The five-minute USB-only run recorded 597 valid frames, zero rejected frames and zero serial timeouts. A previous publishing run timed out after sequence 401. A later run reached 2004 before stopping. The intermittent timeout's cause remains unresolved.
- Two live TLS alerts contained unexpected EOF messages near bridge restarts. Their cause was unconfirmed.
- JSONL evidence files are security-events.jsonl, security-alerts.jsonl and synthetic-events.jsonl under /data/security-evidence. Keep them private.
- A physical reading marked NORMAL describes firmware state. The synthetic cases do not validate real hazard detection or actuator performance.

## Release differences

The two reconstructed inject buttons use the observed payloads with new node IDs. The test reset now goes directly to the statistical detector with the test flag. The 92-object flow is a source distribution, not an exact runtime backup. Example settings and the diagnostic helper were prepared for this package. The mock C++ test checks pin commands without compiling against an actual ESP32 SDK.
