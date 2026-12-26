# Scholar Atlas : extension QGIS (version 1.0.0)

*[Português](README.md) · [English](README.en.md)*

L'extension reçoit un dossier d'articles scientifiques en PDF et crée dans QGIS :

- **Institutions** : une couche de points avec les institutions des auteurs, géoréférencées.
  - La **taille** du point est proportionnelle au nombre d'articles.
  - La **couleur** indique la **communauté thématique** dominante de l'institution. La légende décrit le thème en mots (par exemple, « Thème 2 : remote sensing, earth observation »).
- **Liens entre institutions** : une couche de **lignes courbes**, en gris pour ne pas les confondre avec les couleurs des thèmes. Le trait indique le type de lien :
  - continu gris pour la **copublication** (des auteurs des deux institutions signent le même article) ;
  - tireté pour la **similarité thématique** (des articles des deux institutions traitent de thèmes proches) ;
  - continu presque noir quand il y a **les deux**.

  L'**épaisseur** est proportionnelle au poids du lien, par rapport au lien le plus fort. Les liens les plus forts sont dessinés au-dessus des autres.
- **Articles** et **Similarité entre articles** : deux tables sans géométrie, avec les métadonnées de chaque article, sa communauté thématique, sa centralité et les paires d'articles similaires.

Si vous indiquez un dossier de résultats, l'extension y enregistre aussi :

| Fichier | Contenu |
|---|---|
| `scholar_atlas.gpkg` | les quatre couches ci-dessus, dans un GeoPackage |
| `grafo_artigos.graphml` | graphe article–article (similarité thématique), pour Gephi, Cytoscape ou networkx |
| `grafo_instituicoes.graphml` | graphe institution–institution, avec latitude et longitude (Gephi propose un « Geo Layout ») |
| `artigos.csv`, `semelhanca_artigos.csv` | tableaux CSV séparés par `;`, qui s'ouvrent directement dans Excel (avec virgule décimale en portugais et en français) |

Si le dossier contient déjà des résultats, rien n'est remplacé : les nouveaux fichiers reçoivent tous le même numéro (`scholar_atlas_2.gpkg`, `artigos_2.csv`…).

## Différence avec l'extension Bibliometric Analysis

[Bibliometric Analysis](https://github.com/firmanaf/BibliometricAnalysis) traite aussi des réseaux de copublication et des thèmes d'articles dans QGIS, mais part de fichiers de références (RIS ou BibTeX) et cartographie les résultats par pays. Scholar Atlas part des **PDF eux-mêmes**, place **chaque institution à son propre emplacement** et dessine sur la carte les liens entre elles. Utilisez Bibliometric Analysis pour des revues systématiques à partir d'un gestionnaire de références, et Scholar Atlas pour voir où se trouvent les institutions et comment elles sont liées.

## Installation

1. Dans QGIS : **Extensions ▸ Installer/Gérer les extensions ▸ Installer depuis un ZIP**, choisissez `scholar_atlas.zip` et cliquez sur **Installer l'extension**.
2. L'extension apparaît dans **Vecteur ▸ Scholar Atlas ▸ Scholar Atlas…** et sous forme d'icône dans la barre d'outils Vecteur.

Elle fonctionne avec QGIS 3.22 ou plus récent. Elle a été testée avec QGIS 3.34 et QGIS 4.4 (Qt6), avec la véritable API d'OpenAlex.

### Si vous aviez déjà l'extension « Réseau d'articles »

Scholar Atlas est la même extension sous un autre nom, mais QGIS la traite comme une nouvelle extension. Après avoir installé Scholar Atlas, désinstallez « Réseau d'articles » dans **Extensions ▸ Installer/Gérer les extensions ▸ Installées**, pour ne pas garder les deux. Les paramètres, la clé API et le cache sont copiés automatiquement au premier démarrage de Scholar Atlas. Les projets et résultats déjà enregistrés continuent de fonctionner.

### Langue

L'interface existe en **portugais, anglais et français**. Par défaut, elle suit la langue de QGIS ; si QGIS est dans une autre langue, elle utilise l'anglais. Pour en choisir une autre, utilisez le champ **Língua / Language / Langue** en haut de la fenêtre. Le changement est immédiat, sans redémarrer QGIS.

Les noms des couches, la légende et les noms des champs affichés par QGIS sont aussi traduits. Les noms internes des champs, les codes (`coautoria`, `tematica`, `ambas`…) et les noms des fichiers restent en portugais dans les trois langues, pour que les projets, filtres et expressions continuent à fonctionner. Les couches déjà créées gardent la langue dans laquelle elles ont été faites.

### Facultatif : meilleure lecture des PDF

L'extension fonctionne sans rien installer. Si la bibliothèque **PyMuPDF** est installée, elle détecte toutefois mieux les titres (par la taille des caractères).

- **Windows (installateur OSGeo4W ou autonome) :** ouvrez l'*OSGeo4W Shell* et exécutez `python -m pip install pymupdf`.
- **macOS / Linux :** utilisez le Python de QGIS (dans la console Python de QGIS : `import sys; print(sys.executable)`) et exécutez `<ce python> -m pip install pymupdf`.

Sans PyMuPDF, l'extension essaie dans cet ordre `pypdf` (inclus dans l'extension) et, en dernier recours, une lecture directe du PDF, qui suffit pour trouver le DOI de la plupart des articles. La fenêtre de l'extension indique les méthodes disponibles.

### Clé API d'OpenAlex (recommandée)

L'extension utilise [OpenAlex](https://openalex.org), une base de données ouverte de publications scientifiques. Elle fonctionne sans clé, mais la limite quotidienne de requêtes est alors faible. Une clé **gratuite** en donne 10 fois plus. Pour l'obtenir, créez un compte sur <https://openalex.org/signup> et copiez la clé dans *Settings ▸ API key*. Collez-la ensuite dans le champ **Clé API** de l'extension.

Chaque article demande environ 1 à 2 requêtes, plus 1 requête par tranche de 50 institutions. Les réponses sont conservées dans un cache local (`<profil QGIS>/scholar_atlas/cache_openalex.json`). Relancer le même dossier est donc presque instantané et ne consomme presque pas de requêtes. Ce qui n'a pas été trouvé, et les recherches par titre, sont redemandés après 7 jours. Pour repartir de zéro, utilisez le bouton **Supprimer les réponses enregistrées**.

## Fonctionnement

1. **Lecture des PDF.** Pour chaque PDF, l'extension cherche le DOI dans les métadonnées XMP et sur la 1re page (pas sur les suivantes, pour éviter les DOI des références). Elle recueille aussi les titres possibles, le résumé, les mots-clés et les lignes d'affiliation de la 1re page.
2. **Identification dans OpenAlex.**
   - Par le **DOI**, quand il existe. Si le titre d'OpenAlex ne correspond pas au titre lu dans le PDF, l'extension vérifie par une recherche de titre.
   - Sans DOI, par la **recherche du titre**. Jusqu'à quatre titres candidats sont essayés : les métadonnées du PDF, le texte aux plus grands caractères, la première ligne longue et le nom du fichier. Chacun est cherché de deux façons, par une recherche générale et par une recherche limitée au titre. Le résultat n'est accepté qu'avec au moins 60 % de mots en commun, et il est signalé « Identifié par le titre : à vérifier ».
   - Les fichiers en double (deux fois le même article) sont ignorés.
3. **Auteurs et institutions.** OpenAlex fournit les affiliations normalisées (avec identifiant ROR) et les coordonnées. Quand des institutions manquent, l'extension essaie de les compléter :
   - si OpenAlex n'a l'affiliation que sous forme de texte, elle cherche l'institution par son nom ;
   - si l'article n'est pas dans OpenAlex, ou n'a aucune institution, elle lit les **affiliations de la 1re page du PDF**. Dans chaque ligne, elle choisit l'organisation principale (par exemple, « Université de Montréal » plutôt que « Département de géographie ») et la cherche dans OpenAlex. Ces cas sont signalés « Affiliations lues dans le PDF : à vérifier ».
4. **Similarité thématique.** La similarité entre deux articles est la somme de deux parties, entre 0 et 1. Deux articles sont reliés quand elle atteint le seuil choisi (0,15 par défaut).
   - **TF-IDF avec cosinus (65 %).** Utilise le titre, le résumé, les mots-clés et les thèmes d'OpenAlex. Compte les mots et aussi les **expressions de deux mots** (par exemple, « remote sensing »), qui distinguent mieux les thèmes. S'il n'y a pas de résumé, utilise le texte du PDF.
   - **Profil thématique d'OpenAlex (35 %).** Compare les sujets, sous-domaines, domaines et concepts. Cette partie relie des articles sur le même thème même s'ils sont écrits dans des langues différentes. Elle ne s'applique que si les deux articles sont dans OpenAlex.

   L'option *Max. de liens par article* ne garde que les N liens les plus forts de chaque article.
5. **Liens entre institutions (comptage fractionnaire).**
   - **Copublication.** Chaque article distribue 1 point par institution. Avec k institutions, chaque paire reçoit 1/(k−1). Un article avec 2 institutions vaut 1 pour la paire ; un article avec 26 institutions vaut 0,04 par paire. Ainsi, les grands consortiums ne remplissent pas la carte de lignes.
   - **Thématique.** La similarité d'une paire d'articles est répartie entre les paires de leurs institutions, divisée par √(nombre d'institutions de X × nombre d'institutions de Y).
   - `peso` (poids) = `coautoria` + `tematica`. 
   - **Quota minimal** (0,20 par défaut). Les liens dont chaque article se répartit entre trop d'institutions ne figurent pas sur la carte. Le quota d'une paire est la somme de 1/(k−1) pour chaque article en copublication et de 1/√(nombre d'institutions de X × nombre d'institutions de Y) pour chaque paire d'articles similaires. La similarité ne compte pas ici, car le seuil la filtre déjà ; le `peso` d'un lien thématique peut donc être inférieur au quota minimal. Le résumé final indique combien de liens ont été écartés. Utilisez 0 pour les voir tous.
6. **Analyse de graphes.** Calculée en Python pur, sans bibliothèque supplémentaire.
   - **Graphe des articles** (liens de similarité) : les **communautés thématiques** sont détectées par la méthode de Louvain. Chaque communauté reçoit une étiquette composée de ses termes les plus caractéristiques.
   - **Graphe des institutions** (liens pondérés) :
     - **degré** : nombre d'institutions reliées ;
     - **force** : somme des poids ;
     - **intermédiarité** (betweenness) : à quel point l'institution sert de « pont » entre les autres, de 0 à 1 ;
     - **communauté du réseau** : communauté de Louvain dans ce graphe ;
     - **thème dominant** : la communauté thématique la plus fréquente parmi ses articles.

   Les résultats sont toujours les mêmes pour un même dossier, car le calcul est déterministe.

## La fenêtre de l'extension

- **Avant l'exécution :** quand vous choisissez le dossier, la fenêtre indique combien de PDF elle a trouvés. Le bouton **Exécuter** n'est actif que si le dossier contient des PDF.
- **Pendant l'analyse :** la fenêtre montre la barre de progression et l'étape en cours (par exemple, « Lecture de 4 sur 12 : article.pdf »). Le bouton **Annuler l'analyse** interrompt le traitement. Vous pouvez fermer la fenêtre et continuer à travailler dans QGIS, car l'analyse se poursuit en arrière-plan. Pour la suivre à nouveau, rouvrez la fenêtre depuis le menu.
- **À la fin :** la fenêtre montre un résumé et un tableau avec l'état de chaque fichier. Les cas à vérifier apparaissent en premier : « PDF illisible », « DOI avec un autre titre : à vérifier » (le DOI lu dans le PDF peut être celui d'un autre article), « Introuvable dans OpenAlex », « Pas de réponse d’OpenAlex », « Absent de la carte » (sans institutions ou sans coordonnées) et « Identifié par le titre : à vérifier ». Si la carte est vide, la fenêtre indique pourquoi et que faire. La colonne **Détail** commence par la cause, et le texte complet de la ligne choisie apparaît sous le tableau. Double-cliquez sur une ligne pour ouvrir le PDF. Après avoir choisi **Nouvelle analyse**, le bouton **Voir les résultats** revient au dernier tableau. **Afficher le journal détaillé** montre tous les messages, et **Ouvrir le dossier des résultats** ouvre le dossier où les fichiers ont été enregistrés.
- **Ce qui est envoyé :** seuls le DOI et le titre de chaque article (ou les titres possibles, y compris le nom du fichier) et, lorsqu'ils manquent, les noms des institutions lus dans le PDF ou dans OpenAlex sont envoyés à OpenAlex. Les PDF restent sur votre ordinateur. La clé API est conservée dans votre profil QGIS.

## Champs principaux

QGIS affiche le nom traduit. Dans les expressions, les filtres, les CSV et les GraphML, utilisez le nom interne.

**Institutions**

| Nom interne | Signification |
|---|---|
| `inst_id`, `ror` | identifiants OpenAlex et ROR |
| `nome`, `pais`, `cidade`, `tipo` | nom, pays, ville, type |
| `n_artigos`, `n_autores` | nombre d'articles et d'auteurs |
| `tema`, `tema_rotulo` | communauté thématique dominante : numéro et description |
| `grau`, `forca`, `intermediacao` | degré, force, intermédiarité |
| `comunidade_rede` | communauté du réseau |
| `artigos` | titres des articles |

**Liens**

| Nom interne | Signification |
|---|---|
| `nome_origem`, `nome_destino` | origine et destination |
| `tipo` | `coautoria` (copublication), `tematica` (thématique) ou `ambas` (les deux) |
| `n_coautoria`, `coautoria` | nombre d'articles en copublication et leur poids fractionnaire |
| `n_pares_tem`, `sim_max`, `sim_soma`, `tematica` | paires d'articles similaires, similarité maximale et totale, poids thématique fractionnaire |
| `peso`, `termos` | poids total, termes communs |

**Articles**

| Nom interne | Signification |
|---|---|
| `ficheiro`, `doi`, `titulo`, `ano` | fichier, DOI, titre, année |
| `fonte` | mode d'identification : `doi`, `titulo` (titre) ou `pdf` |
| `autores`, `instituicoes`, `palavras_chave`, `termos` | auteurs, institutions, mots-clés, termes caractéristiques |
| `comunidade`, `tema_rotulo` | communauté thématique : numéro et description |
| `grau`, `forca`, `intermediacao` | degré, force et intermédiarité dans le graphe de similarité |

## Conseils

- Les étiquettes avec le nom des institutions sont configurées mais désactivées. Pour les voir, faites un clic droit sur la couche et choisissez **Montrer les étiquettes**.
- Pour un fond de carte, utilisez **XYZ Tiles ▸ OpenStreetMap** dans le panneau Explorateur.
- Pour voir les institutions qui servent de pont entre les groupes, réglez dans **Symbologie** la taille selon `intermediacao`, ou triez la table d'attributs par ce champ.
- Pour voir un seul thème, filtrez la couche des institutions, par exemple avec `"tema" = 2`.
- Pour ne voir que les liens forts, filtrez la couche des liens, par exemple avec `"peso" >= 1` ou `"tipo" = 'coautoria'`.

## Limites connues

- Les PDF protégés par mot de passe ne sont pas lus. Certains PDF chiffrés sans mot de passe nécessitent PyMuPDF ; le tableau l'indique.
- Les PDF numérisés (image seule, sans texte) ne sont pas lus, car il n'y a pas d'OCR. Si le nom du fichier contient le DOI (ex. : `10.1016_j.xxx.2020.01.001.pdf`), ce DOI est utilisé.
- La lecture des affiliations dans le PDF est une heuristique. Une ligne mal coupée ou une institution au nom très générique peut donner une mauvaise correspondance. C'est pourquoi ces cas sont signalés pour vérification.
- La partie TF-IDF repose sur les mots partagés. Entre langues différentes, seul le profil thématique d'OpenAlex rapproche les articles.
- Les descriptions des thèmes utilisent les mots des articles eux-mêmes et ne sont donc pas traduites.
- Les communautés de Louvain dépendent du seuil de similarité. Avec peu d'articles, ou un seuil élevé, beaucoup d'articles restent « Sans liens thématiques ».
- L'intermédiarité est calculée sur toutes les institutions. Dans des réseaux de milliers d'institutions, cette étape peut prendre quelques minutes.

## Nouveautés de la version 1.0.0

Première version stable.

- Les résultats des analyses précédentes ne sont jamais remplacés : les nouveaux fichiers reçoivent un numéro.
- Les PDF illisibles ne sont plus comparés par leur nom de fichier, ce qui créait de faux thèmes.
- L'option « Poids minimal du lien » devient **Quota minimal du lien** et ne tient plus compte de la similarité. Les articles proches ayant plusieurs institutions ne perdent plus leurs liens thématiques.
- Ce qui n'a pas été trouvé dans OpenAlex est recherché de nouveau après 7 jours, et un bouton supprime les réponses enregistrées.
- La fenêtre s'utilise au clavier seul, les champs ont un nom pour les lecteurs d'écran et le texte complet de chaque ligne apparaît sous le tableau.
- Les CSV utilisent la virgule décimale en portugais et en français, comme l'attend Excel.
- Les PDF protégés par mot de passe sont signalés comme tels.
- Changer de langue conserve les derniers résultats, et les largeurs de colonne choisies sont conservées quand la fenêtre est redimensionnée.
- Les erreurs d'OpenAlex n'apparaissent plus comme une absence d'Internet, et une analyse annulée avant de démarrer n'apparaît plus comme un échec.

## Nouveautés de la version 0.6.3

- Nouvelle icône : un livre ouvert, un repère de carte et deux institutions reliées.

## Nouveautés de la version 0.6.2

- Les requêtes à OpenAlex passent par le réseau de QGIS et respectent le proxy défini dans les options de QGIS.
- L'extension n'exécute plus le programme externe `pdftotext` : la bibliothèque pypdf, incluse, fait ce travail.
- Corrections internes demandées par l'analyse de sécurité du dépôt d'extensions QGIS.

## Nouveautés de la version 0.6.1

- Avertit lorsque le DOI lu dans le PDF correspond à un article portant un autre titre. Auparavant, l'article apparaissait comme correct et l'avertissement ne figurait que dans le journal.
- Ce qui demande votre attention apparaît en premier, mis en évidence, et le tableau montre la cause de chaque avertissement.
- Les articles sans réponse d'OpenAlex ont leur propre état, dans la couleur d'avertissement.
- Nouveau bouton **Voir les résultats**, pour revenir à la dernière analyse.

## Nouveautés de la version 0.6.0

- L'extension inclut désormais la bibliothèque pypdf et lit davantage de PDF sans rien installer, par exemple ceux dont le texte est codé (fréquents avec Word et InDesign). Python 3.10 ou plus récent est nécessaire ; les versions de QGIS dotées d'un Python plus ancien gardent la lecture directe.

## Nouveautés de la version 0.5.3

- Lecture correcte des PDF dans QGIS pour Windows, qui ne fournit aucune bibliothèque PDF : les mots gardent leurs espaces, les PDF non compressés sont lus et les PDF avec figures ne bloquent plus l'analyse.

## Nouveautés de la version 0.5.2

- Lorsqu'il n'y a pas d'institutions à placer sur la carte, la fenêtre affiche « Analyse terminée, mais sans carte » et en explique la cause (OpenAlex désactivé, clé refusée, limite atteinte, absence de réseau, PDF illisibles).
- Les PDF illisibles ne comptent plus comme articles analysés. Les articles identifiés qui n'arrivent pas sur la carte ont leur propre état, et les institutions sans coordonnées figurent dans le résumé et dans le tableau.
- Les lignes de la carte sont désormais grises et se distinguent par le trait. Les couleurs sont réservées aux thèmes.
- Les couleurs d'erreur et d'état s'adaptent aux thèmes sombres de QGIS.

## Nouveautés de la version 0.5.1

- Licence GPL v2 ou ultérieure (fichier LICENSE), auteur et liens vers le [dépôt du code source](https://github.com/arkeos/Scholar-Atlas).

## Nouveautés de la version 0.5.0

- L'extension s'appelle désormais **Scholar Atlas** dans les trois langues (auparavant « Réseau d'articles »). Le dossier interne devient `scholar_atlas`.
- Le GeoPackage de résultats s'appelle désormais `scholar_atlas.gpkg`. Les autres fichiers gardent leur nom.
- Les paramètres, la clé API et le cache de l'ancien nom sont copiés automatiquement.
- La description explique la différence avec l'extension Bibliometric Analysis.

## Nouveautés de la version 0.4.0

- Interface, couches, légende et README en portugais, anglais et français.
- Reconnaît les résumés, mots-clés et affiliations en français, et ignore les mots courants français dans la comparaison des thèmes.
- Trouve les institutions par leurs noms dans d'autres langues (par exemple, « University of Porto » et « Universidade do Porto »).
- Un fichier de résultats impossible à enregistrer (par exemple, un CSV ouvert dans Excel) ne fait plus perdre l'analyse. Les couches sont tout de même créées et la fenêtre vous avertit.
- Quand la clé API est refusée, que la limite quotidienne est atteinte ou que la connexion échoue trois fois de suite, l'extension n'attend plus OpenAlex pour chaque article et utilise ce qu'elle a déjà enregistré.
- Les articles restés sans réponse d'OpenAlex n'apparaissent plus comme « Introuvable dans OpenAlex ».
- Les PDF sans texte (numérisés ou endommagés) apparaissent comme « PDF illisible ».
- Le double-clic dans le tableau n'ouvre plus le PDF deux fois.
- Choisir un dossier énorme ne bloque plus QGIS pendant le comptage des PDF.
- L'annulation fonctionne aussi pendant le calcul de la similarité thématique.
