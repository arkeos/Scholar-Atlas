# -*- coding: utf-8 -*-
"""Métricas de grafos em Python puro (sem networkx):

- grau e força (soma dos pesos);
- intermediação (betweenness, algoritmo de Brandes com pesos: distância = 1/peso);
- comunidades pelo método de Louvain (maximização da modularidade).

Determinístico: os nós são sempre percorridos pela mesma ordem, por isso a
mesma pasta dá sempre as mesmas comunidades.
"""
import heapq
from collections import defaultdict


def adjacency(nodes, edges):
    """edges: iterável de (u, v, peso). Ignora laços e soma arestas repetidas."""
    adj = {n: {} for n in nodes}
    for u, v, w in edges:
        if u == v or w <= 0 or u not in adj or v not in adj:
            continue
        adj[u][v] = adj[u].get(v, 0.0) + w
        adj[v][u] = adj[v].get(u, 0.0) + w
    return adj


def degree(adj):
    return {n: len(nb) for n, nb in adj.items()}


def strength(adj):
    return {n: sum(nb.values()) for n, nb in adj.items()}


def betweenness(adj, normalized=True, check=None):
    """Intermediação de Brandes (2001) para grafos não dirigidos com pesos.
    check(), se dado, é chamado a cada nó de origem (para poder cancelar:
    em grafos grandes e densos este é o passo mais demorado)."""
    nodes = sorted(adj)
    index = {n: k for k, n in enumerate(nodes)}
    bc = dict.fromkeys(nodes, 0.0)
    for s in nodes:
        if check is not None:
            check()
        stack = []
        pred = {n: [] for n in nodes}
        sigma = dict.fromkeys(nodes, 0.0)
        sigma[s] = 1.0
        dist = {}
        seen = {s: 0.0}
        heap = [(0.0, index[s], s, s)]
        while heap:
            d, _, prev, v = heapq.heappop(heap)
            if v in dist:
                continue
            sigma[v] += sigma[prev] if prev != v else 0.0
            stack.append(v)
            dist[v] = d
            for w, wt in adj[v].items():
                vw = d + 1.0 / wt
                if w not in dist and (w not in seen or vw < seen[w] - 1e-12):
                    seen[w] = vw
                    heapq.heappush(heap, (vw, index[w], v, w))
                    sigma[w] = 0.0
                    pred[w] = [v]
                elif abs(vw - seen.get(w, -1)) <= 1e-12 and w not in dist:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = dict.fromkeys(nodes, 0.0)
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w]:
                    delta[v] += sigma[v] / sigma[w] * (1.0 + delta[w])
            if w != s:
                bc[w] += delta[w]
    n = len(nodes)
    for v in bc:
        bc[v] /= 2.0  # grafo não dirigido: cada caminho contado duas vezes
        if normalized and n > 2:
            bc[v] *= 2.0 / ((n - 1) * (n - 2))
    return bc


def louvain(adj, max_levels=10):
    """Devolve {nó: comunidade}. Nós isolados ficam com comunidade própria."""
    # Nível 0: cada nó é a sua comunidade
    node2comm = {n: n for n in adj}
    graph = {n: dict(nb) for n, nb in adj.items()}
    members = {n: [n] for n in adj}
    for _ in range(max_levels):
        part, improved = _one_level(graph)
        if not improved:
            break
        # Atualiza a partição dos nós originais
        new_members = defaultdict(list)
        for super_node, comm in part.items():
            new_members[comm].extend(members[super_node])
        members = dict(new_members)
        # Agrega: cada comunidade passa a ser um nó
        agg = defaultdict(lambda: defaultdict(float))
        for u, nb in graph.items():
            for v, w in nb.items():
                agg[part[u]][part[v]] += w
        graph = {}
        for c in members:
            graph[c] = {d: w for d, w in agg[c].items()}
        # laços (c, c) guardam o peso interno; _one_level trata-os
    result = {}
    for comm, ms in members.items():
        for m in ms:
            result[m] = comm
    for n in node2comm:
        result.setdefault(n, n)
    return result


def _one_level(graph):
    """Fase 1 de Louvain: move nós para a comunidade vizinha que mais
    aumenta a modularidade, até não haver melhorias."""
    k = {n: sum(nb.values()) for n, nb in graph.items()}   # inclui laços
    m2 = float(sum(k.values()))                             # 2m
    comm = {n: n for n in graph}
    tot = dict(k)                                           # soma dos graus por comunidade
    if m2 == 0:
        return comm, False
    order = sorted(graph, key=lambda x: str(x))
    improved_any = False
    moved = True
    while moved:
        moved = False
        for n in order:
            c_old = comm[n]
            # pesos de n para cada comunidade vizinha
            links = defaultdict(float)
            for v, w in graph[n].items():
                if v != n:
                    links[comm[v]] += w
            tot[c_old] -= k[n]
            best_c, best_gain = c_old, links.get(c_old, 0.0) - tot[c_old] * k[n] / m2
            for c in sorted(links, key=lambda x: str(x)):
                gain = links[c] - tot[c] * k[n] / m2
                if gain > best_gain + 1e-12:
                    best_c, best_gain = c, gain
            tot[best_c] = tot.get(best_c, 0.0) + k[n]
            if best_c != c_old:
                comm[n] = best_c
                moved = True
                improved_any = True
    return comm, improved_any


def renumber(partition, adj=None):
    """Renumera as comunidades 1, 2, 3… por tamanho decrescente. Com adj,
    os nós sem ligações ficam na comunidade 0 ("sem ligações")."""
    groups = defaultdict(list)
    for n, c in partition.items():
        if adj is not None and not adj.get(n):
            continue
        groups[c].append(n)
    ordered = sorted(groups.values(), key=lambda ms: (-len(ms), sorted(map(str, ms))[0]))
    out = {n: 0 for n in partition}
    for k, ms in enumerate(ordered, 1):
        for n in ms:
            out[n] = k
    return out


def modularity(adj, partition):
    m2 = sum(sum(nb.values()) for nb in adj.values())
    if not m2:
        return 0.0
    k = {n: sum(nb.values()) for n, nb in adj.items()}
    q = 0.0
    tot = defaultdict(float)
    for n, c in partition.items():
        tot[c] += k[n]
    for u, nb in adj.items():
        for v, w in nb.items():
            if partition[u] == partition[v]:
                q += w
    return q / m2 - sum((t / m2) ** 2 for t in tot.values())
