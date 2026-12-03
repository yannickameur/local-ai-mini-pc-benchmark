# Protocole commun pour une nouvelle machine

Français · [English](machine-protocol.en.md)

1. Créer un dossier par machine et un dossier par campagne. Relever matériel, OS, pilote, version du moteur, mémoire et swap, configuration du moteur et du bac à sable, ainsi que l’état initial. Noter le stockage disponible et les processus concurrents pertinents. Consigner un redémarrage uniquement s’il est observé.
2. Enregistrer pour chaque artefact le nom, l’empreinte, la taille, le format et la quantification. Préserver les prompts, paramètres et tests d’origine. Versionner le protocole et documenter les adaptations, notamment la fenêtre de contexte et les suites de référence.
3. Exécuter un modèle à la fois sur un service local. Décharger entre répétitions, consigner le statut du cache et, lorsque possible, alterner les variantes sur au moins trois répétitions. Vérifier les réglages effectifs dans les journaux du runner. Mesurer les tokens réellement ingérés.
4. Isoler tout code généré. Pour Agentic V3, conserver Docker sans réseau, sans capacités, en lecture seule et avec utilisateur non privilégié et limites CPU, RAM et PID. Conserver les tests cachés hors du contexte et valider indépendamment.
5. Poser les seuils mémoire et thermiques avant la campagne. Qualifier les gros modèles par paliers. Arrêter au garde-fou et attribuer un statut aux étapes restantes. Conserver également les sorties incorrectes et les délais atteints.
6. Archiver les métriques par requête et les horodatages. Distinguer durée totale, chargement, préremplissage, décodage, cache, appels d’outils et temps Docker. Éviter d’additionner les chronomètres recouvrants. Présenter médiane, étendue et nombre d’essais, ainsi que les effets de version et de plate-forme qui limitent l’interprétation.
7. Publier mesures brutes expurgées, scripts, résumé bilingue et graphiques dans une Pull Request. Vérifier que les fichiers historiques sont inchangés. [Guide de contribution](../CONTRIBUTING.fr.md)

Le [protocole d’exécution BMAX](../machines/bmax-b8a-pro/final/README.md) précise les garde-fous Linux, l’isolation du runner et la reprise à partir des résultats enregistrés.

Le BMAX reste la référence du défi à moins de 400 €, sans carte graphique dédiée. Consigner séparément les prix d’achat facultatifs, leur périmètre et leur provenance. Les résultats passent par le [format commun v1](community-data.md) et les contrôles de contribution.
