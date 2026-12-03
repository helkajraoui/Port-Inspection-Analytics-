
# Tableau — Spécification du tableau de bord

## Connexion
- Connecteur : MySQL 8
- Base : `port_inspection_analytics`
- Vues à utiliser : `v_tableau_inspections`, `v_tableau_produit_port`,
  `v_tableau_transitaire_produit`, `v_tableau_laboratoire`,
  `v_tableau_inspecteur`, `v_tableau_mec`.
- Rafraîchissement : actualisation de l'extrait Tableau après chaque exécution du pipeline, ou connexion live selon l'infrastructure.

## Pages recommandées (interface entièrement en français)

### 1. Vue générale — Contrôle des marchandises
KPI : Nombre de dossiers, dossiers terminés, taux de prélèvement, nombre de transitaires,
nombre d'inspecteurs actifs, délai moyen de prise en charge.
Graphiques : évolution mensuelle des dossiers, répartition par zone, statut des dossiers.
Filtres : période SCI, zone, statut, transitaire.

### 2. Analyse Produit × Port
Source : `v_tableau_produit_port`.
- Barres horizontales : nombre de dossiers par produit.
- Carte thermique : produit en ligne, zone en colonne, nombre de dossiers en couleur.
- Filtres : période (à relier à la table de faits), zone, produit.

### 3. Transitaires × Produits
Source : `v_tableau_transitaire_produit`.
- Matrice transitaire / produit.
- Top 10 transitaires par volume.
- Filtres : transitaire, produit, zone.

### 4. Prélèvements par laboratoire
Source : `v_tableau_laboratoire`.
- Barres : dossiers prélevés par laboratoire.
- Afficher uniquement les 14 laboratoires référencés.
- Important : un dossier avec plusieurs laboratoires est compté une seule fois par laboratoire.

### 5. Traçabilité par inspecteur
Source : `v_tableau_inspecteur`.
- Tableau : inspecteur, zone, dossiers affectés, dossiers terminés, prélèvements.
- Barres empilées : dossiers terminés / autres statuts.
- Ne pas interpréter le volume brut comme une mesure de performance individuelle sans tenir compte de la complexité et de la charge.

### 6. Suivi MEC
Source : `v_tableau_mec`.
- KPI : nombre de dossiers MEC, MEC réalisées, taux MEC réalisées, délai moyen entre réception et opération.
- Graphiques : dossiers par zone, statut opérationnel, inspecteur.

## Champs calculés Tableau (noms français)

**Nombre de dossiers**
`COUNTD([N° DUM])`

**Dossiers terminés**
`COUNTD(IF [Statut] = "Completed" THEN [N° DUM] END)`

**Taux de prélèvement**
`COUNTD(IF [Prélèvement] = "Oui" THEN [N° DUM] END) / COUNTD([N° DUM])`

**Délai moyen de prise en charge (jours)**
`AVG([Délai prise en charge jours])`

**Taux MEC réalisées**
`COUNTD(IF [MEC réalisée] = "Oui" THEN [N° DUM] END) / COUNTD([N° DUM])`

Formater les taux en pourcentage et les délais en jours. Utiliser les libellés de zone : Tanger Med, Tanger, Nador, Casaport, Casa, Casa Aéroport.
