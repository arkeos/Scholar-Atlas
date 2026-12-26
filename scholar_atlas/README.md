# Scholar Atlas: plugin QGIS (versão 1.0.0)

*[English](README.en.md) · [Français](README.fr.md)*

O plugin recebe uma pasta com artigos científicos em PDF e cria no QGIS:

- **Instituições**: uma camada de pontos com as instituições dos autores, georreferenciadas.
  - O **tamanho** do ponto é proporcional ao número de artigos.
  - A **cor** indica a **comunidade temática** dominante da instituição. A legenda mostra o tema em palavras (por exemplo, "Tema 2: remote sensing, earth observation").
- **Ligações entre instituições**: uma camada de **linhas curvas**, em cinzento para não se confundirem com as cores dos temas. O traço indica o tipo de ligação:
  - contínuo cinzento para **coautoria** (autores das duas instituições assinam o mesmo artigo);
  - tracejado para **semelhança temática** (artigos das duas instituições tratam temas parecidos);
  - contínuo quase preto quando há **ambas**.

  A **espessura** é proporcional ao `peso` da ligação, relativa à ligação mais forte. As ligações mais fortes são desenhadas por cima das outras.
- **Artigos** e **Semelhança entre artigos**: duas tabelas sem geometria, com os metadados de cada artigo, a sua comunidade temática, a centralidade e os pares de artigos semelhantes.

Se indicar uma pasta de resultados, o plugin grava aí também:

| Ficheiro | Conteúdo |
|---|---|
| `scholar_atlas.gpkg` | as quatro camadas acima, num GeoPackage |
| `grafo_artigos.graphml` | grafo artigo–artigo (semelhança temática), para abrir no Gephi, Cytoscape ou networkx |
| `grafo_instituicoes.graphml` | grafo instituição–instituição, com latitude e longitude (o Gephi tem um layout "Geo Layout") |
| `artigos.csv`, `semelhanca_artigos.csv` | tabelas em CSV com `;`, que abrem diretamente no Excel (com vírgula decimal em português e francês) |

Se a pasta já tiver resultados, nada é substituído: os ficheiros novos recebem todos o mesmo número (`scholar_atlas_2.gpkg`, `artigos_2.csv`…).

## Diferença face ao plugin Bibliometric Analysis

O [Bibliometric Analysis](https://github.com/firmanaf/BibliometricAnalysis) também trata redes de coautoria e temas de artigos no QGIS, mas parte de ficheiros de referências (RIS ou BibTeX) e mapeia os resultados por país. O Scholar Atlas parte dos **próprios PDFs**, coloca **cada instituição na sua localização** e desenha no mapa as ligações entre elas. Use o Bibliometric Analysis para revisões sistemáticas a partir de um gestor de referências, e o Scholar Atlas para ver onde estão as instituições e como se ligam.

## Instalação

1. No QGIS: **Módulos ▸ Gerir e instalar módulos ▸ Instalar a partir de ZIP**, escolha `scholar_atlas.zip` e clique em **Instalar módulo**.
2. O plugin aparece em **Vetor ▸ Scholar Atlas ▸ Scholar Atlas…** e como ícone na barra de ferramentas Vetor.

Funciona com QGIS 3.22 ou mais recente. Foi testado no QGIS 3.34 e no QGIS 4.4 (Qt6), com a API real do OpenAlex.

### Se já tinha o plugin "Rede de Artigos"

O Scholar Atlas é o mesmo plugin com outro nome, mas o QGIS trata-o como um plugin novo. Depois de instalar o Scholar Atlas, desinstale o "Rede de Artigos" em **Módulos ▸ Gerir e instalar módulos ▸ Instalados**, para não ficar com os dois. As definições, a chave da API e a cache são copiadas automaticamente na primeira vez que o Scholar Atlas arranca. Os projetos e resultados já gravados continuam a funcionar.

### Língua

A interface existe em **português, inglês e francês**. Por defeito segue a língua do QGIS; se o QGIS estiver noutra língua, usa o inglês. Para escolher outra, use o campo **Língua / Language / Langue** no topo da janela. A mudança é imediata, sem reiniciar o QGIS.

Também são traduzidos os nomes das camadas, a legenda e os nomes dos campos que o QGIS mostra. Os nomes internos dos campos, os códigos (`coautoria`, `tematica`, `ambas`…) e os nomes dos ficheiros são iguais nas três línguas, para que os projetos, filtros e expressões continuem a funcionar. As camadas já criadas ficam na língua em que foram feitas.

### Opcional: melhor leitura dos PDFs

O plugin funciona sem instalar nada. Se a biblioteca **PyMuPDF** estiver instalada, porém, deteta melhor o título (pelo tamanho de letra).

- **Windows (instalador OSGeo4W ou standalone):** abra a *OSGeo4W Shell* e execute `python -m pip install pymupdf`.
- **macOS / Linux:** use o Python do QGIS (Consola Python do QGIS: `import sys; print(sys.executable)`) e execute `<esse python> -m pip install pymupdf`.

Sem o PyMuPDF, o plugin tenta por esta ordem o `pypdf` (incluído no plugin) e, em último caso, uma leitura direta do PDF. Esta última chega para encontrar o DOI na maioria dos artigos. A janela do plugin indica que métodos estão disponíveis.

### Chave da API do OpenAlex (recomendada)

O plugin usa o [OpenAlex](https://openalex.org), uma base de dados aberta de publicações científicas. Funciona sem chave, mas nesse caso o limite diário de pedidos é pequeno. Uma chave **gratuita** dá 10 vezes mais. Para a obter, crie conta em <https://openalex.org/signup> e copie a chave em *Settings ▸ API key*. Depois cole-a no campo **Chave da API** do plugin.

Cada artigo precisa de cerca de 1 a 2 pedidos, e há mais 1 pedido por cada 50 instituições. As respostas ficam guardadas numa cache local (`<perfil QGIS>/scholar_atlas/cache_openalex.json`). Por isso, voltar a correr a mesma pasta é quase instantâneo e quase não gasta pedidos. O que não foi encontrado, e as pesquisas por título, voltam a ser pedidos ao fim de 7 dias. Para recomeçar do zero, use o botão **Apagar respostas guardadas**.

## Como funciona

1. **Leitura dos PDFs.** Para cada PDF, o plugin procura o DOI nos metadados XMP e na 1.ª página (não nas seguintes, para não apanhar DOIs das referências). Recolhe também os títulos possíveis, o resumo, as palavras-chave e as linhas de afiliação da 1.ª página.
2. **Identificação no OpenAlex.**
   - Pelo **DOI**, quando existe. Se o título do OpenAlex não bater com o título lido no PDF, o plugin confirma pela pesquisa de título.
   - Sem DOI, pela **pesquisa do título**. São tentados até quatro títulos candidatos: os metadados do PDF, o texto com letra maior, a primeira linha longa e o nome do ficheiro. Cada um é procurado de duas formas, por pesquisa geral e por pesquisa só no título. O resultado só é aceite com pelo menos 60 % de palavras em comum, e fica assinalado como "Identificado pelo título: confirme".
   - Ficheiros duplicados (o mesmo artigo duas vezes) são ignorados.
3. **Autores e instituições.** O OpenAlex traz as afiliações normalizadas (com identificador ROR) e as coordenadas. Quando faltam instituições, o plugin tenta completá-las:
   - se o OpenAlex tem a afiliação só em texto, procura a instituição pelo nome;
   - se o artigo não está no OpenAlex, ou não tem nenhuma instituição, lê as **afiliações da 1.ª página do PDF**. De cada linha escolhe a organização principal (por exemplo, "Universidade do Porto" em vez de "Departamento de Geografia") e procura-a no OpenAlex. Estes casos ficam assinalados como "Afiliações lidas do PDF: confirme".
4. **Semelhança temática.** A semelhança entre dois artigos é a soma de duas partes, entre 0 e 1. Dois artigos ficam ligados quando ela é ≥ ao limiar escolhido (por defeito 0,15).
   - **TF-IDF com cosseno (65 %).** Usa o título, o resumo, as palavras-chave e os temas do OpenAlex. Conta palavras e também **expressões de duas palavras** (por exemplo, "remote sensing" e "ilha de calor"), que distinguem melhor os temas. Se não houver resumo, usa o texto do PDF.
   - **Perfil temático do OpenAlex (35 %).** Compara tópicos, subáreas, áreas e conceitos. Esta parte liga artigos sobre o mesmo tema mesmo quando estão escritos em línguas diferentes. Só se aplica quando os dois artigos estão no OpenAlex.

   A opção *Máx. ligações por artigo* mantém só as N ligações mais fortes de cada artigo.
5. **Ligações entre instituições (contagem fracionada).**
   - **Coautoria.** Cada artigo distribui 1 ponto por instituição. Com k instituições, cada par recebe 1/(k−1). Um artigo de 2 instituições vale 1 para o par; um de 26 instituições vale 0,04 por par. Assim, os grandes consórcios não enchem o mapa de linhas.
   - **Temática.** A semelhança de um par de artigos reparte-se pelos pares das suas instituições, dividida por √(nº instituições de X × nº instituições de Y).
   - `peso` = `coautoria` + `tematica`. 
   - **Quota mínima** (por defeito 0,20). Ficam fora do mapa as ligações em que cada artigo se reparte por demasiadas instituições. A quota de um par é a soma de 1/(k−1) por cada artigo em coautoria e de 1/√(nº instituições de X × nº instituições de Y) por cada par de artigos semelhantes. A semelhança não conta aqui, porque já é filtrada pelo limiar; por isso, o `peso` de uma ligação temática pode ser menor do que a quota mínima. O resumo final diz quantas ligações ficaram de fora. Use 0 para ver todas.
6. **Análise de grafos.** É calculada em Python puro, sem bibliotecas extra.
   - **Grafo dos artigos** (ligações de semelhança): as **comunidades temáticas** são detetadas pelo método de Louvain. Cada comunidade recebe um rótulo com os seus termos mais característicos.
   - **Grafo das instituições** (ligações com peso):
     - **grau**: número de instituições ligadas;
     - **força**: soma dos pesos;
     - **intermediação** (betweenness): quanto a instituição faz de "ponte" entre as outras, de 0 a 1;
     - **comunidade de rede**: comunidade de Louvain neste grafo;
     - **tema dominante**: a comunidade temática mais frequente entre os seus artigos.

   Os resultados são sempre os mesmos para a mesma pasta, porque o cálculo é determinístico.

## A janela do plugin

- **Antes de executar:** ao escolher a pasta, a janela mostra logo quantos PDFs encontrou. O botão **Executar** só fica ativo quando a pasta tem PDFs.
- **Durante a análise:** a janela mostra a barra de progresso e o passo atual (por exemplo, "A ler 4 de 12: artigo.pdf"). O botão **Cancelar análise** interrompe o processamento. Pode fechar a janela e continuar a trabalhar no QGIS, porque a análise continua em segundo plano. Para voltar a acompanhá-la, abra a janela outra vez pelo menu.
- **No fim:** a janela mostra um resumo e uma tabela com o estado de cada ficheiro. No topo da tabela aparecem os casos que precisam de atenção: "PDF ilegível", "DOI com outro título: confirme" (o DOI lido no PDF pode ser de outro artigo), "Não encontrado no OpenAlex", "Sem resposta do OpenAlex", "Fora do mapa" (sem instituições ou sem coordenadas) e "Identificado pelo título: confirme". Se o mapa ficar vazio, a janela diz porquê e o que fazer. A coluna **Detalhe** começa pela causa, e o texto completo da linha escolhida aparece por baixo da tabela. Faça duplo clique numa linha para abrir o PDF. Depois de escolher **Nova análise**, o botão **Ver resultados** volta à última tabela. O botão **Mostrar registo detalhado** mostra todas as mensagens, e o botão **Abrir pasta de resultados** abre a pasta onde os ficheiros foram gravados.
- **O que é enviado:** para o OpenAlex seguem só o DOI e o título de cada artigo (ou os títulos possíveis, incluindo o nome do ficheiro) e, quando faltam, os nomes das instituições lidos no PDF ou no OpenAlex. Os PDFs ficam no seu computador. A chave da API fica guardada no seu perfil do QGIS.

## Campos principais

**Instituições:**
- `inst_id` (OpenAlex), `nome`, `ror`, `pais`, `cidade`, `tipo`, `n_artigos`, `n_autores`;
- `tema` e `tema_rotulo`: a comunidade temática dominante;
- `grau`, `forca`, `intermediacao` e `comunidade_rede`;
- `artigos`: os títulos dos artigos.

**Ligações:**
- `nome_origem`, `nome_destino`, `tipo` (coautoria / tematica / ambas);
- `n_coautoria` (número de artigos) e `coautoria` (peso fracionado);
- `n_pares_tem`, `sim_max`, `sim_soma` e `tematica` (peso fracionado);
- `peso` e `termos`.

**Artigos:**
- `ficheiro`, `doi`, `titulo`, `ano`, `fonte` (doi / titulo / pdf), `autores`, `instituicoes`, `palavras_chave`, `termos`;
- `comunidade` e `tema_rotulo`;
- `grau`, `forca` e `intermediacao` no grafo de semelhança.

Os mesmos atributos seguem para os ficheiros GraphML e CSV.

## Dicas

- As etiquetas com o nome das instituições estão configuradas mas desligadas. Para as ver, clique com o botão direito na camada e escolha **Mostrar etiquetas**.
- Para ter um mapa de fundo, use **XYZ Tiles ▸ OpenStreetMap** no painel Navegador.
- Para ver as instituições que fazem de ponte entre grupos, use em **Simbologia** o tamanho por `intermediacao`, ou ordene a tabela de atributos por esse campo.
- Para ver só um tema, filtre a camada de instituições, por exemplo com `"tema" = 2`.
- Para ver só as ligações fortes, filtre a camada de ligações, por exemplo com `"peso" >= 1` ou `"tipo" = 'coautoria'`.

## Limitações conhecidas

- PDFs protegidos por palavra-passe não são lidos. Alguns PDFs cifrados sem palavra-passe precisam do PyMuPDF; a tabela diz quando é o caso.
- PDFs digitalizados (só imagem, sem texto) não são lidos, porque não há OCR. Se o nome do ficheiro tiver o DOI (ex.: `10.1016_j.xxx.2020.01.001.pdf`), esse DOI é aproveitado.
- Ler as afiliações do PDF é uma heurística. Uma linha mal partida ou uma instituição com nome muito genérico pode dar uma correspondência errada. Por isso, estes casos ficam assinalados para confirmação.
- A parte TF-IDF baseia-se em palavras partilhadas. Entre línguas diferentes, só o perfil temático do OpenAlex aproxima os artigos.
- As descrições dos temas usam palavras dos próprios artigos, por isso não são traduzidas.
- As comunidades de Louvain dependem do limiar de semelhança. Com poucos artigos, ou com um limiar alto, muitos artigos ficam "Sem ligações temáticas".
- A intermediação é calculada sobre todas as instituições. Em redes com milhares de instituições, este passo pode demorar alguns minutos.

## Próximos passos possíveis

- Um algoritmo no Processing, para usar no Modelador gráfico.
- *Embeddings* multilingues para a semelhança temática.
- Uma evolução temporal (por ano de publicação).

## Versão 1.0.0

Primeira versão estável.

- Os resultados de análises anteriores nunca são substituídos: os ficheiros novos recebem um número.
- Os PDFs ilegíveis deixam de ser comparados pelo nome do ficheiro, o que criava temas falsos.
- A opção "Peso mínimo da ligação" passa a chamar-se **Quota mínima da ligação** e deixa de contar com a semelhança. Os artigos parecidos com várias instituições já não perdem as ligações temáticas.
- O que não foi encontrado no OpenAlex volta a ser procurado ao fim de 7 dias, e há um botão para apagar as respostas guardadas.
- A janela pode ser usada só com o teclado, os campos têm nome para os leitores de ecrã e o texto completo de cada linha aparece por baixo da tabela.
- Os CSV usam vírgula decimal em português e francês, como o Excel espera.
- Os PDFs protegidos por palavra-passe são indicados como tal.
- Mudar a língua mantém os últimos resultados, e as larguras de coluna escolhidas mantêm-se ao redimensionar a janela.
- Os erros do OpenAlex já não aparecem como falta de Internet, e uma análise cancelada antes de arrancar já não aparece como falhada.

## Versão 0.6.3

- Ícone novo: um livro aberto, um marcador de mapa e duas instituições ligadas.

## Versão 0.6.2

- Os pedidos ao OpenAlex passam pela rede do QGIS e respeitam o proxy definido nas opções do QGIS.
- O plugin deixa de executar o programa externo `pdftotext`: a biblioteca pypdf, incluída, faz esse trabalho.
- Correções internas pedidas pela análise de segurança do repositório de plugins do QGIS.

## Versão 0.6.1

- Avisa quando o DOI lido no PDF corresponde a um artigo com outro título. Antes, o artigo aparecia como certo e o aviso só estava no registo.
- O que precisa de atenção aparece primeiro, destacado, e a tabela mostra a causa de cada aviso.
- Os artigos sem resposta do OpenAlex têm um estado próprio, com cor de aviso.
- Novo botão **Ver resultados**, para voltar à última análise.

## Versão 0.6.0

- O plugin passa a incluir a biblioteca pypdf e lê mais PDFs sem instalar nada, por exemplo os que guardam o texto em código (frequentes no Word e no InDesign). Precisa de Python 3.10 ou posterior; em versões do QGIS com um Python mais antigo, continua a usar a leitura direta.

## Versão 0.5.3

- Leitura correta dos PDFs no QGIS para Windows, que não traz nenhuma biblioteca de PDF: as palavras mantêm os espaços, os PDFs sem compressão passam a ser lidos e os PDFs com figuras deixam de parar a análise.

## Versão 0.5.2

- Quando não há instituições para pôr no mapa, a janela diz "Análise concluída, mas sem mapa" e explica a causa (OpenAlex desligado, chave recusada, limite esgotado, falta de rede, PDFs ilegíveis).
- Os PDFs ilegíveis deixam de contar como artigos analisados. Os artigos identificados que não chegam ao mapa têm um estado próprio, e as instituições sem coordenadas aparecem no resumo e na tabela.
- As linhas do mapa passam a cinzento e distinguem-se pelo traço. As cores ficam reservadas para os temas.
- As cores de erro e de estado adaptam-se aos temas escuros do QGIS.

## Versão 0.5.1

- Licença GPL v2 ou posterior (ficheiro LICENSE), autor e ligações para o [repositório do código](https://github.com/arkeos/Scholar-Atlas).

## Versão 0.5.0

- O plugin passa a chamar-se **Scholar Atlas** nas três línguas (antes, "Rede de Artigos"). A pasta interna passa a `scholar_atlas`.
- O GeoPackage de resultados passa a chamar-se `scholar_atlas.gpkg`. Os outros ficheiros mantêm o nome.
- As definições, a chave da API e a cache do nome antigo são copiadas automaticamente.
- A descrição explica a diferença face ao plugin Bibliometric Analysis.

## Versão 0.4.0

- Interface, camadas, legenda e README em português, inglês e francês.
- Reconhece resumos, palavras-chave e afiliações em francês, e ignora as palavras comuns francesas na comparação de temas.
- Encontra as instituições pelos seus nomes noutras línguas (por exemplo, "University of Porto" e "Universidade do Porto").
- Um ficheiro de resultados que não se consiga gravar (por exemplo, um CSV aberto no Excel) já não faz perder a análise. As camadas são criadas na mesma e a janela avisa.
- Quando a chave da API é recusada, o limite diário se esgota ou a ligação falha três vezes seguidas, o plugin deixa de esperar pelo OpenAlex em cada artigo e usa o que já tem guardado.
- Os artigos que ficaram sem resposta do OpenAlex já não aparecem como "Não encontrado no OpenAlex".
- Os PDFs sem texto (digitalizados ou danificados) aparecem como "PDF ilegível".
- O duplo clique na tabela deixa de abrir o PDF duas vezes.
- Escolher uma pasta enorme já não bloqueia o QGIS durante a contagem dos PDFs.
- O cancelamento funciona também durante o cálculo da semelhança temática.

## Versão 0.3.1 (correções)

- Um PDF com metadados num formato menos comum (título guardado como objeto indireto) deixou de fazer falhar toda a análise; qualquer erro na leitura de um PDF afeta só esse ficheiro.
- Uma resposta do OpenAlex que não seja JSON (por exemplo, a página de erro de um proxy) passa a ser tratada como erro de rede, em vez de interromper a análise.
- O botão Cancelar responde em menos de um segundo, mesmo durante as esperas entre pedidos ao OpenAlex e no cálculo da intermediação em redes grandes.
- A cache do OpenAlex é gravada também quando a análise é cancelada ou falha.
- Artigos identificados pelo DOI já não aparecem como "Identificado pelo título" quando a confirmação pelo título falha por erro de rede.
- Os ficheiros GraphML ficam sempre válidos, mesmo com caracteres de controlo nos títulos.
- Ao repetir uma análise com a mesma pasta de resultados, o GeoPackage já aberto no projeto não é sobrescrito (é criado rede_artigos_2.gpkg, etc.); no Windows a gravação falhava.
- Compatibilidade com o QGIS 4 (Qt6): QAction importado de QtGui.
- Ao desativar ou recarregar o plugin durante uma análise, a tarefa é desligada da janela.
