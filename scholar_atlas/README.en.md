# Scholar Atlas: QGIS plugin (version 1.0.0)

*[Português](README.md) · [Français](README.fr.md)*

The plugin takes a folder of scientific articles in PDF and creates in QGIS:

- **Institutions**: a point layer with the authors' institutions, georeferenced.
  - The **size** of the point is proportional to the number of articles.
  - The **colour** shows the institution's dominant **thematic community**. The legend describes the theme in words (for example, "Theme 2: remote sensing, earth observation").
- **Links between institutions**: a layer of **curved lines**, in grey so that they are not confused with the theme colours. The line style shows the type of link:
  - solid grey for **co-authorship** (authors from both institutions sign the same article);
  - dashed for **thematic similarity** (articles from the two institutions deal with similar themes);
  - solid, almost black, when there are **both**.

  The **width** is proportional to the link's weight, relative to the strongest link. The strongest links are drawn on top.
- **Articles** and **Similarity between articles**: two tables without geometry, with each article's metadata, thematic community and centrality, and the pairs of similar articles.

If you choose a results folder, the plugin also saves there:

| File | Content |
|---|---|
| `scholar_atlas.gpkg` | the four layers above, in a GeoPackage |
| `grafo_artigos.graphml` | article–article graph (thematic similarity), for Gephi, Cytoscape or networkx |
| `grafo_instituicoes.graphml` | institution–institution graph, with latitude and longitude (Gephi has a "Geo Layout") |
| `artigos.csv`, `semelhanca_artigos.csv` | CSV tables separated by `;` (with a decimal comma in Portuguese and French, as Excel expects) |

If the folder already has results, nothing is replaced: the new files all get the same number (`scholar_atlas_2.gpkg`, `artigos_2.csv`…).

## How it differs from the Bibliometric Analysis plugin

[Bibliometric Analysis](https://github.com/firmanaf/BibliometricAnalysis) also deals with co-authorship networks and article themes in QGIS, but it starts from reference files (RIS or BibTeX) and maps results by country. Scholar Atlas starts from the **PDFs themselves**, places **each institution at its own location** and draws the links between them on the map. Use Bibliometric Analysis for systematic reviews from a reference manager, and Scholar Atlas to see where the institutions are and how they are linked.

## Installation

1. In QGIS: **Plugins ▸ Manage and Install Plugins ▸ Install from ZIP**, choose `scholar_atlas.zip` and click **Install Plugin**.
2. The plugin appears under **Vector ▸ Scholar Atlas ▸ Scholar Atlas…** and as an icon on the Vector toolbar.

It works with QGIS 3.22 or later. It was tested on QGIS 3.34 and QGIS 4.4 (Qt6), with the real OpenAlex API.

### If you already had the "Article Network" plugin

Scholar Atlas is the same plugin under another name, but QGIS treats it as a new one. After installing Scholar Atlas, uninstall "Article Network" in **Plugins ▸ Manage and Install Plugins ▸ Installed**, so that you do not keep both. The settings, the API key and the cache are copied automatically the first time Scholar Atlas starts. Projects and results already saved keep working.

### Language

The interface is available in **Portuguese, English and French**. By default it follows the QGIS language; if QGIS is in any other language, it uses English. To choose another, use the **Língua / Language / Langue** field at the top of the window. The change is immediate, with no need to restart QGIS.

Layer names, the legend and the field names shown by QGIS are translated too. Internal field names, codes (`coautoria`, `tematica`, `ambas`…) and file names are in Portuguese in all three languages, so that projects, filters and expressions keep working. Layers already created stay in the language they were made in.

### Optional: better PDF reading

The plugin works without installing anything. If the **PyMuPDF** library is installed, however, it detects titles better (by font size).

- **Windows (OSGeo4W or standalone installer):** open the *OSGeo4W Shell* and run `python -m pip install pymupdf`.
- **macOS / Linux:** use the Python that QGIS uses (in the QGIS Python Console: `import sys; print(sys.executable)`) and run `<that python> -m pip install pymupdf`.

Without PyMuPDF, the plugin tries, in this order, `pypdf` (included in the plugin) and, as a last resort, a direct reading of the PDF, which is enough to find the DOI in most articles. The plugin window shows which methods are available.

### OpenAlex API key (recommended)

The plugin uses [OpenAlex](https://openalex.org), an open database of scientific publications. It works without a key, but the daily request limit is then small. A **free** key gives 10 times more. To get one, create an account at <https://openalex.org/signup> and copy the key from *Settings ▸ API key*. Then paste it into the plugin's **API key** field.

Each article needs about 1 to 2 requests, plus 1 request for every 50 institutions. Responses are kept in a local cache (`<QGIS profile>/scholar_atlas/cache_openalex.json`), so running the same folder again is almost instant and uses hardly any requests. Anything not found, and title searches, are requested again after 7 days. To start from scratch, use the **Delete stored responses** button.

## How it works

1. **Reading the PDFs.** For each PDF, the plugin looks for the DOI in the XMP metadata and on the first page (not on later pages, to avoid picking up DOIs from the references). It also collects possible titles, the abstract, the keywords and the affiliation lines on the first page.
2. **Identification in OpenAlex.**
   - By **DOI**, when there is one. If the OpenAlex title does not match the title read from the PDF, the plugin checks with a title search.
   - Without a DOI, by **title search**. Up to four candidate titles are tried: the PDF metadata, the text in the largest font, the first long line and the file name. Each is searched in two ways, with a general search and a title-only search. A result is accepted only with at least 60% of words in common, and is marked "Identified by title: please check".
   - Duplicate files (the same article twice) are ignored.
3. **Authors and institutions.** OpenAlex provides normalised affiliations (with ROR identifiers) and the coordinates. When institutions are missing, the plugin tries to complete them:
   - if OpenAlex has the affiliation only as text, it searches for the institution by name;
   - if the article is not in OpenAlex, or has no institutions, it reads the **affiliations on the first page of the PDF**. From each line it picks the main organisation (for example, "University of Porto" rather than "Department of Geography") and searches for it in OpenAlex. These cases are marked "Affiliations read from the PDF: please check".
4. **Thematic similarity.** The similarity between two articles is the sum of two parts, from 0 to 1. Two articles are linked when it reaches the chosen threshold (0.15 by default).
   - **TF-IDF with cosine (65%).** Uses the title, abstract, keywords and OpenAlex themes. It counts words and also **two-word expressions** (for example, "remote sensing"), which separate themes better. If there is no abstract, it uses the PDF text.
   - **OpenAlex thematic profile (35%).** Compares topics, subfields, fields and concepts. This part links articles on the same theme even when they are written in different languages. It applies only when both articles are in OpenAlex.

   The *Max. links per article* option keeps only the N strongest links of each article.
5. **Links between institutions (fractional counting).**
   - **Co-authorship.** Each article gives 1 point per institution. With k institutions, each pair gets 1/(k−1). An article with 2 institutions is worth 1 to the pair; one with 26 institutions is worth 0.04 per pair. This way, large consortia do not fill the map with lines.
   - **Thematic.** The similarity of a pair of articles is shared among the pairs of their institutions, divided by √(no. of institutions of X × no. of institutions of Y).
   - `peso` (weight) = `coautoria` + `tematica`. 
   - **Minimum share** (0.20 by default). Links in which each article is spread over too many institutions are left off the map. The share of a pair is the sum of 1/(k−1) for each co-authored article and of 1/√(no. of institutions of X × no. of institutions of Y) for each pair of similar articles. Similarity does not count here, because the threshold already filters it; the `peso` of a thematic link can therefore be lower than the minimum share. The final summary says how many links were left out. Use 0 to see them all.
6. **Graph analysis.** Computed in pure Python, with no extra libraries.
   - **Article graph** (similarity links): **thematic communities** are detected with the Louvain method. Each community gets a label made of its most characteristic terms.
   - **Institution graph** (weighted links):
     - **degree**: number of linked institutions;
     - **strength**: sum of the weights;
     - **betweenness**: how much the institution acts as a "bridge" between the others, from 0 to 1;
     - **network community**: Louvain community in this graph;
     - **dominant theme**: the most frequent thematic community among its articles.

   Results are always the same for the same folder, because the computation is deterministic.

## The plugin window

- **Before running:** when you choose the folder, the window shows how many PDFs it found. The **Run** button is enabled only when the folder has PDFs.
- **During the analysis:** the window shows the progress bar and the current step (for example, "Reading 4 of 12: article.pdf"). The **Cancel analysis** button stops the processing. You can close the window and keep working in QGIS, because the analysis continues in the background. To follow it again, reopen the window from the menu.
- **At the end:** the window shows a summary and a table with the status of each file. The cases that need attention come first: "Unreadable PDF", "DOI has another title: please check" (the DOI read in the PDF may belong to another article), "Not found in OpenAlex", "No response from OpenAlex", "Not on the map" (no institutions or no coordinates) and "Identified by title: please check". If the map is empty, the window says why and what to do. The **Detail** column starts with the cause, and the full text of the selected row appears below the table. Double-click a row to open the PDF. After choosing **New analysis**, the **View results** button goes back to the last table. **Show detailed log** shows all messages, and **Open results folder** opens the folder where the files were saved.
- **What is sent:** only the DOI and title of each article (or the possible titles, including the file name) and, when they are missing, the names of the institutions read from the PDF or from OpenAlex go to OpenAlex. The PDFs stay on your computer. The API key is stored in your QGIS profile.

## Main fields

QGIS shows the translated name. In expressions, filters, CSV and GraphML, use the internal name.

**Institutions**

| Internal name | Meaning |
|---|---|
| `inst_id`, `ror` | OpenAlex and ROR identifiers |
| `nome`, `pais`, `cidade`, `tipo` | name, country, city, type |
| `n_artigos`, `n_autores` | number of articles and of authors |
| `tema`, `tema_rotulo` | dominant thematic community: number and description |
| `grau`, `forca`, `intermediacao` | degree, strength, betweenness |
| `comunidade_rede` | network community |
| `artigos` | article titles |

**Links**

| Internal name | Meaning |
|---|---|
| `nome_origem`, `nome_destino` | origin and destination |
| `tipo` | `coautoria` (co-authorship), `tematica` (thematic) or `ambas` (both) |
| `n_coautoria`, `coautoria` | number of co-authored articles, and their fractional weight |
| `n_pares_tem`, `sim_max`, `sim_soma`, `tematica` | pairs of similar articles, maximum and total similarity, fractional thematic weight |
| `peso`, `termos` | total weight, shared terms |

**Articles**

| Internal name | Meaning |
|---|---|
| `ficheiro`, `doi`, `titulo`, `ano` | file, DOI, title, year |
| `fonte` | how it was identified: `doi`, `titulo` (title) or `pdf` |
| `autores`, `instituicoes`, `palavras_chave`, `termos` | authors, institutions, keywords, characteristic terms |
| `comunidade`, `tema_rotulo` | thematic community: number and description |
| `grau`, `forca`, `intermediacao` | degree, strength and betweenness in the similarity graph |

## Tips

- Labels with the institution names are set up but turned off. To see them, right-click the layer and choose **Show Labels**.
- For a background map, use **XYZ Tiles ▸ OpenStreetMap** in the Browser panel.
- To see the institutions that act as bridges between groups, set the size by `intermediacao` in **Symbology**, or sort the attribute table by that field.
- To see a single theme, filter the institutions layer, for example with `"tema" = 2`.
- To see only the strong links, filter the links layer, for example with `"peso" >= 1` or `"tipo" = 'coautoria'`.

## Known limitations

- Password-protected PDFs are not read. Some PDFs encrypted without a password need PyMuPDF; the table says when that is the case.
- Scanned PDFs (image only, no text) are not read, because there is no OCR. If the file name contains the DOI (e.g. `10.1016_j.xxx.2020.01.001.pdf`), that DOI is used.
- Reading affiliations from the PDF is a heuristic. A badly broken line or an institution with a very generic name can give a wrong match. That is why these cases are marked for checking.
- The TF-IDF part relies on shared words. Between different languages, only the OpenAlex thematic profile brings articles together.
- Theme descriptions use words from the articles themselves, so they are not translated.
- Louvain communities depend on the similarity threshold. With few articles, or a high threshold, many articles end up with "No thematic links".
- Betweenness is computed over all institutions. In networks with thousands of institutions, this step can take a few minutes.

## What is new in 1.0.0

First stable version.

- Results of earlier analyses are never replaced: the new files get a number.
- Unreadable PDFs are no longer compared by their file names, which created false themes.
- The "Minimum link weight" option is now **Minimum link share** and no longer counts similarity. Similar articles with several institutions no longer lose their thematic links.
- Anything not found in OpenAlex is looked up again after 7 days, and a button deletes the stored responses.
- The window can be used with the keyboard alone, fields have names for screen readers, and the full text of each row appears below the table.
- CSV files use a decimal comma in Portuguese and French, as Excel expects.
- Password-protected PDFs are reported as such.
- Changing the language keeps the last results, and the column widths you choose are kept when the window is resized.
- OpenAlex errors no longer appear as a missing Internet connection, and an analysis cancelled before it starts no longer appears as failed.

## What is new in 0.6.3

- New icon: an open book, a map marker and two linked institutions.

## What is new in 0.6.2

- Requests to OpenAlex go through the QGIS network and respect the proxy set in the QGIS options.
- The plugin no longer runs the external program `pdftotext`: the included pypdf library does that work.
- Internal fixes requested by the security scan of the QGIS plugin repository.

## What is new in 0.6.1

- Warns when the DOI read in the PDF belongs to an article with a different title. Before, the article was shown as correct and the warning was only in the log.
- What needs attention comes first, highlighted, and the table shows the cause of each warning.
- Articles with no response from OpenAlex have their own status, in the warning colour.
- New **View results** button, to go back to the last analysis.

## What is new in 0.6.0

- The plugin now includes the pypdf library and reads more PDFs with nothing to install, such as those that store their text in coded form (common in Word and InDesign). It needs Python 3.10 or later; QGIS versions with an older Python keep using the direct reading.

## What is new in 0.5.3

- PDFs are read properly in QGIS for Windows, which has no PDF library: words keep their spaces, uncompressed PDFs are readable, and PDFs with figures no longer stall the analysis.

## What is new in 0.5.2

- When there are no institutions to put on the map, the window says "Analysis complete, but there is no map" and explains the cause (OpenAlex turned off, key refused, limit reached, no network, unreadable PDFs).
- Unreadable PDFs no longer count as analysed articles. Identified articles that do not reach the map have their own status, and institutions without coordinates appear in the summary and in the table.
- The lines on the map are now grey and told apart by line style. Colours are reserved for the themes.
- Error and status colours adapt to the dark QGIS themes.

## What is new in 0.5.1

- GPL v2 or later licence (LICENSE file), author and links to the [source code repository](https://github.com/arkeos/Scholar-Atlas).

## What is new in 0.5.0

- The plugin is now called **Scholar Atlas** in all three languages (previously "Article Network"). The internal folder is now `scholar_atlas`.
- The results GeoPackage is now called `scholar_atlas.gpkg`. The other files keep their names.
- The settings, API key and cache stored under the old name are copied automatically.
- The description explains how it differs from the Bibliometric Analysis plugin.

## What is new in 0.4.0

- Interface, layers, legend and README in Portuguese, English and French.
- Recognises abstracts, keywords and affiliations in French, and ignores common French words when comparing themes.
- Finds institutions by their names in other languages (for example, "University of Porto" and "Universidade do Porto").
- A results file that cannot be saved (for example, a CSV open in Excel) no longer loses the analysis. The layers are still created and the window warns you.
- When the API key is refused, the daily limit runs out or the connection fails three times in a row, the plugin stops waiting for OpenAlex on every article and uses what it already has stored.
- Articles that got no response from OpenAlex are no longer shown as "Not found in OpenAlex".
- PDFs without text (scanned or damaged) are shown as "Unreadable PDF".
- Double-clicking the table no longer opens the PDF twice.
- Choosing a huge folder no longer freezes QGIS while the PDFs are counted.
- Cancelling also works while thematic similarity is being computed.
