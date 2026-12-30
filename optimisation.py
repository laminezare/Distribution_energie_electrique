"""Répartition par flot maximal à coût minimal."""
import networkx as nx
from graphe import construire

# Coûts négatifs pour forcer max_flow_min_cost à privilégier certaines zones en premier
PRIORITE = {"Z2": -500, "Z1": -100, "Z3": -80}  # plus négatif = servi en premier

def repartir(dispo, demande, methode="priorite", pannes=()):
    """dispo {'S1':..}, demande {'Z1':..} en kWh. Calcul en dixièmes (entiers)."""
    G = construire()
    # Conversion des capacités en entiers (dixièmes de kWh) pour éviter les flottants dans le solveur de flot
    for _, _, a in G.edges(data=True):
        a["capacite"] *= 10
    G.remove_edges_from(pannes)  # lignes en panne

    # Facteur de répartition commun aux zones (1.0 = pas de plafonnement global)
    part = 1.0
    if methode == "proportionnelle":  # chacun reçoit au plus la même fraction
        # Évite la division par zéro si la demande totale est nulle
        part = min(1.0, sum(dispo.values()) / max(sum(demande.values()), 0.1))

    # Source virtuelle : relie le nœud de départ aux sources avec leur capacité disponible
    for s, q in dispo.items():
        G.add_edge("DEPART", s, capacite=round(q * 10), cout=0)

    # Puits virtuel : relie chaque zone au nœud final (avec coût de priorité si demandé)
    for z, q in demande.items():
        G.add_edge(z, "FIN", capacite=round(q * part * 10),
                   cout=PRIORITE[z] if methode == "priorite" else 0)

    # Résolution du problème de flot maximal à coût minimal
    f = nx.max_flow_min_cost(G, "DEPART", "FIN", capacity="capacite", weight="cout")

    # Reconversion des résultats en kWh (division par 10)
    recu = {z: f[z]["FIN"] / 10 for z in demande}
    manque = {z: round(max(0, demande[z] - recu[z]), 1) for z in demande}
    # Flux effectif sur les arêtes du graphe initial (0 si l'arête était en panne ou absente du résultat)
    flux = {(u, v): f.get(u, {}).get(v, 0) / 10 for u, v in construire().edges()}

    return {"recu": recu, "manque": manque, "flux": flux,
            "total_manque": round(sum(manque.values()), 1)}