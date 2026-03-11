# Phase 1 Artifact Manifest

| Artifact | Path | Purpose | Created |
| --- | --- | --- | --- |
| Correctness audit report | `/tmp/threadline-correctness-audit/REPORT.md` | Sleep chain and sampled entity verification | 2026-03-11 16:52:25 CET (2442 bytes) |
| Semantic hardening summary | `/tmp/threadline-correctness-audit/semantic_hardening_summary.json` | Structured correctness data | 2026-03-11 14:20:20 CET (558 bytes) |
| Extraction recall report | `/tmp/threadline-extraction-audit/REPORT.md` | Recall measurement against real config | 2026-03-11 13:45:30 CET (5490 bytes) |
| Recall comparison data | `/tmp/threadline-extraction-audit/recall_comparison.txt` | Quantitative recall metrics | 2026-03-11 15:05:08 CET (317 bytes) |
| Final sanity — terminal impact | `/tmp/threadline-final-sanity-impact-terminal.txt` | Impact output in terminal format | 2026-03-11 18:41:29 CET (49905 bytes) |
| Final sanity — JSON impact | `/tmp/threadline-final-sanity-impact.json` | Impact output in JSON format | 2026-03-11 18:41:30 CET (36542 bytes) |
| Final sanity — CSV impact | `/tmp/threadline-final-sanity-impact.csv` | Impact output in CSV format | 2026-03-11 18:41:31 CET (23832 bytes) |
| Graph JSON export | `/tmp/threadline-smoke-test/graph.json` | Full graph export (if present) | not found at release time |

Recommendation:

```text
To preserve these artifacts beyond /tmp, copy them to:
  ~/threadline-audits/phase1-freeze/
```
