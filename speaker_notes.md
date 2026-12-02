# Speaker notes — DBDBD 2026

## Current version — 27 November 2026

These notes follow the current slide numbers, not PDF page numbers. Overlay cues describe successive reveals within the same slide. The blank slide after the thank-you slide separates the talk from the backups. Earlier notes are preserved unchanged at the end of this file.

### Slide 1 — Analyzing loop hoisting optimizations for recursive SQL queries

Hello everyone. My name is Olaf Van Bylen. Today I will talk about loop hoisting optimizations for recursive SQL queries. This is joint work with Frank Neven, Brecht Vandevoort, and Stijn Vansummeren.

Recursive evaluation repeats a computation until it reaches a fixed point. But repeating the computation does not necessarily mean that we have to repeat all its preparation work. I will show which work we can reuse, and then examine when that reuse actually improves performance.

### Slide 2 — Motivation

Recursion appears naturally when we query graphs. A path query may need to follow an unknown number of edges, so a fixed sequence of joins is not always enough.

The examples here illustrate that broader interest: regular path queries describe paths using regular expressions; Datalog with aggregation can express computations such as shortest paths; and Rel treats recursion as a central language feature.

Our focus is on executing recursive computations within SQL. We can build on a query engine's existing operators, but we also need to consider what happens when those operators run repeatedly.

### Slide 3 — Recursion in SQL

**First reveal — recursive CTE.** A recursive common table expression has an anchor query and a recursive query. The anchor initializes the result. The recursive query extends it until no new tuples are found. Here we use UNION, so we have set semantics.

**Transitive closure example.** I will use transitive closure throughout the talk. TC contains the pairs of vertices connected by a nonempty path. The anchor finds direct edges. The recursive step joins previously discovered connections with edges to find longer connections. Different paths may produce the same pair, so duplicate removal matters.

**Naive evaluation reveal.** The naive algorithm repeatedly applies this step to the accumulated relation. That also repeats work on pairs we already processed in earlier iterations.

**Semi-naive evaluation reveal.** Semi-naive evaluation keeps two things: the full accumulated TC and a delta containing only the pairs discovered in the previous round. We extend that delta, deduplicate the candidates, and remove pairs already in TC. What remains becomes the next delta and is appended to TC. We stop when the delta is empty.

The distinction to keep in mind is that delta TC changes each iteration, TC grows, and the input edge relation stays the same.

### Slide 4 — Adding loop hoisting optimizations

**Pseudocode reveal.** Let us zoom in on the line that computes the next delta. This line runs repeatedly, so any preparation inside it may also be repeated.

**Join-plan reveal.** Read the plan from bottom to top. We join edge with the latest delta, project the endpoint pair, deduplicate the candidates, and use an anti join to reject pairs already in TC.

**Hash-build reveal.** The dotted outlines indicate hash-table construction. Some of these tables depend on changing data, but the edge relation is invariant.

**Optimization 1 reveal.** If the join builds its hash table on edge, we can build that table once and reuse it in subsequent iterations. This is the Edge optimization. It avoids repeated construction; it does not avoid generating and processing the join candidates.

### Slide 5 — Combining deduplication and anti join

**Original-plan reveal.** The next opportunity is the work after the join. We need to answer two questions: has this candidate already appeared in this iteration, and was it already discovered in an earlier iteration?

**Question reveal.** These are different membership tests, but both can involve hashing the same endpoint pairs. Implementing them as separate operators introduces separate hash-table work.

**AAJ reveal.** AggregateAntiJoin combines deduplication and anti join. It builds the distinct candidate groups, checks them against accumulated TC, and returns only the groups that are new. In this implementation, existing TC is streamed against the candidate hash table to mark known groups.

The opportunity is to share hashing work between the two operations. It does not make the candidate-generation work disappear. That distinction will help explain the results later.

### Slide 6 — Incremental hash partitioned storage: why repartition?

**Initial-plan reveal.** So far, we have considered the operators without showing how their work is distributed across threads.

**Multithreaded reveal.** In the parallel execution used here, both inputs to AAJ need compatible hash partitioning. Tuples with the same pair key must reach the same partition. The Hash Repartition operators provide that distribution.

**Partition illustration reveal.** On the right, accumulated TC is divided into partitions using the hash of the key. The problem is that TC grows over time. If we store it without preserving that partitioning, every iteration may repartition pairs that were already processed before.

This gives us another reuse opportunity. Before changing the plan, let us look at how TC moves from one iteration to the next.

### Slide 7 — TC from one iteration to the next: inserting output

Here, I am showing only iteration i and its output. The boxes across the top represent the chunks of TC discovered in successive rounds. They are parts of one accumulated relation, not separate copies of the full result.

Follow the red arrow from AAJ. After the join, deduplication, and rejection of known pairs, its output is the genuinely new delta for iteration i+1. We append that chunk to TC.

The important observation is that the old chunks remain available. We are adding a new chunk rather than replacing all the stored pairs. We can use that fact to preserve useful organization of the old data.

### Slide 8 — TC in memory: reusing the result in the next iteration

Now I have added the next join plan and the two arrows showing how it reads the stored data.

The red arrow carries only the newest chunk to the delta input of iteration i+1. The green arrow carries the full accumulated TC, including that new chunk, to the other input of AAJ.

These are two views of the stored result: the newest additions for extending paths, and all known pairs for rejecting repeated discoveries. The full TC input grows over time, which makes repeatedly reorganizing it a potential cost.

### Slide 9 — Incremental hash partitioned storage: preserve the partitions

This is the PartTC optimization. Instead of storing TC as unpartitioned chunks and repartitioning all of it again, we preserve its hash partitioning between iterations.

The top Hash Repartition now processes AAJ's new output. Each partition receives its share of the new delta. In the next iteration, AAJ can read accumulated TC with the required partitioning already in place.

We still need to partition the newly generated data. The saving comes from avoiding repeated repartitioning of older pairs. We would therefore expect the opportunity to grow when TC is large and survives through many iterations.

### Slide 10 — Join plan: storing TC as a hash table

**Original-plan reveal.** There is also an alternative way to organize accumulated TC. In this plan, deduplication and anti join remain separate.

**Optimization 4 reveal.** If the anti join builds its hash table on TC, we can keep TC in that form and insert new output into the existing hash table. This is HashTC. It avoids reconstructing that hash table from the accumulated result in every iteration.

This is a different physical organization from the AAJ approach: here the retained hash table contains known TC pairs, whereas AAJ builds on the new candidates.

### Slide 11 — Optimizations overview

These are the names I will use in the experiments. Base is the implementation without these additional optimizations. Edge reuses the invariant edge hash table. AAJ shares work between deduplication and anti join. PartTC preserves TC's hash partitioning. HashTC stores TC as a hash table.

The fourth optimization cannot be combined with AAJ or PartTC in these implementations. It requires the anti join to build on the accumulated TC side, while AAJ builds on the new tuples. That is why the configurations do not simply combine all four optimizations.

### Slide 12 — Experiments

The experiments use Apache DataFusion. We compare Base, then add Edge, AAJ, and PartTC successively. We also include the alternative Base+Edge+HashTC configuration in the tested setup. The result slides that follow focus on the Edge, AAJ, and PartTC sequence.

The collection contains 54 graph datasets, including real-world graphs and synthetic structures such as paths, trees, cycles, grids, and dense graphs. Their structures produce very different amounts of recursive work.

For the comparisons shown next, 42 datasets have valid paired timings. The other 12 are excluded from those comparisons, so the conclusions about measured speedups concern those 42 datasets.

I will first show the combined result, then examine the contribution of each step and the dataset characteristics associated with larger gains.

### Slide 13 — Base+Edge+AAJ+PartTC: gains across datasets

This chart compares Base with the combined Edge, AAJ, and PartTC configuration. Each bar represents one dataset with valid timings.

Speedup means Base runtime divided by optimized runtime. A factor above one is an improvement; two means the optimized query takes half as long. All 42 valid comparisons improve here. Twenty-seven exceed 1.1 times, and the other fifteen have smaller gains of up to 1.1 times.

The combined speedup reaches about 3.61 times on t500. GRID150 and P131 both reach around 2.6 times. These examples already suggest that different graph structures can benefit.

But the combined chart does not tell us which optimization produces those gains. For that, we compare consecutive configurations.

*If useful for a question:* the largest absolute saving in this comparison is GRID150, about 35.25 seconds. A large relative gain does not necessarily imply the largest saving in seconds.

### Slide 14 — Which optimization causes the speedup?

Each column measures one additional optimization relative to the preceding configuration. Edge compares Base with Base+Edge; AAJ compares Base+Edge with Base+Edge+AAJ; and PartTC compares that with Base+Edge+AAJ+PartTC.

P131 benefits especially from Edge, which almost halves its runtime. G5K gets a larger contribution from AAJ. GRID150 barely changes with Edge, but benefits strongly from preserving TC partitions.

The ratios multiply to the combined speedup. They should not be added as percentages. These contributions are also measured in this order of addition, so they describe the benefit on top of the preceding configuration.

The main message is that there is no single optimization responsible for all the gains. Let us look at the three contributions individually.

### Slide 15 — Adding Edge: large gains for six datasets

First, how to read these scatterplots: the horizontal axis is runtime before adding the optimization, and the vertical axis is runtime after adding it. Both use the same logarithmic scale. Points below the diagonal are faster after the change; points close to it have little change.

For Edge, six datasets stand out with speedups of at least about 1.153 times. They are TREE11, b17, b18, b19, P131, and P279. Twenty-eight other datasets have small gains, and eight have small slowdowns.

The condition on the right identifies those six: at least fifty thousand input edges, and at most thirty-two logical rule instances per edge. Rule instances count candidate-generating rule-body matches, including candidates that are later discarded.

The mechanism is straightforward. A large edge table offers more hash-building work to save. But that saving is only a large fraction of runtime when candidate generation and processing do not dominate the rest of the query. A large table by itself is therefore not enough.

*If asked about regressions:* the largest relative slowdown is m4_2048, but it adds only one millisecond. Small timing differences should not be treated as established regressions without considering uncertainty.

### Slide 16 — Adding AAJ: mostly small gains

The axes now compare Base+Edge with Base+Edge+AAJ. Most points are close to the diagonal: AAJ produces small gains for many datasets, and four datasets have larger gains above 1.062 times. Those four are G5K, G10K, P131, and P279.

The observed pattern combines two characteristics. First, the final TC size divided by productive rounds is at least two million pairs. This is an average number of new pairs per productive round, not a claim that every round has that size. Second, rule instances divided by final TC size is at most thirty-two, indicating modest candidate amplification.

This is consistent with sharing hashing work being more useful when accumulated TC is large and candidate processing does not overwhelm the saving. It is an explanation suggested by the plans and the observed pattern, rather than a measured breakdown of runtime costs.

*If asked about rounds:* productive rounds include initialization from the edges and exclude the final empty result. One productive round therefore means no additional productive recursive round; the final recursive evaluation can still do substantial work.

*If asked about slowdowns:* TREE11 is the only observed AAJ slowdown, adding one millisecond.

### Slide 17 — Adding PartTC: gains across many datasets

Finally, this compares the configuration with AAJ against the configuration with AAJ and PartTC. More datasets now show a visible separation from the diagonal. Twenty-four have speedups above 1.070 times.

The simple condition on the right identifies sixteen of those twenty-four: at least a hundred thousand pairs in the final TC and at least sixteen iterations. All sixteen selected datasets belong to the larger-gain group in this collection.

That fits the opportunity we saw in the plan. A large accumulated relation can be expensive to repartition, and more iterations create more chances to repeat that work. Keeping the partitions can avoid those repetitions.

This condition describes a useful subset, not every beneficiary. The remaining eight larger gains show that many iterations are not necessary for PartTC to help.

*If asked for examples:* GRID150 improves about 2.52 times with PartTC, saving about 32.43 seconds at this step. t500 has the largest relative gain, about 3.64 times, despite having only one productive round. The two slowdowns add about 46 and 37 milliseconds.

### Slide 18 — Takeaway: optimization impact depends strongly on the dataset

The central conclusion is that the impact depends strongly on the workload. The same physical optimization can save a substantial fraction of runtime on one graph and have little effect on another.

The signs from these experiments are: a large edge table with little candidate work per edge for Edge reuse; many TC pairs per productive round with modest candidate amplification for AAJ; and a large closure over many iterations for a substantial subset of the PartTC gains.

What connects these signs is the balance of work. Reuse helps most when the work it avoids is a substantial part of the original execution. If candidate generation or other processing dominates, the relative gain can be small; the added bookkeeping may also introduce a small cost.

The combined configuration improved all 42 datasets with valid timings here. The numerical thresholds describe this collection and need validation on additional workloads. Also, final closure sizes and recursive-work counts are known after evaluation; an optimizer would need estimates or sampling to use them beforehand.

### Slide 19 — Thank you / questions

Thank you for your attention. I am happy to take questions.

### Blank separator

No narration. The remaining slides are backups for questions.

### Backup slide 20 — Hash Repartition operator

Hash repartition distributes tuples according to the hash of their key. Tuples with equal keys go to the same partition so the corresponding operator instance can process them together.

The delta chunks indicate when tuples were discovered. Partitioning is a different organization: each chunk may contribute tuples to several partitions. PartTC retains that partitioned organization between iterations, rather than redistributing all previous chunks again.

### Backup slide 21 — TC in memory

TC is the union of all the delta chunks discovered so far. The latest chunk is the current working delta; earlier chunks remain part of the accumulated result.

Keeping track of the newest chunk lets the next recursive step extend only new pairs, while the membership check still sees all known pairs. This is the storage view behind semi-naive evaluation.

### Backup slide 22 — TC in memory: inserting output

The AAJ output consists of pairs that are distinct within the current iteration and absent from the accumulated TC. We append those pairs as another chunk.

For the next iteration, that chunk becomes the new delta, while the full stored relation becomes the expanded TC input. PartTC adds a storage requirement to this picture: retain each chunk's tuples in the appropriate hash partitions.

---

## Earlier notes — preserved unchanged

The material below predates the current slide order and is retained for reference.


# Speaker notes — DBDBD 2026

## Slide 1 — Analyzing loop hoisting optimizations for recursive SQL queries

Hello everyone. My name is Olaf, and today I will talk about analyzing loop hoisting optimizations for recursive SQL queries. This is joint work with Frank Neven, Brecht Vandevoort, and Stijn Vansummeren.

<!-- The central idea is simple: recursive queries repeat a computation, but some of the work inside that computation stays the same. Can we perform that work once and reuse it across iterations? I will use a transitive closure query to explain what this means in practice. -->

## Slide 2 — Contents

I will start with the motivation for studying recursive queries, followed by a short explanation of recursion in SQL and how these queries are evaluated.

Then I will introduce loop hoisting and show where we can apply it in a query execution plan. After that, I will discuss the experiments, analyze the results, and finish with the conclusion.

## Slide 3 — Motivation

Recursion appears naturally when we work with graph data and relationships that can span an arbitrary number of steps. This has recently been a popular topic.

One example is regular path queries. These describe paths through a graph using regular expressions over edge labels. Evaluating such a query may require following paths of different lengths, rather than performing a fixed number of joins.

Another example is Datalog°, a theoretical framework that supports commutative aggregation in Datalog. It can express algorithms such as all-pairs shortest paths.

Rel, RelationalAI's language, is an example of a practical language with recursion as one of its main design principles.

These examples, as well as the previous presentation by Daan de Graaf, motivate studying recursive computations within SQL. Expressing recursion in SQL allows us to build on the efficient query planning and evaluation that many engines already provide. The opportunity lies in understanding how to execute the recursive part efficiently. That is what I will discuss in this talk.

## Slide 4 — Recursion in SQL

SQL supports recursion through recursive common table expressions, or recursive CTEs, which have been part of the SQL standard since the last century. Since the standard only allows linear, monotone recursive queries, which can all be converted to transitive closure, we focus on the execution of transitive closure, or TC.

<!-- To write a recursive CTE, we use WITH RECURSIVE, as shown on the left of the slide for transitive closure. The CTE has two terms:
- The anchor, which sets the initial state of the tc relation.
- The recursive term, which is executed repeatedly until no new tuples are found.

Note that we use UNION between these two terms, which gives us set semantics. -->

The query has two parts. The anchor query, q-a, selects the direct edges. The recursive query, q-r, extends previously discovered paths by joining their destination with the source of another edge. The UNION gives us set semantics, so repeated discoveries of the same pair do not produce additional result rows.

The algorithm on the right shows how this query is evaluated using semi-naive evaluation. Delta TC is the working table: it contains only the pairs discovered in the previous round. RT is the accumulated result table, and IT is the intermediate table for the next round.

We first evaluate the anchor query, remove duplicates, and use those rows to initialize both delta TC and RT.

In each iteration, we evaluate the recursive query using edge and the current delta TC. We deduplicate the resulting pairs and remove any pairs already in RT. The remaining pairs form IT: these are the discoveries that are actually new.

We add them to RT and use them as the next delta TC. When delta TC becomes empty, no new pairs can be found, and we return RT.

The key point is that each round extends only the newly discovered pairs. We do not extend the entire accumulated result again.

## Slide 5 — Adding loop hoisting optimizations

Repeating the same operations inside the loop creates opportunities for optimization. Let us look more closely at the highlighted line. This is the computation that produces the new pairs in each iteration. On the right, we see a possible join plan for this computation.

We join edge with delta TC to produce candidate tuples. We then deduplicate these tuples, which is commonly done using an aggregation operator. To remove results that already exist in RT, we use an anti join.

We assume that the joins are implemented using hash joins, which require building hash tables. For the join between edge and delta TC, edge is a good candidate for the build side: its hash table can be built once and reused in all subsequent iterations because the edge relation does not change.

Estimated talk time till this point: 5–6 minutes.

