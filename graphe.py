"""Le réseau électrique de Bobo-Dioulasso sous forme de graphe orienté pondéré."""
from collections import deque  # file d'attente, utilisée par le BFS
import networkx as nx          # bibliothèque pour créer et étudier les graphes

# Les sommets : 3 sources (S1, S2, B1), 2 postes (P1, P2)
# et 7 zones d'arrivée, une par arrondissement de Bobo-Dioulasso.
NOMS = {"S1": "Réseau", "S2": "Solaire", "B1": "Batterie",
        "P1": "Poste 1", "P2": "Poste 2",
        "Z1": "Arrondissement 1", "Z2": "Arrondissement 2",
        "Z3": "Arrondissement 3", "Z4": "Arrondissement 4",
        "Z5": "Arrondissement 5", "Z6": "Arrondissement 6",
        "Z7": "Arrondissement 7",
        "Z8": "Aéroport (zone sensible)"}

# Les arcs : (départ, arrivée, capacité en kWh/jour, coût), valeurs fictives
# Chaque arrondissement est relié aux deux postes : si une ligne tombe, il reste un autre chemin
LIGNES = [("S1", "P1", 70, 4), ("S1", "P2", 60, 6),
          # Poste 1 vers les arrondissements
          ("P1", "Z1", 45, 6), ("P1", "Z2", 40, 6), ("P1", "Z3", 35, 8),
          ("P1", "Z4", 40, 6), ("P1", "Z5", 35, 5), ("P1", "Z6", 30, 4),
          ("P1", "Z7", 25, 6),
          # Poste 2 vers les arrondissements
          ("P2", "Z1", 30, 6), ("P2", "Z2", 35, 6), ("P2", "Z3", 30, 8),
          ("P2", "Z4", 35, 7), ("P2", "Z5", 25, 7), ("P2", "Z6", 40, 6),
          ("P2", "Z7", 30, 5),
          # Solaire et batterie, directement vers certains arrondissements
          ("S2", "Z1", 20, 5), ("S2", "Z5", 25, 7),
          ("B1", "Z2", 10, 8), ("B1", "Z4", 10, 9),
          # Aéroport : ne doit jamais se couper, donc relié aux deux postes et à la batterie
          ("P1", "Z8", 30, 8), ("P2", "Z8", 30, 8), ("B1", "Z8", 6, 5),
          # La batterie est reliée au réseau : elle sert de secours à l'aéroport
          ("S1", "B1", 20, 3)]

# Zones qui ne doivent jamais se couper (l'aéroport)
ZONES_SENSIBLES = ["Z8"]


def construire():
    """Construit le graphe à partir de la liste LIGNES."""
    G = nx.DiGraph()  # graphe orienté : l'énergie va des sources vers les zones
    for u, v, capacite, cout in LIGNES:
        # On ajoute la ligne de u vers v, avec sa capacité et son coût
        G.add_edge(u, v, capacite=capacite, cout=cout)
    return G


def bfs(G, s):
    """BFS du cours (pages 85-86) : renvoie l'ordre, les distances et les prédécesseurs."""
    couleur, dist, pre = {}, {}, {}
    # Au départ, tous les sommets sont blancs (pas encore vus)
    for v in G.nodes:
        couleur[v] = "Blanc"
        dist[v] = float("inf")  # infini : on ne sait pas encore l'atteindre
        pre[v] = None
    # Le sommet de départ est découvert, à la distance 0
    couleur[s] = "Rouge"
    dist[s] = 0
    ordre = [s]       # ordre de découverte des sommets
    F = deque([s])    # F : la file d'attente
    while F:                      # tant que la file n'est pas vide
        u = F.popleft()           # défiler : on prend le premier arrivé
        for v in G.successors(u):
            if couleur[v] == "Blanc":
                couleur[v] = "Rouge"      # v est découvert
                dist[v] = dist[u] + 1     # une ligne de plus que u
                pre[v] = u                # v a été découvert grâce à u
                ordre.append(v)
                F.append(v)               # enfiler v
        couleur[u] = "Noir"       # u est terminé
    return ordre, dist, pre


def parcours_largeur(G, depart):
    """Renvoie seulement la liste des sommets accessibles (utilisée par l'équipe)."""
    ordre, dist, pre = bfs(G, depart)
    return ordre


def analyser(G, depart="S1", arrivee="Z2"):
    """Applique les quatre algorithmes et renvoie leurs résultats."""
    # Kruskal demande un graphe non orienté : on ignore le sens des lignes
    arbre = nx.minimum_spanning_tree(G.to_undirected(), weight="cout",
                                     algorithm="kruskal")
    return {
        # Zones accessibles depuis le départ, de proche en proche
        "BFS": parcours_largeur(G, depart),
        # Mêmes zones, mais en allant au bout de chaque chemin d'abord
        "DFS": list(nx.dfs_preorder_nodes(G, depart)),
        # Chemin de coût minimal entre le départ et l'arrivée
        "Dijkstra": nx.dijkstra_path(G, depart, arrivee, weight="cout"),
        # Lignes qui relient tous les sommets au coût total minimal
        "Kruskal": sorted(arbre.edges())}


# Cette partie s'exécute seulement si on lance directement graphe.py
if __name__ == "__main__":
    G = construire()
    print(analyser(G))
    ordre, dist, pre = bfs(G, "S1")
    print("Distances depuis S1 :", dist)
    print("Prédécesseurs :", pre)
