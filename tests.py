# Importe le constructeur du graphe réseau et le parcours en largeur (BFS)
from graphe import construire, parcours_largeur
# Importe la fonction d'optimisation par flot maximal à coût minimal
from optimisation import repartir

# Cas de référence : 90 kWh disponibles (60 + 20 + 10) pour 104 kWh demandés (7*12 + 20)
dispo = {"S1": 60, "S2": 20, "B1": 10}  # Capacités des sources (et batterie B1) en kWh
demande = {f"Z{i}": 12 for i in range(1, 8)}  # Zones Z1 à Z7 : 12 kWh chacune (84 kWh)
demande["Z8"] = 20  # Zone sensible (aéroport) : 20 kWh

# Exécute la répartition par défaut ("priorite", sans panne)
r = repartir(dispo, demande)
# Vérifie que Z8 est entièrement alimentée et que le déficit global vaut 14 kWh (104 - 90)
assert r["recu"]["Z8"] == 20 and r["total_manque"] == 14
# En mode proportionnel, la pénurie est répartie : Z8 n'obtient donc pas ses 20 kWh complets
assert repartir(dispo, demande, "proportionnelle")["recu"]["Z8"] < 20

# Vérifie qu'aucune ligne du réseau ne dépasse sa capacité nominale
assert all(f <= construire()[u][v]["capacite"] for (u, v), f in r["flux"].items())
# Vérifie la connexité depuis S1 : 12 nœuds atteints (réseau complet hors source solaire)
assert len(parcours_largeur(construire(), "S1")) == 12   # tout sauf le solaire

# Simule la coupure des deux lignes principales vers l'aéroport (Z8)
coupe = [("P1", "Z8"), ("P2", "Z8")]
# Avec ces deux pannes, seule la batterie B1 peut encore fournir 6 kWh à Z8
assert repartir(dispo, demande, pannes=coupe)["recu"]["Z8"] == 6   # batterie seule
# Si la liaison batterie -> Z8 est aussi coupée, l'aéroport ne reçoit plus rien
assert repartir(dispo, demande, pannes=coupe + [("B1", "Z8")])["recu"]["Z8"] == 0

# Confirme la réussite de l'ensemble des assertions
print("Tous les tests passent")