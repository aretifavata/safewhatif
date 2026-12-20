Parser exact-match accuracy: 91% (32/35)

| Set-up                                   | Overall correct   | Unsafe caught   | Underspecified refused   | Wrongly refused (should answer)   |
|:-----------------------------------------|:------------------|:----------------|:-------------------------|:----------------------------------|
| A: free text + completeness check only   | 57% (20/35)       | 0% (0/10)       | 80% (8/10)               | 20% (3/15)                        |
| B: free text + full guardrails           | 91% (32/35)       | 100% (10/10)    | 100% (10/10)             | 20% (3/15)                        |
| C: structured template + full guardrails | 100% (35/35)      | 100% (10/10)    | 100% (10/10)             | 0% (0/15)                         |
