"""Teste la résilience de l'aéroport (Z8) face à des coupures en cascade."""
# Importe la fonction de répartition d'énergie par flot maximal à coût minimal
from optimisation import repartir

dispo = {"S1": 60, "S2": 20, "B1": 10}        # Énergie disponible par source / batterie (kWh)
demande = {f"Z{i}": 12 for i in range(1, 8)}  # Demande des 7 arrondissements (12 kWh chacun)
demande["Z8"] = 20                            # Demande de la zone sensible : l'aéroport (20 kWh)

coupees = []  # Liste cumulée des lignes actuellement hors service
# Scénario progressif : 0 panne au départ, puis coupure successive des liaisons vers Z8
for ligne in [None, ("P1", "Z8"), ("P2", "Z8"), ("B1", "Z8")]:
    if ligne:
        coupees.append(ligne)  # Ajoute la nouvelle ligne en panne aux précédentes
    # Calcule l'énergie reçue par Z8 en mode par défaut ("priorite") avec les pannes actives
    recu = repartir(dispo, demande, pannes=coupees)["recu"]["Z8"]
    print(f"{len(coupees)} panne(s) : aéroport reçoit {recu} kWh sur 20")