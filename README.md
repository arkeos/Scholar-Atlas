# Scholar Atlas

QGIS plugin that reads a folder of scientific articles in PDF, identifies them in [OpenAlex](https://openalex.org), and maps the authors' institutions and the links between them, by co-authorship and by thematic similarity.

Full documentation: [English](scholar_atlas/README.en.md) · [Português](scholar_atlas/README.md) · [Français](scholar_atlas/README.fr.md)

![Institutions drawn as coloured points, joined by curved lines](docs/mapa_exemplo.png)

*Example result, with the interface in Portuguese. Point colours show the theme; solid lines are co-authorship, dashed lines are thematic similarity, and near-black lines are both.*

## What it does

- Starts from the PDFs themselves, with no reference manager or RIS/BibTeX file needed
- Finds each article by its DOI or title, and warns you when a match needs checking
- Places each institution at its own location, sized by number of articles and coloured by theme
- Computes network measures: degree, strength, betweenness and Louvain communities
- Saves the results as GeoPackage, CSV and GraphML (for Gephi, Cytoscape or networkx)
- Works in English, Portuguese and French

## Installation

Requires QGIS 3.22 or later. No extra Python libraries are needed.

1. Download `scholar_atlas.zip` from the [latest release](https://github.com/arkeos/Scholar-Atlas/releases/latest).
2. In QGIS, choose **Plugins ▸ Manage and Install Plugins ▸ Install from ZIP** and select the file.
3. Open the plugin from **Vector ▸ Scholar Atlas**.

## Getting started

1. Choose a folder with articles in PDF and click **Run**.
2. Check the results table. Files that need attention come first.
3. Explore the new layers on the map. For a background map, add **XYZ Tiles ▸ OpenStreetMap** from the Browser panel.

![Results window, with the status of each PDF](docs/janela_resultados_en.png)

A free [OpenAlex API key](https://openalex.org/signup) is optional, but it raises the daily request limit.

## Privacy

The PDFs stay on your computer. Only DOIs, titles (which may include the file name) and, when they are missing, institution names are sent to OpenAlex.

## Limitations

The plugin is marked as experimental. Scanned PDFs without text are not read, and affiliations taken from the PDF text should be checked. See the [full list](scholar_atlas/README.en.md#known-limitations-prototype).

## Problems and suggestions

Please use the [issue tracker](https://github.com/arkeos/Scholar-Atlas/issues).

## Licence

Copyright (C) 2026 Antonio Jorge Costa. Scholar Atlas is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License, version 2 or (at your option) any later version. See [LICENSE](LICENSE).
