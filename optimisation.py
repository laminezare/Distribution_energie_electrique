"""Répartition d'énergie électrique par flot maximal à coût minimal."""
import networkx as nx
from graphe import construire, ZONES_SENSIBLES


def repartir(dispo, demande, methode="priorite", pannes=()):
    """Calcule la répartition d'énergie entre sources et zones.

    Paramètres
    ----------
    dispo : dict[str, float]
        Énergie disponible par source (ex. {'S1': 12.5}) en kWh.
    demande : dict[str, float]
        Énergie demandée par zone (ex. {'Z1': 8.0}) en kWh.
    methode : str, optional
        Stratégie d'allocation : "priorite" (par défaut) ou "proportionnelle".
    pannes : iterable[tuple[str, str]], optional
        Liste ou tuple d'arêtes (lignes) indisponibles à retirer du réseau.

    Note
    ----
    Les calculs de capacités sont convertis en dixièmes de kWh (entiers)
    afin de respecter les exigences des algorithmes de flot de NetworkX.
    """
    # Construit le graphe du réseau, puis retire les lignes actuellement en panne
    G = construire()
    G.remove_edges_from(pannes)

    # Convertit toutes les capacités du réseau en dixièmes de kWh (entiers)
    for _, _, a in G.edges(data=True):
        a["capacite"] *= 10

    # Par défaut, chaque zone peut recevoir jusqu'à 100 % de sa demande (facteur 1.0)
    part = 1.0
    if methode == "proportionnelle":
        # Calcule le ratio global max : min(1, offre_totale / demande_totale)
        # Le max(..., 0.1) évite une division par zéro si la demande totale est nulle
        part = min(1.0, sum(dispo.values()) / max(sum(demande.values()), 0.1))

    # Ajoute un super-sommet source ("DEPART") relié à chaque source de production
    # Coût nul : acheminer depuis DEPART vers une source n'a pas de pénalité
    for s, q in dispo.items():
        G.add_edge("DEPART", s, capacite=round(q * 10), cout=0)

    # Ajoute un super-sommet puits ("FIN") relié à chaque zone de consommation
    for z, q in demande.items():
        # Coût négatif = récompense (plus c'est négatif, plus l'algorithme priorise la zone)
        prio = -500 if z in ZONES_SENSIBLES else -100  # Zones sensibles servies en priorité
        G.add_edge(
            z,
            "FIN",
            capacite=round(q * part * 10),  # Plafond d'alimentation (ajusté si proportionnel)
            cout=prio if methode == "priorite" else 0,  # Coût actif uniquement en mode priorité
        )

    # Résout le problème de flot maximal à coût minimal entre DEPART et FIN
    f = nx.max_flow_min_cost(G, "DEPART", "FIN", capacity="capacite", weight="cout")

    # Reconvertit les résultats en kWh (division par 10)
    recu = {z: f[z]["FIN"] / 10 for z in demande}  # Énergie effectivement reçue par zone
    manque = {z: round(max(0, demande[z] - recu[z]), 1) for z in demande}  # Écart vs demande initiale
    # Extrait le flux réel sur chaque ligne du graphe d'origine (0 si absente ou en panne)
    flux = {(u, v): f.get(u, {}).get(v, 0) / 10 for u, v in construire().edges()}

    # Retourne le détail par zone, les flux par ligne et le déficit total arrondi
    return {
        "recu": recu,
        "manque": manque,
        "flux": flux,
        "total_manque": round(sum(manque.values()), 1),
    }