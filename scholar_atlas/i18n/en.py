# -*- coding: utf-8 -*-
"""Textos em inglês. A chave é o texto português usado no código."""

STRINGS = {
    'Scholar Atlas: a analisar PDFs':
        'Scholar Atlas: analysing PDFs',
    'Mapa e grafo de artigos científicos e instituições':
        'Map and graph of scientific articles and institutions',
    'Não foi possível gravar %s: %s':
        'Could not save %s: %s',
    'Início da análise: %s':
        'Analysis started: %s',
    'Não foram encontrados PDFs na pasta.':
        'No PDFs were found in the folder.',
    'Concluído: %s':
        'Finished: %s',
    '%s. No mapa: %s e %s.':
        '%s. On the map: %s and %s.',
    '%d comunidade temática (cores dos pontos).':
        '%d thematic community (point colours).',
    '%d comunidades temáticas (cores dos pontos).':
        '%d thematic communities (point colours).',
    '%d ficheiro precisa de atenção (ver tabela).':
        '%d file needs attention (see table).',
    '%d ficheiros precisam de atenção (ver tabela).':
        '%d files need attention (see table).',
    'Alguns resultados não foram gravados: veja o registo detalhado.':
        'Some results were not saved: see the detailed log.',
    'A gravar os resultados':
        'Saving the results',
    'A análise falhou. Veja os detalhes na janela do plugin.':
        'The analysis failed. See the details in the plugin window.',
    'Erro ao criar as camadas.':
        'Error creating the layers.',
    'Erro ao criar as camadas. Veja os detalhes na janela do plugin.':
        'Error creating the layers. See the details in the plugin window.',
    '%d artigo analisado':
        '%d article analysed',
    '%d artigos analisados':
        '%d articles analysed',
    '%d instituição':
        '%d institution',
    '%d instituições':
        '%d institutions',
    '%d ligação':
        '%d link',
    '%d ligações':
        '%d links',
    'Análise cancelada.':
        'Analysis cancelled.',
    'Erro desconhecido':
        'Unknown error',
    'Gravado: %s':
        'Saved: %s',
    'GeoPackage não gravado; as camadas ficam só em memória: %s':
        'GeoPackage not saved; the layers are kept in memory only: %s',
    'Escolha uma pasta com artigos em PDF. O plugin identifica cada artigo, localiza '
    'as instituições dos autores e desenha no mapa as ligações entre elas, por '
    'coautoria e por semelhança de tema.':
        'Choose a folder with articles in PDF. The plugin identifies each article, '
        "locates the authors' institutions and draws the links between them on the map, "
        'by co-authorship and by thematic similarity.',
    'Automática (a do QGIS)':
        'Automatic (same as QGIS)',
    '1. Artigos':
        '1. Articles',
    'Pasta com os artigos em PDF':
        'Folder with the articles in PDF',
    '&Pasta com os PDFs:':
        '&PDF folder:',
    'Incluir &subpastas':
        'Include &subfolders',
    'PDFs encontrados na pasta':
        'PDFs found in the folder',
    '2. Identificação dos artigos (OpenAlex)':
        '2. Article identification (OpenAlex)',
    'Consultar o &OpenAlex (precisa de Internet)':
        'Query &OpenAlex (requires Internet)',
    'opcional, mas recomendada':
        'optional, but recommended',
    'Chave da API do OpenAlex':
        'OpenAlex API key',
    'Mostrar':
        'Show',
    'Mostrar a chave':
        'Show the key',
    '&Chave da API:':
        'API &key:',
    '3. Opções':
        '3. Options',
    'Semelhança &mínima:':
        '&Minimum similarity:',
    'sem limite':
        'no limit',
    'Máx. &ligações por artigo:':
        'Max. &links per article:',
    'Pasta para gravar os resultados':
        'Folder for saving the results',
    'Pasta de &resultados:':
        '&Results folder:',
    'Leitura de PDF: %s.':
        'PDF reading: %s.',
    'Análise':
        'Analysis',
    'Estado da análise':
        'Analysis status',
    'Progresso da análise':
        'Analysis progress',
    'Resultado de cada ficheiro':
        'Result for each file',
    'Duplo clique ou Enter numa linha para abrir o PDF':
        'Double-click a row or press Enter to open the PDF',
    'Mostrar registo detalhado':
        'Show detailed log',
    'Registo detalhado':
        'Detailed log',
    'Abrir pasta de resultados':
        'Open results folder',
    'Nova análise':
        'New analysis',
    'Voltar às opções para correr de novo':
        'Go back to the options to run again',
    'Cancelar análise':
        'Cancel analysis',
    'Executar':
        'Run',
    'Fechar':
        'Close',
    'A cancelar…':
        'Cancelling…',
    'A iniciar…':
        'Starting…',
    'Pode fechar esta janela e continuar a usar o QGIS: a análise continua em segundo'
    ' plano. Para a acompanhar, volte a abri-la pelo menu Vetor ▸ Scholar Atlas.':
        'You can close this window and keep using QGIS: the analysis continues in the '
        'background. To follow it, reopen the window from the menu Vector ▸ Scholar '
        'Atlas.',
    'Só são enviados o DOI, o título e, quando faltam, os nomes das instituições de '
    'cada artigo: os PDFs não saem do seu computador. Sem o OpenAlex não há autores '
    'nem instituições, e por isso não há mapa, só a análise temática.':
        'Only the DOI, the title and, when missing, the names of the institutions of each'
        ' article are sent: the PDFs never leave your computer. Without OpenAlex there '
        'are no authors or institutions, and therefore no map, only the thematic '
        'analysis.',
    'Sem chave funciona, mas o limite diário de pedidos é baixo. <a href="%s">Criar '
    'uma chave gratuita</a>. A chave fica guardada no seu perfil do QGIS.':
        'It works without a key, but the daily request limit is low. <a href="%s">Create '
        'a free key</a>. The key is stored in your QGIS profile.',
    'Opcional. Grava um GeoPackage, os grafos para o Gephi e tabelas CSV. Sem pasta, '
    'as camadas ficam só em memória e perdem-se quando fechar o QGIS.':
        'Optional. Saves a GeoPackage, the graphs for Gephi and CSV tables. Without a '
        'folder, the layers exist only in memory and are lost when you close QGIS.',
    'Para detetar melhor os títulos, instale o PyMuPDF (ver README).':
        'To detect titles better, install PyMuPDF (see README).',
    'Estado':
        'Status',
    'Ficheiro':
        'File',
    'Título':
        'Title',
    'Detalhe':
        'Detail',
    'Esconder registo detalhado':
        'Hide detailed log',
    'Escolha a pasta onde estão os artigos.':
        'Choose the folder where the articles are.',
    'Esta pasta não existe.':
        'This folder does not exist.',
    '<b>Análise concluída.</b> As camadas foram adicionadas ao projeto, no grupo '
    '"Scholar Atlas".':
        '<b>Analysis complete.</b> The layers were added to the project, in the group '
        '"Scholar Atlas".',
    'De 0 a 1 (por defeito %s). Um valor mais baixo cria mais ligações temáticas; um '
    'mais alto só liga artigos muito parecidos.':
        'From 0 to 1 (default %s). A lower value creates more thematic links; a higher '
        'one links only very similar articles.',
    'Análise cancelada. Nada foi adicionado ao projeto.':
        'Analysis cancelled. Nothing was added to the project.',
    '<b style="color:%s">A análise falhou.</b> Veja o registo detalhado abaixo.':
        '<b style="color:%s">The analysis failed.</b> See the detailed log below.',
    'Não foi possível ler a pasta: %s':
        'Could not read the folder: %s',
    'Pasta muito grande: %d PDFs encontrados até agora. A contagem termina durante a '
    'análise.':
        'Very large folder: %d PDFs found so far. Counting will finish during the '
        'analysis.',
    '%d PDF encontrado.':
        '%d PDF found.',
    '%d PDFs encontrados.':
        '%d PDFs found.',
    'Não foi possível criar a pasta de resultados: %s':
        'Could not create the results folder: %s',
    'Não há PDFs nesta pasta.':
        'There are no PDFs in this folder.',
    'Não há PDFs nesta pasta (experimente incluir as subpastas).':
        'There are no PDFs in this folder (try including subfolders).',
    'ID OpenAlex':
        'OpenAlex ID',
    'Nome':
        'Name',
    'País':
        'Country',
    'Cidade':
        'City',
    'Tipo':
        'Type',
    'N.º de artigos':
        'No. of articles',
    'N.º de autores':
        'No. of authors',
    'Tema':
        'Theme',
    'Descrição do tema':
        'Theme description',
    'Grau':
        'Degree',
    'Força':
        'Strength',
    'Intermediação':
        'Betweenness',
    'Comunidade de rede':
        'Network community',
    'Artigos':
        'Articles',
    'Origem (ID)':
        'Origin (ID)',
    'Destino (ID)':
        'Destination (ID)',
    'Origem':
        'Origin',
    'Destino':
        'Destination',
    'Artigos em coautoria':
        'Co-authored articles',
    'Peso da coautoria':
        'Co-authorship weight',
    'Pares de artigos semelhantes':
        'Pairs of similar articles',
    'Semelhança máxima':
        'Maximum similarity',
    'Soma das semelhanças':
        'Sum of similarities',
    'Peso temático':
        'Thematic weight',
    'Peso':
        'Weight',
    'Termos':
        'Terms',
    'ID do artigo':
        'Article ID',
    'Ano':
        'Year',
    'Fonte':
        'Source',
    'Autores':
        'Authors',
    'Instituições':
        'Institutions',
    'Palavras-chave':
        'Keywords',
    'Comunidade temática':
        'Thematic community',
    'Título de origem':
        'Origin title',
    'Título de destino':
        'Destination title',
    'Semelhança':
        'Similarity',
    'Termos comuns':
        'Shared terms',
    'Ligações entre instituições':
        'Links between institutions',
    'Semelhança entre artigos':
        'Similarity between articles',
    'Coautoria':
        'Co-authorship',
    'Semelhança temática':
        'Thematic similarity',
    'Coautoria e temática':
        'Co-authorship and thematic',
    'Tema %d: %s (outros temas)':
        'Theme %d: %s (other themes)',
    'Tema %d: %s':
        'Theme %d: %s',
    'Erro ao gravar %s: %s':
        'Error saving %s: %s',
    'Limite de pedidos do OpenAlex esgotado (HTTP 429): tente mais tarde ou use uma '
    'chave da API':
        'OpenAlex request limit reached (HTTP 429): try again later or use an API key',
    'HTTP %s em %s':
        'HTTP %s at %s',
    'Não foi possível gravar a cache: %s':
        'Could not save the cache: %s',
    'O OpenAlex recusou o pedido (HTTP %s): confirme a chave da API':
        'OpenAlex refused the request (HTTP %s): check the API key',
    'Erro de rede: %s':
        'Network error: %s',
    'Resposta inválida (não é JSON) em %s':
        'Invalid response (not JSON) at %s',
    'PDF sem texto legível (digitalizado ou danificado)':
        'PDF with no readable text (scanned or damaged)',
    'nenhum método de leitura disponível':
        'no reading method available',
    'análise do texto: %s':
        'text analysis: %s',
    '%s: sem texto':
        '%s: no text',
    'Sem ligações temáticas':
        'No thematic links',
    'A obter a localização das instituições':
        'Getting the location of the institutions',
    'A calcular a semelhança temática':
        'Computing thematic similarity',
    'A calcular a centralidade e as comunidades':
        'Computing centrality and communities',
    'Identificado pelo DOI':
        'Identified by DOI',
    'Identificado pelo título: confirme':
        'Identified by title: please check',
    'Afiliações lidas do PDF: confirme':
        'Affiliations read from the PDF: please check',
    'Não encontrado no OpenAlex':
        'Not found in OpenAlex',
    'PDF ilegível':
        'Unreadable PDF',
    'Duplicado (ignorado)':
        'Duplicate (ignored)',
    'Só texto do PDF':
        'PDF text only',
    'Pares de artigos com semelhança a partir de %s: %d':
        'Pairs of articles with similarity of %s or more: %d',
    'O OpenAlex deixa de ser consultado nesta análise: os restantes artigos usam só '
    'as respostas já guardadas e o texto dos PDFs.':
        'OpenAlex will no longer be queried in this analysis: the remaining articles use '
        'only the responses already stored and the text of the PDFs.',
    'A ler %d de %d: %s':
        'Reading %d of %d: %s',
    'Instituição sem coordenadas: %s':
        'Institution without coordinates: %s',
    'Autores (afiliações lidas no PDF)':
        'Authors (affiliations read from the PDF)',
    '[%s] não foi possível ler o PDF: %s':
        '[%s] could not read the PDF: %s',
    'Encontrado por semelhança de título':
        'Found by title similarity',
    '[%s] duplicado de %s, ignorado':
        '[%s] duplicate of %s, ignored',
    '[%s] sem correspondência no OpenAlex':
        '[%s] no match in OpenAlex',
    'OpenAlex desligado':
        'OpenAlex turned off',
    '%s: %s':
        '%s: %s',
    'afiliações completadas pelo texto':
        'affiliations completed from the text',
    'Erro ao obter as coordenadas das instituições: %s':
        'Error getting the coordinates of the institutions: %s',
    '[%s] erro no OpenAlex: %s':
        '[%s] OpenAlex error: %s',
    'Mesmo artigo que %s':
        'Same article as %s',
    '%d autor':
        '%d author',
    '%d autores':
        '%d authors',
    'Sem resposta do OpenAlex':
        'No response from OpenAlex',
    'Só entra na análise temática (sem mapa)':
        'Used only in the thematic analysis (no map)',
    '[%s] erro ao procurar afiliações: %s':
        '[%s] error looking up affiliations: %s',
    '%d instituição encontrada pelo nome':
        '%d institution found by name',
    '%d instituições encontradas pelo nome':
        '%d institutions found by name',
    '[%s] DOI %s não encontrado no OpenAlex':
        '[%s] DOI %s not found in OpenAlex',
    '%d instituição obtida do texto do PDF':
        '%d institution obtained from the PDF text',
    '%d instituições obtidas do texto do PDF':
        '%d institutions obtained from the PDF text',
    '%d instituição obtida das afiliações em texto do OpenAlex':
        '%d institution obtained from the affiliation text in OpenAlex',
    '%d instituições obtidas das afiliações em texto do OpenAlex':
        '%d institutions obtained from the affiliation text in OpenAlex',
    '[%s] o DOI %s não corresponde ao título do PDF; usado o artigo encontrado pelo '
    'título':
        '[%s] DOI %s does not match the title in the PDF; using the article found by '
        'title',
    '[%s] atenção: o título do OpenAlex ("%s") difere do título lido no PDF':
        '[%s] warning: the OpenAlex title ("%s") differs from the title read in the PDF',
    '[%s] identificado pelo título (confirme): "%s"':
        '[%s] identified by title (please check): "%s"',
    'leitura direta':
        'direct reading',
    'sem instituições conhecidas':
        'no known institutions',
    'não foi possível obter as coordenadas das instituições':
        'the coordinates of the institutions could not be obtained',
    'sem coordenadas: %s':
        'no coordinates: %s',
    'Análise concluída, mas sem mapa.':
        'Analysis complete, but there is no map.',
    'As tabelas dos artigos foram adicionadas ao projeto, no grupo "Scholar Atlas".':
        'The article tables were added to the project, in the group "Scholar Atlas".',
    'O OpenAlex está desligado, e sem ele não há instituições para localizar. Para ter '
    'mapa, ative-o e analise de novo.':
        'OpenAlex is turned off, and without it there are no institutions to locate. To get a'
        ' map, turn it on and run the analysis again.',
    'O OpenAlex recusou o pedido. Confirme a chave da API e analise de novo.':
        'OpenAlex refused the request. Check the API key and run the analysis again.',
    'O limite diário de pedidos do OpenAlex esgotou-se. Tente mais tarde ou use uma chave'
    ' da API.':
        'The daily OpenAlex request limit has been reached. Try again later or use an API '
        'key.',
    'O OpenAlex não respondeu. Confirme a ligação à Internet e analise de novo.':
        'OpenAlex did not respond. Check your Internet connection and run the analysis again.',
    'Não foram encontradas instituições com localização para estes artigos. Veja o '
    'detalhe de cada ficheiro na tabela.':
        'No institutions with a location were found for these articles. See the details of '
        'each file in the table.',
    '%d instituição sem coordenadas ficou fora do mapa.':
        '%d institution without coordinates was left off the map.',
    '%d instituições sem coordenadas ficaram fora do mapa.':
        '%d institutions without coordinates were left off the map.',
    '%d PDF não pôde ser lido.':
        '%d PDF could not be read.',
    '%d PDFs não puderam ser lidos.':
        '%d PDFs could not be read.',
    'Fora do mapa':
        'Not on the map',
    'DOI com outro título: confirme':
        'DOI has another title: please check',
    'título no PDF: %s':
        'title in the PDF: %s',
    'Ver resultados':
        'View results',
    'Voltar aos resultados da última análise':
        'Go back to the results of the last analysis',
    '&Quota mínima da ligação:':
        'Mi&nimum link share:',
    'Por defeito %s. Cada artigo reparte 1 ponto pelas suas instituições: com '
    '2, o par recebe 1; com 10, cada par recebe 1/9. Assim, os grandes '
    'consórcios não enchem o mapa de linhas. A semelhança não conta aqui, '
    'porque tem a sua própria opção. Use 0 para ver todas as ligações.':
        'Default %s. Each article shares 1 point among its institutions: with '
        '2, the pair gets 1; with 10, each pair gets 1/9. This way, large '
        'consortia do not fill the map with lines. Similarity does not count '
        'here, because it has its own option. Use 0 to see all links.',
    '%d ligação abaixo da quota mínima não foi incluída.':
        '%d link below the minimum share was left out.',
    '%d ligações abaixo da quota mínima não foram incluídas.':
        '%d links below the minimum share were left out.',
    'Ligações com quota inferior a %s, não incluídas: %d':
        'Links with a share below %s, left out: %d',
    'Nenhum dos PDFs tem texto legível (digitalizados, danificados ou '
    'protegidos).':
        'None of the PDFs has readable text (scanned, damaged or protected).',
    'Houve erros ao consultar o OpenAlex: veja o registo detalhado.':
        'There were errors querying OpenAlex: see the detailed log.',
    'O OpenAlex respondeu com um erro. Tente mais tarde; o registo detalhado '
    'mostra a resposta.':
        'OpenAlex answered with an error. Try again later; the detailed log '
        'shows the answer.',
    'A pasta já tinha resultados, que foram mantidos: os ficheiros novos '
    'terminam em "%s".':
        'The folder already had results, which were kept: the new files end in '
        '"%s".',
    'Não foi possível atualizar as respostas guardadas do OpenAlex; são usadas '
    'as antigas: %s':
        'Could not refresh the stored OpenAlex responses; the old ones are '
        'used: %s',
    'Não foi possível apagar: %s':
        'Could not delete: %s',
    'Respostas apagadas. A próxima análise volta a perguntar tudo ao OpenAlex.':
        'Responses deleted. The next analysis will ask OpenAlex for everything '
        'again.',
    'Apagar respostas guardadas':
        'Delete stored responses',
    'As respostas do OpenAlex ficam guardadas para não gastar pedidos. O que '
    'não foi encontrado volta a ser procurado ao fim de 7 dias.':
        'OpenAlex responses are stored to save requests. Anything not found is '
        'looked up again after 7 days.',
    'Procurar: %s':
        'Browse: %s',
    'PDF protegido por palavra-passe':
        'Password-protected PDF',
    'PDF cifrado: para o ler, instale o PyMuPDF (ver README)':
        'Encrypted PDF: to read it, install PyMuPDF (see README)',
}
