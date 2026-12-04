# Problem c-4d5f0f8489

Let $n$ be a positive integer. A directed graph on $n$ vertices may have loops (edges $v\to v$) but no multiple edges. For such a graph $G$ and an integer $k\ge 1$, let $w_k(G)$ be the number of closed walks of length $k$ in $G$. These are the sequences $(v_0,v_1,\dots,v_k)$ of vertices with $v_k=v_0$ such that $v_{i-1}\to v_i$ is an edge for every $i=1,\dots,k$.

Find the least positive integer $m$ with the following property. Whenever $G$ and $H$ are directed graphs on $n$ vertices each with
$$w_k(G)\equiv w_k(H)\pmod 2\quad\text{for } k=1,2,\dots,m,$$
then $w_k(G)\equiv w_k(H)\pmod 2$ for every $k\ge 1$.
