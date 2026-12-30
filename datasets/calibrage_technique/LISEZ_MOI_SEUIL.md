# Quel seuil de liquidité dans ces fichiers ?

Ces mesures ont été faites avec le seuil **125 947 DH** par séance (borne du tiers le moins liquide, étape 0 du
03/10/2026). Elles sont en archive : ni recalculées, ni réécrites.

Depuis le **29/12/2026**, la règle publiée emploie **100 000 DH**, `bvc_config.SEUIL_LIQUIDITE_DH`. C'est une
convention choisie par le propriétaire du projet, pas un résultat de mesure. Ce que ces fichiers établissent à
125 947 DH ne vaut donc pas preuve à 100 000 DH.

Deux autres seuils existent et ne sont pas des conventions : `calibrage_gaps.py` garde celui de son artefact
(119 564 DH) et les fréquences publiées calculent le leur (`pipeline/frequences.py`).
