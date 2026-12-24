# Libraries shipped with Scholar Atlas

## pypdf 7.4.2

Pure Python PDF reader, from https://pypi.org/project/pypdf/7.4.2/. BSD-3-Clause licence, see `pypdf/LICENSE`. Needs Python 3.10 or later.

It is an unmodified copy, except that its own `from pypdf...` imports say `from scholar_atlas.vendor.pypdf...`, so that it never clashes with another copy of pypdf in the same QGIS. To update it, replace the folder with the one in the new wheel, add the licence, and run:

    grep -rlE '^\s*from pypdf' pypdf --include=*.py | xargs sed -i -E 's/^(\s*)from pypdf([. ])/\1from scholar_atlas.vendor.pypdf\2/'
