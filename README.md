# Nestor

Nestor garde vos sources en ordre : il les range, les nomme, retrouve chaque citation et sa page, et signale ce qui manque.

## Par où commencer

Pas besoin de tout préparer. Une fois Nestor installé, dites simplement « Nestor, je commence mon mémoire » ou « je ne sais pas par où commencer » : il vous propose des pistes.

- **Présenter votre projet** : sujet, discipline, échéance, consignes de votre établissement ou grille d'évaluation, style de références imposé. Nestor en fait la fiche projet.
- **Préparer votre dossier de sources** : un dossier sur votre ordinateur, où vous déposez vos PDF, EPUB, TXT ou archives .zip. Nestor l'indexe, décompresse les archives et propose des noms de fichiers lisibles.
- **Chercher des sources** : à partir de votre sujet, Nestor propose des auteurs et des liens légaux et gratuits (Cairn, HAL, OpenEdition, Persée, Gallica…).
- **Vérifier un texte déjà écrit** : citations, pages, bibliographie, références sans source.
- **Construire un plan ou des fiches de lecture** à partir de ce que vous avez lu.
- **Exporter et ranger vos versions** : un Word daté dans un dossier local, un autre sur un drive pour votre relecteur ; Nestor dépose les fichiers s'il a accès, sinon il vous guide pas à pas, et vous rappelle de les mettre à jour aux bons moments (partie terminée, avant une relecture ou une échéance).

Exemples de demandes :

- « Nestor, voici les consignes de mon mémoire : … »
- « Trouve-moi des sources sur … en accès libre. »
- « Range mon dossier de sources. »
- « Retrouve la page de cette citation : “…” »
- « Vérifie les citations de mon texte. »

## Ce que fait le plugin

- Indexe un dossier de sources (PDF, EPUB, TXT, MD, archives .zip) et y cherche un passage exact ou des mots clés.
- Vérifie chaque citation d'un mémoire ou d'un essai contre les sources, avec le fichier et la page.
- Applique un code couleur : vert pour ce qui est sourcé, violet pour les entretiens, rouge pour ce qui reste à compléter.
- Tient les fiches de lecture et la bibliographie, et repère les sources lues mais non citées (ou l'inverse).
- Produit des pages Sources.html, Citations.html et Recherche.html pour naviguer jusqu'à la bonne page.
- Exporte les versions (Word, PDF) et les range où il faut : dossier local, drive pour la relecture, archive datée.

## Installation

**Dans Claude (claude.ai et application de bureau)** : dans les réglages des plugins (claude.ai/customize/plugins), ajoutez la marketplace `2j7z9n762d-byte/nestor`, puis le plugin Nestor. Sur une offre Team ou Enterprise, l'administrateur peut devoir l'autoriser.

**Dans Claude Code** :

```
/plugin install nestor --marketplace 2j7z9n762d-byte/nestor
```

Puis activez la mise à jour automatique (section suivante).

## Mise à jour

**Activez la mise à jour automatique dès l'installation** : c'est le seul moyen de recevoir les nouvelles versions de Nestor sans y penser. Pour ce catalogue, elle n'est pas activée par défaut, et elle ne peut pas l'être de notre côté.

**Dans Claude Code**, une seule fois :

1. Tapez `/plugin`.
2. Ouvrez l'onglet **Marketplaces** et choisissez `razmo`.
3. Activez la mise à jour automatique.

Les nouvelles versions arrivent alors au démarrage de Claude Code. Pour les charger dans une session déjà ouverte : `/reload-plugins`.

**Mettre à jour tout de suite** : même endroit, **Update marketplace**, ou dans le terminal `claude plugin update nestor@razmo`.

**Dans Claude (claude.ai et application de bureau)** : les catalogues ajoutés depuis claude.ai se mettent à jour automatiquement.

**Si vous avez téléchargé Nestor à la main** (fichier .skill ou copie du dépôt), il ne se met jamais à jour seul : retéléchargez-le à chaque nouvelle version (voir « Versions » plus bas).

## Fiche projet

Ce qui est propre à chaque projet (chemin du dossier, style des références, version à rendre, situations de terrain, règles d'anonymat) n'est pas dans le plugin. Nestor le range dans une fiche, `_index_sources/projet.md`, à côté de vos sources et sur votre ordinateur. S'il n'en trouve pas, il la crée avec vous à partir du modèle `skills/nestor/assets/projet-modele.md`.

## Ce qu'il faut savoir

- **Accès à vos fichiers** : Nestor lit votre dossier de sources depuis l'application de bureau Claude, avec un dossier connecté (« Ajouter un dossier »). Il renomme les nouveaux fichiers selon la forme « Auteur - Titre court - année » et vous le signale après coup ; il ne décompresse, ne supprime et ne renomme un fichier ancien qu'avec votre accord.
- **Confidentialité** : la fiche projet et l'index restent dans votre dossier, sur votre ordinateur. Pour un travail de terrain, indiquez dans la fiche projet ce qui doit rester anonyme.
- **Nestor ne remplace pas la lecture** : une citation qu'il ne retrouve pas dans vos sources est signalée « à vérifier », jamais présentée comme sûre.

## Contenu

- `skills/nestor/SKILL.md` : la méthode de travail.
- `skills/nestor/assets/projet-modele.md` : le modèle de fiche projet.
- `skills/nestor/scripts/` : outils Python (index, recherche, vérification des citations, liens, renommage, décompression).

## Versions

- **0.4.1** (17/12/2026) : rappels pour mettre à jour les versions exportées.
- **0.4.0** (17/12/2026) : export et rangement des versions (dossier local, drive pour relecture, archive), section « Exports » dans la fiche projet.
- **0.3.0** (17/12/2026) : pistes pour commencer quand on ne sait pas par où débuter ; README réorganisé.
- **0.2.0** (17/12/2026) : plugin rendu générique ; les consignes propres à chaque projet passent dans la fiche projet. Si vous avez téléchargé Nestor à la main, retéléchargez-le.
- **0.1.0** : première version.
