# Review checklist

1. Reproduce the 23 passing tests on a clean checkout.
2. Review the full branch diff and verify a catalog export reaches every command from `catalog`.
3. Compare the graph with the consumer's previous snapshot. Review changed command IDs and write effects before accepting a refresh.
4. Evaluate the next transfer by comparing valid edge exchanges on the same graph and rejecting an exchange outside the fundamental cycle.
