# Google’s Bigtable read benchmark

Jeffrey Dean and Luiz André Barroso, [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/), Communications of the ACM 56(2), February 2013, pp. 74–80. [Author’s copy, p. 77, “Hedged requests”](https://www.barroso.org/publications/TheTailAtScale.pdf#page=4).

Table 1 measures wait at the root of a Google service. Median, 95th and 99th percentile waits for 95% of replies were 12, 32 and 70 ms respectively. For all replies these percentiles were 40, 87 and 140 ms. The fraction of replies required and the percentile of request times are different quantities.

In a separate experiment on p. 77, a Bigtable read of 1,000 keys across 100 servers took 1,800 ms at the 99.9th percentile without hedging and 74 ms with a 10 ms hedge delay. The number of requests increased by 2%. A client sends a second request to a different replica if the first is still outstanding after the delay, accepts the first response and cancels the other. No exact individual response times are provided. Table 2 on p. 78 addresses a different experiment.
