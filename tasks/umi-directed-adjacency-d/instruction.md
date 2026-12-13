`/app/data/case.json` contains the complete input for this candidate and an
`operation` field equal to `umi_adjacency`. Process each gene independently. Visit unassigned roots by decreasing raw read count, breaking ties by UMI. Breadth-first from each root, visit candidate children lexicographically; assign an unassigned child when its Hamming distance from the current parent is at most distance and parent_count >= ratio*child_count-offset. Assigned children can recruit transitively and the first assignment wins. Report representative_umi as the root, read_count as the cluster count sum, raw_umis as its member count, and members as lexicographically sorted UMIs joined by commas.

Parameters for this fixture: distance=1, ratio=2, offset=1, input_schema=groups: [gene, [[umi, read_count], ...]].
Do not assume records are pre-sorted unless the requested output order says so.

Write `/app/output/result.tsv`. The exact required header is documented in
`/app/data/output_header.txt`. Emit rows in this order: input gene order; within a gene, decreasing representative count then UMI alphabetically.
Numeric output may contain additional precision.
