from graphe import construire, parcours_largeur
from optimisation import repartir

# Scénario nominal : 90 kWh disponibles au total pour 120 kWh demandés (30 kWh de déficit global)
dispo = {"S1": 60, "S2": 20, "B1": 10}
demande = {"Z1": 50, "Z2": 30, "Z3": 40}

# Répartition par priorité (méthode par défaut) et contrôle du déficit total
r = repartir(dispo, demande)
assert r["recu"] == {"Z1": 50, "Z2": 30, "Z3": 10} and r["total_manque"] == 30

# Répartition proportionnelle : 90 / 120 = 0.75 -> Z2 reçoit 0.75 * 30 = 22.5 kWh
assert repartir(dispo, demande, "proportionnelle")["recu"]["Z2"] == 22.5

# Sans batterie (B1 = 0), le manque passe de 30 à 40 kWh
assert repartir({**dispo, "B1": 0}, demande)["total_manque"] == 40

# Vérifie qu'aucun flux calculé ne dépasse la capacité nominale des arêtes du graphe
assert all(f <= construire()[u][v]["capacite"] for (u, v), f in r["flux"].items())

# Vérifie que le parcours en largeur depuis S1 atteint bien tous les nœuds attendus
assert set(parcours_largeur(construire(), "S1")) == {"S1", "P1", "P2", "Z1", "Z2", "Z3"}

# Tests progressifs de pannes sur l'alimentation de Z2
coupe = [("P1", "Z2")]
assert repartir(dispo, demande, pannes=coupe)["recu"]["Z2"] == 30  # secours par P2
coupe.append(("P2", "Z2"))
assert repartir(dispo, demande, pannes=coupe)["recu"]["Z2"] == 10  # batterie seule
coupe.append(("B1", "Z2"))
assert repartir(dispo, demande, pannes=coupe)["recu"]["Z2"] == 0

print("Tous les tests passent")