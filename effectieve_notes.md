

### Slide 1:

My name is Olaf
I will talk about analyzing loop hoisting optimizations 
Joint work with


### Slide 2

Why study recursion in SQL?

Recursion appears naturally when we query graphs. 

Recently we see a resurgence of recursive queries, for example in graph databases that can be queried with RPQs, as well as in Datalogo a version of Datalog with aggregation over semirings, and these concepts are also being applied to modern programming languages like Rel. 

Additionally the previous presentation highlights interest in recursion in SQL

by utilizing SQL we can use the already existing operators and optimizations, while focusing on making the recursion more efficient


### Slide 3

Unlike the previous presentation we will limit ourselves to the WITH RECURSIVE statement that is part of the SQL standard. 
It uses both an anchor term: the Qa used to initialize the recursive table and a recursive term to extend it recursively: Qr

Due to the limitations of WITH RECURSIVE, which only allows linear and monotone recursion. Therefore we focus on Transitive closure.

For the anchor we copy the input edges. For the recursive term we join TC and edge.

#### slide 3 - 3

How would we evaluate this? The naive way that the SQL standard specifies does the following work:

Fill the initial TC with edge
and then in repetition join edge with TC, as long as new tuples are found/derived.

#### slide 3 - 4


In practice a more efficient way to calculate this is used, namely semi-naive evaluation. Where we only use delta TC (new tuples found in the last iteration) to calculate the next one. 

### Slide 4:

When we look in detail at this, we see that there is a loop that is executed over and over again. So we can ask ourselves the question: can we hoist certain data or work above the loop and reuse it accross iterations? 

### Slide 5:

When we ask our query planner and optimizer to create a plan for this rule we can end up a join plan like this one. Which we will use as our baseline. 

A possible join for the main recursive rule is the following:
- for the deduplication we use an aggergate operator
- for the set difference we use an anti join


### Slide 5-2:

As we can see we have join between edge and delta TC, in practice we will use a hash join and this case we will build a hash table on edge.

But edge is constant, so we can build this hashtable once and reuse it in the following iterations


### Slide 6

Another place where we build hash tables is the deduplicate and anti join operators.

### Slide 6-2:

In the deduplicate we remove duplicates within this iteration
And in the anti join we remove pairs that were already found in a previous iteration.

But we can combine this into a single hash map build and probe

### Slide 6-3:

This combination of the Aggregate and AntiJoin we call an AggregateAntiJoin operator. For the people familair with it, this is similar to what the GroupJoin operator does.

This is our second optimization


### Slide 7

As you can see in the semi-naive evaluation, TC is equal to the Union of all delta TCs. This is also how we store TC in memory. 


### Slide 7-2:

This allows us, to extend TC and insert the output of the current iteration as a new delta TC block. Then, to calculate the next iteration

### Slide 7-3:

We can use the last inserted delta TC, and at the right side where we need the entire TC relation we can use all delta TCs.

### Slide 9:

When we look at our plan again, we simplified it to a single threaded version.

### Slide 9-2:

But when we want to run it multithreaded we have to hash partition both sides of the join. 

### Slide 9-3:

So that matching pairs are garantueed to be processed by the same thread. But instead of partitioning the entire TC relation over and over again. We can change our storage structure in memory.

### Slide 10:

To store TC in a partitioned way, and before we go to insert the new delta TC, we hash it. This saves us from having to repartition TC over and over again at the right side of the AAJ. 

This is our third optimization

### Slide 11

When we look at our join plan again, we can alternative build on the right side instead of the left side.

### Slide 11 - 2:

This means that the hash table is built on TC, which allows us to store this hashtable and extend it accross partitions. This is the same idea as the partitioned storage format but with a hashtable.

Which is our fourth optimization

### Slide 12:

This gives us the following four optimizations. Please note that because the join side is different AAJ and HashTC are not compatible.


### Slide 13:

Using an implementation in Datafusion we tested the following configurations, we incrementally added the optimizations to the baseline. 

We tested this on several real world datasets from Wikidata, as well datasets generated to have specific structures such as trees, loops, grids

### Slide 14:

We will first focus on the first 3 optimizations, when we enable all 3 and run the benchmarks we see a speedup across all our datasets. Which in some cases it quite big but in other cases smaller.

### Slide 15:

Which leads us to the question: which of these optimizations actually causes the speedup. And as it turns out this, is highly dependend on the dataset. For exampel in the case of our P131 dataset edge hashtable reuse provides a lot of benefit and the other optimizations provide very little. 

### Slide 16:

To visualise this and the other optimizations we will use these types of scatter plots. On the y-axis we have the implementation with the new optimization. And on the x-axis we have the implementation without this new optimization. 

Any dots in red, those are the ones that lie below the line, are speedups. Any above, those are the grey ones are slowdowns. 

### Slide 17:

For AAJ we don't see any very big performance improvements but rather small improvements accross the board. This optimization works well when after the deduplication stage many tuples remain in the anti join hash build. Making the plan without optimization build a large hash table twice, while with optimization we only have to build it once.

### Slide 18;

For our PartTC optimization we see larger speedups, the largest speedups happen when TC grows large pretty early on but there are a lot of iterations. Making the hash repartition costly in the unoptimized plan.  

### Slide 19:

Then for the HashTC operator we see that it performs worse compared to our other optimizations in many cases. But in some cases it is significantly faster. This is usually in the cases where a lot of iterations happen and little new tuples per iteration are discovered.

### Slide 20:

In this talk we looked at a handful of possible optimizations and we can conclude that on our baseline plan applying them increases performance. 

But this plan is not the only possible one. And in some cases, other plans with other optimziations applied are quicker. This leads us to the following open questions: 
- Can we choose the plan at runtime, can we do this once per dataset? Or can it be benifical to switch to another plan halfway through our iterations? 
- And does the benefit outweigh the cost of switching plans? 
- And is there a way to automatically tell which plan / optimizations are the most beneficial given a dataset or statistics about the dataset.





