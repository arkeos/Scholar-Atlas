# -*- coding: utf-8 -*-
"""Textos em francês. A chave é o texto português usado no código."""

STRINGS = {
    'Scholar Atlas: a analisar PDFs':
        'Scholar Atlas\u00a0: analyse des PDF',
    'Mapa e grafo de artigos científicos e instituições':
        'Carte et graphe d’articles scientifiques et d’institutions',
    'Não foi possível gravar %s: %s':
        'Impossible d’enregistrer %s\u00a0: %s',
    'Início da análise: %s':
        'Début de l’analyse\u00a0: %s',
    'Não foram encontrados PDFs na pasta.':
        'Aucun PDF n’a été trouvé dans le dossier.',
    'Concluído: %s':
        'Terminé\u00a0: %s',
    '%s. No mapa: %s e %s.':
        '%s. Sur la carte\u00a0: %s et %s.',
    '%d comunidade temática (cores dos pontos).':
        '%d communauté thématique (couleur des points).',
    '%d comunidades temáticas (cores dos pontos).':
        '%d communautés thématiques (couleur des points).',
    '%d ficheiro precisa de atenção (ver tabela).':
        '%d fichier est à vérifier (voir le tableau).',
    '%d ficheiros precisam de atenção (ver tabela).':
        '%d fichiers sont à vérifier (voir le tableau).',
    'Alguns resultados não foram gravados: veja o registo detalhado.':
        'Certains résultats n’ont pas été enregistrés\u00a0: voir le journal détaillé.',
    'A gravar os resultados':
        'Enregistrement des résultats',
    'A análise falhou. Veja os detalhes na janela do plugin.':
        'L’analyse a échoué. Voir les détails dans la fenêtre de l’extension.',
    'Erro ao criar as camadas.':
        'Erreur lors de la création des couches.',
    'Erro ao criar as camadas. Veja os detalhes na janela do plugin.':
        'Erreur lors de la création des couches. Voir les détails dans la fenêtre de '
        'l’extension.',
    '%d artigo analisado':
        '%d article analysé',
    '%d artigos analisados':
        '%d articles analysés',
    '%d instituição':
        '%d institution',
    '%d instituições':
        '%d institutions',
    '%d ligação':
        '%d lien',
    '%d ligações':
        '%d liens',
    'Análise cancelada.':
        'Analyse annulée.',
    'Erro desconhecido':
        'Erreur inconnue',
    'Gravado: %s':
        'Enregistré\u00a0: %s',
    'GeoPackage não gravado; as camadas ficam só em memória: %s':
        'GeoPackage non enregistré\u00a0; les couches restent uniquement en mémoire\u00a0: %s',
    'Escolha uma pasta com artigos em PDF. O plugin identifica cada artigo, localiza '
    'as instituições dos autores e desenha no mapa as ligações entre elas, por '
    'coautoria e por semelhança de tema.':
        'Choisissez un dossier contenant des articles en PDF. L’extension identifie '
        'chaque article, localise les institutions des auteurs et dessine sur la carte '
        'les liens entre elles, par copublication et par similarité thématique.',
    'Automática (a do QGIS)':
        'Automatique (celle de QGIS)',
    '1. Artigos':
        '1. Articles',
    'Pasta com os artigos em PDF':
        'Dossier contenant les articles en PDF',
    '&Pasta com os PDFs:':
        '&Dossier des PDF\u00a0:',
    'Incluir &subpastas':
        'Inclure les &sous-dossiers',
    'PDFs encontrados na pasta':
        'PDF trouvés dans le dossier',
    '2. Identificação dos artigos (OpenAlex)':
        '2. Identification des articles (OpenAlex)',
    'Consultar o &OpenAlex (precisa de Internet)':
        'Interroger &OpenAlex (nécessite Internet)',
    'opcional, mas recomendada':
        'facultative, mais recommandée',
    'Chave da API do OpenAlex':
        'Clé API d’OpenAlex',
    'Mostrar':
        'Afficher',
    'Mostrar a chave':
        'Afficher la clé',
    '&Chave da API:':
        '&Clé API\u00a0:',
    '3. Opções':
        '3. Options',
    'Semelhança &mínima:':
        'Similarité &minimale\u00a0:',
    'sem limite':
        'sans limite',
    'Máx. &ligações por artigo:':
        'Max. de &liens par article\u00a0:',
    'Pasta para gravar os resultados':
        'Dossier d’enregistrement des résultats',
    'Pasta de &resultados:':
        'Dossier des &résultats\u00a0:',
    'Leitura de PDF: %s.':
        'Lecture des PDF\u00a0: %s.',
    'Análise':
        'Analyse',
    'Estado da análise':
        'État de l’analyse',
    'Progresso da análise':
        'Progression de l’analyse',
    'Resultado de cada ficheiro':
        'Résultat pour chaque fichier',
    'Duplo clique ou Enter numa linha para abrir o PDF':
        'Double-cliquez sur une ligne ou appuyez sur Entrée pour ouvrir le PDF',
    'Mostrar registo detalhado':
        'Afficher le journal détaillé',
    'Registo detalhado':
        'Journal détaillé',
    'Abrir pasta de resultados':
        'Ouvrir le dossier des résultats',
    'Nova análise':
        'Nouvelle analyse',
    'Voltar às opções para correr de novo':
        'Revenir aux options pour relancer l’analyse',
    'Cancelar análise':
        'Annuler l’analyse',
    'Executar':
        'Exécuter',
    'Fechar':
        'Fermer',
    'A cancelar…':
        'Annulation…',
    'A iniciar…':
        'Démarrage…',
    'Pode fechar esta janela e continuar a usar o QGIS: a análise continua em segundo'
    ' plano. Para a acompanhar, volte a abri-la pelo menu Vetor ▸ Scholar Atlas.':
        'Vous pouvez fermer cette fenêtre et continuer à utiliser QGIS\u00a0: l’analyse se '
        'poursuit en arrière-plan. Pour la suivre, rouvrez la fenêtre depuis le menu '
        'Vecteur ▸ Scholar Atlas.',
    'Só são enviados o DOI, o título e, quando faltam, os nomes das instituições de '
    'cada artigo: os PDFs não saem do seu computador. Sem o OpenAlex não há autores '
    'nem instituições, e por isso não há mapa, só a análise temática.':
        'Seuls le DOI, le titre et, lorsqu’ils manquent, les noms des institutions de '
        'chaque article sont envoyés\u00a0: les PDF ne quittent pas votre ordinateur. Sans '
        'OpenAlex, il n’y a ni auteurs ni institutions, donc pas de carte, seulement '
        'l’analyse thématique.',
    'Sem chave funciona, mas o limite diário de pedidos é baixo. <a href="%s">Criar '
    'uma chave gratuita</a>. A chave fica guardada no seu perfil do QGIS.':
        'L’extension fonctionne sans clé, mais la limite quotidienne de requêtes est '
        'basse. <a href="%s">Créer une clé gratuite</a>. La clé est conservée dans votre '
        'profil QGIS.',
    'Opcional. Grava um GeoPackage, os grafos para o Gephi e tabelas CSV. Sem pasta, '
    'as camadas ficam só em memória e perdem-se quando fechar o QGIS.':
        'Facultatif. Enregistre un GeoPackage, les graphes pour Gephi et des tableaux '
        'CSV. Sans dossier, les couches restent uniquement en mémoire et sont perdues à '
        'la fermeture de QGIS.',
    'Para detetar melhor os títulos, instale o PyMuPDF (ver README).':
        'Pour mieux détecter les titres, installez PyMuPDF (voir README).',
    'Estado':
        'État',
    'Ficheiro':
        'Fichier',
    'Título':
        'Titre',
    'Detalhe':
        'Détail',
    'Esconder registo detalhado':
        'Masquer le journal détaillé',
    'Escolha a pasta onde estão os artigos.':
        'Choisissez le dossier où se trouvent les articles.',
    'Esta pasta não existe.':
        'Ce dossier n’existe pas.',
    '<b>Análise concluída.</b> As camadas foram adicionadas ao projeto, no grupo '
    '"Scholar Atlas".':
        '<b>Analyse terminée.</b> Les couches ont été ajoutées au projet, dans le groupe '
        '«\u00a0Scholar Atlas\u00a0».',
    'De 0 a 1 (por defeito %s). Um valor mais baixo cria mais ligações temáticas; um '
    'mais alto só liga artigos muito parecidos.':
        'De 0 à 1 (par défaut %s). Une valeur plus basse crée davantage de liens '
        'thématiques\u00a0; une valeur plus haute ne relie que les articles très proches.',
    'Análise cancelada. Nada foi adicionado ao projeto.':
        'Analyse annulée. Rien n’a été ajouté au projet.',
    '<b style="color:%s">A análise falhou.</b> Veja o registo detalhado abaixo.':
        '<b style="color:%s">L’analyse a échoué.</b> Voir le journal détaillé ci-dessous.',
    'Não foi possível ler a pasta: %s':
        'Impossible de lire le dossier\u00a0: %s',
    'Pasta muito grande: %d PDFs encontrados até agora. A contagem termina durante a '
    'análise.':
        'Dossier très volumineux\u00a0: %d PDF trouvés jusqu’ici. Le comptage se terminera '
        'pendant l’analyse.',
    '%d PDF encontrado.':
        '%d PDF trouvé.',
    '%d PDFs encontrados.':
        '%d PDF trouvés.',
    'Não foi possível criar a pasta de resultados: %s':
        'Impossible de créer le dossier des résultats\u00a0: %s',
    'Não há PDFs nesta pasta.':
        'Il n’y a pas de PDF dans ce dossier.',
    'Não há PDFs nesta pasta (experimente incluir as subpastas).':
        'Il n’y a pas de PDF dans ce dossier (essayez d’inclure les sous-dossiers).',
    'ID OpenAlex':
        'ID OpenAlex',
    'Nome':
        'Nom',
    'País':
        'Pays',
    'Cidade':
        'Ville',
    'Tipo':
        'Type',
    'N.º de artigos':
        'Nombre d’articles',
    'N.º de autores':
        'Nombre d’auteurs',
    'Tema':
        'Thème',
    'Descrição do tema':
        'Description du thème',
    'Grau':
        'Degré',
    'Força':
        'Force',
    'Intermediação':
        'Intermédiarité',
    'Comunidade de rede':
        'Communauté du réseau',
    'Artigos':
        'Articles',
    'Origem (ID)':
        'Origine (ID)',
    'Destino (ID)':
        'Destination (ID)',
    'Origem':
        'Origine',
    'Destino':
        'Destination',
    'Artigos em coautoria':
        'Articles en copublication',
    'Peso da coautoria':
        'Poids de la copublication',
    'Pares de artigos semelhantes':
        'Paires d’articles similaires',
    'Semelhança máxima':
        'Similarité maximale',
    'Soma das semelhanças':
        'Somme des similarités',
    'Peso temático':
        'Poids thématique',
    'Peso':
        'Poids',
    'Termos':
        'Termes',
    'ID do artigo':
        'ID de l’article',
    'Ano':
        'Année',
    'Fonte':
        'Source',
    'Autores':
        'Auteurs',
    'Instituições':
        'Institutions',
    'Palavras-chave':
        'Mots-clés',
    'Comunidade temática':
        'Communauté thématique',
    'Título de origem':
        'Titre d’origine',
    'Título de destino':
        'Titre de destination',
    'Semelhança':
        'Similarité',
    'Termos comuns':
        'Termes communs',
    'Ligações entre instituições':
        'Liens entre institutions',
    'Semelhança entre artigos':
        'Similarité entre articles',
    'Coautoria':
        'Copublication',
    'Semelhança temática':
        'Similarité thématique',
    'Coautoria e temática':
        'Copublication et thématique',
    'Tema %d: %s (outros temas)':
        'Thème %d\u00a0: %s (autres thèmes)',
    'Tema %d: %s':
        'Thème %d\u00a0: %s',
    'Erro ao gravar %s: %s':
        'Erreur lors de l’enregistrement de %s\u00a0: %s',
    'Limite de pedidos do OpenAlex esgotado (HTTP 429): tente mais tarde ou use uma '
    'chave da API':
        'Limite de requêtes d’OpenAlex atteinte (HTTP 429)\u00a0: réessayez plus tard ou '
        'utilisez une clé API',
    'HTTP %s em %s':
        'HTTP %s sur %s',
    'Não foi possível gravar a cache: %s':
        'Impossible d’enregistrer le cache\u00a0: %s',
    'O OpenAlex recusou o pedido (HTTP %s): confirme a chave da API':
        'OpenAlex a refusé la requête (HTTP %s)\u00a0: vérifiez la clé API',
    'Erro de rede: %s':
        'Erreur réseau\u00a0: %s',
    'Resposta inválida (não é JSON) em %s':
        'Réponse invalide (pas du JSON) sur %s',
    'PDF sem texto legível (digitalizado ou danificado)':
        'PDF sans texte lisible (numérisé ou endommagé)',
    'nenhum método de leitura disponível':
        'aucune méthode de lecture disponible',
    'análise do texto: %s':
        'analyse du texte\u00a0: %s',
    '%s: sem texto':
        '%s\u00a0: pas de texte',
    'Sem ligações temáticas':
        'Sans liens thématiques',
    'A obter a localização das instituições':
        'Récupération de la localisation des institutions',
    'A calcular a semelhança temática':
        'Calcul de la similarité thématique',
    'A calcular a centralidade e as comunidades':
        'Calcul de la centralité et des communautés',
    'Identificado pelo DOI':
        'Identifié par le DOI',
    'Identificado pelo título: confirme':
        'Identifié par le titre\u00a0: à vérifier',
    'Afiliações lidas do PDF: confirme':
        'Affiliations lues dans le PDF\u00a0: à vérifier',
    'Não encontrado no OpenAlex':
        'Introuvable dans OpenAlex',
    'PDF ilegível':
        'PDF illisible',
    'Duplicado (ignorado)':
        'Doublon (ignoré)',
    'Só texto do PDF':
        'Texte du PDF uniquement',
    'Pares de artigos com semelhança a partir de %s: %d':
        'Paires d’articles avec une similarité d’au moins %s\u00a0: %d',
    'O OpenAlex deixa de ser consultado nesta análise: os restantes artigos usam só '
    'as respostas já guardadas e o texto dos PDFs.':
        'OpenAlex ne sera plus interrogé dans cette analyse\u00a0: les articles restants '
        'n’utilisent que les réponses déjà enregistrées et le texte des PDF.',
    'A ler %d de %d: %s':
        'Lecture de %d sur %d\u00a0: %s',
    'Instituição sem coordenadas: %s':
        'Institution sans coordonnées\u00a0: %s',
    'Autores (afiliações lidas no PDF)':
        'Auteurs (affiliations lues dans le PDF)',
    '[%s] não foi possível ler o PDF: %s':
        '[%s] impossible de lire le PDF\u00a0: %s',
    'Encontrado por semelhança de título':
        'Trouvé par similarité du titre',
    '[%s] duplicado de %s, ignorado':
        '[%s] doublon de %s, ignoré',
    '[%s] sem correspondência no OpenAlex':
        '[%s] aucune correspondance dans OpenAlex',
    'OpenAlex desligado':
        'OpenAlex désactivé',
    '%s: %s':
        '%s\u00a0: %s',
    'afiliações completadas pelo texto':
        'affiliations complétées à partir du texte',
    'Erro ao obter as coordenadas das instituições: %s':
        'Erreur lors de la récupération des coordonnées des institutions\u00a0: %s',
    '[%s] erro no OpenAlex: %s':
        '[%s] erreur OpenAlex\u00a0: %s',
    'Mesmo artigo que %s':
        'Même article que %s',
    '%d autor':
        '%d auteur',
    '%d autores':
        '%d auteurs',
    'Sem resposta do OpenAlex':
        'Pas de réponse d’OpenAlex',
    'Só entra na análise temática (sem mapa)':
        'Utilisé seulement dans l’analyse thématique (sans carte)',
    '[%s] erro ao procurar afiliações: %s':
        '[%s] erreur lors de la recherche des affiliations\u00a0: %s',
    '%d instituição encontrada pelo nome':
        '%d institution trouvée par son nom',
    '%d instituições encontradas pelo nome':
        '%d institutions trouvées par leur nom',
    '[%s] DOI %s não encontrado no OpenAlex':
        '[%s] DOI %s introuvable dans OpenAlex',
    '%d instituição obtida do texto do PDF':
        '%d institution obtenue à partir du texte du PDF',
    '%d instituições obtidas do texto do PDF':
        '%d institutions obtenues à partir du texte du PDF',
    '%d instituição obtida das afiliações em texto do OpenAlex':
        '%d institution obtenue à partir des affiliations en texte d’OpenAlex',
    '%d instituições obtidas das afiliações em texto do OpenAlex':
        '%d institutions obtenues à partir des affiliations en texte d’OpenAlex',
    '[%s] o DOI %s não corresponde ao título do PDF; usado o artigo encontrado pelo '
    'título':
        '[%s] le DOI %s ne correspond pas au titre du PDF\u00a0; l’article trouvé par le titre'
        ' est utilisé',
    '[%s] atenção: o título do OpenAlex ("%s") difere do título lido no PDF':
        '[%s] attention\u00a0: le titre d’OpenAlex («\u00a0%s\u00a0») diffère du titre lu dans le PDF',
    '[%s] identificado pelo título (confirme): "%s"':
        '[%s] identifié par le titre (à vérifier)\u00a0: «\u00a0%s\u00a0»',
    'leitura direta':
        'lecture directe',
    'sem instituições conhecidas':
        'aucune institution connue',
    'não foi possível obter as coordenadas das instituições':
        'les coordonnées des institutions n’ont pas pu être obtenues',
    'sem coordenadas: %s':
        'sans coordonnées\u00a0: %s',
    'Análise concluída, mas sem mapa.':
        'Analyse terminée, mais sans carte.',
    'As tabelas dos artigos foram adicionadas ao projeto, no grupo "Scholar Atlas".':
        'Les tableaux des articles ont été ajoutés au projet, dans le groupe «\u00a0Scholar '
        'Atlas\u00a0».',
    'O OpenAlex está desligado, e sem ele não há instituições para localizar. Para ter '
    'mapa, ative-o e analise de novo.':
        'OpenAlex est désactivé et, sans lui, il n’y a pas d’institutions à localiser. Pour '
        'obtenir une carte, activez-le et relancez l’analyse.',
    'O OpenAlex recusou o pedido. Confirme a chave da API e analise de novo.':
        'OpenAlex a refusé la requête. Vérifiez la clé API et relancez l’analyse.',
    'O limite diário de pedidos do OpenAlex esgotou-se. Tente mais tarde ou use uma chave'
    ' da API.':
        'La limite quotidienne de requêtes d’OpenAlex est atteinte. Réessayez plus tard ou '
        'utilisez une clé API.',
    'O OpenAlex não respondeu. Confirme a ligação à Internet e analise de novo.':
        'OpenAlex n’a pas répondu. Vérifiez la connexion Internet et relancez l’analyse.',
    'Não foram encontradas instituições com localização para estes artigos. Veja o '
    'detalhe de cada ficheiro na tabela.':
        'Aucune institution localisée n’a été trouvée pour ces articles. Voir le détail de '
        'chaque fichier dans le tableau.',
    '%d instituição sem coordenadas ficou fora do mapa.':
        '%d institution sans coordonnées ne figure pas sur la carte.',
    '%d instituições sem coordenadas ficaram fora do mapa.':
        '%d institutions sans coordonnées ne figurent pas sur la carte.',
    '%d PDF não pôde ser lido.':
        '%d PDF n’a pas pu être lu.',
    '%d PDFs não puderam ser lidos.':
        '%d PDF n’ont pas pu être lus.',
    'Fora do mapa':
        'Absent de la carte',
    'DOI com outro título: confirme':
        'DOI avec un autre titre\u00a0: à vérifier',
    'título no PDF: %s':
        'titre dans le PDF\u00a0: %s',
    'Ver resultados':
        'Voir les résultats',
    'Voltar aos resultados da última análise':
        'Revenir aux résultats de la dernière analyse',
    '&Quota mínima da ligação:':
        '&Quota minimal du lien\u00a0:',
    'Por defeito %s. Cada artigo reparte 1 ponto pelas suas instituições: com '
    '2, o par recebe 1; com 10, cada par recebe 1/9. Assim, os grandes '
    'consórcios não enchem o mapa de linhas. A semelhança não conta aqui, '
    'porque tem a sua própria opção. Use 0 para ver todas as ligações.':
        'Par défaut %s. Chaque article répartit 1 point entre ses '
        'institutions\u00a0: avec 2, la paire reçoit 1\u00a0; avec 10, chaque paire '
        'reçoit 1/9. Ainsi, les grands consortiums ne remplissent pas la carte '
        'de lignes. La similarité ne compte pas ici, car elle a sa propre '
        'option. Utilisez 0 pour voir tous les liens.',
    '%d ligação abaixo da quota mínima não foi incluída.':
        '%d lien sous le quota minimal n’a pas été inclus.',
    '%d ligações abaixo da quota mínima não foram incluídas.':
        '%d liens sous le quota minimal n’ont pas été inclus.',
    'Ligações com quota inferior a %s, não incluídas: %d':
        'Liens avec un quota inférieur à %s, non inclus\u00a0: %d',
    'Nenhum dos PDFs tem texto legível (digitalizados, danificados ou '
    'protegidos).':
        'Aucun des PDF ne contient de texte lisible (numérisés, endommagés ou '
        'protégés).',
    'Houve erros ao consultar o OpenAlex: veja o registo detalhado.':
        'Des erreurs se sont produites en interrogeant OpenAlex\u00a0: voir le '
        'journal détaillé.',
    'O OpenAlex respondeu com um erro. Tente mais tarde; o registo detalhado '
    'mostra a resposta.':
        'OpenAlex a répondu par une erreur. Réessayez plus tard\u00a0; le journal '
        'détaillé montre la réponse.',
    'A pasta já tinha resultados, que foram mantidos: os ficheiros novos '
    'terminam em "%s".':
        'Le dossier contenait déjà des résultats, qui ont été conservés\u00a0: les '
        'nouveaux fichiers se terminent par «\u00a0%s\u00a0».',
    'Não foi possível atualizar as respostas guardadas do OpenAlex; são usadas '
    'as antigas: %s':
        'Impossible d’actualiser les réponses enregistrées d’OpenAlex\u00a0; les '
        'anciennes sont utilisées\u00a0: %s',
    'Não foi possível apagar: %s':
        'Impossible de supprimer\u00a0: %s',
    'Respostas apagadas. A próxima análise volta a perguntar tudo ao OpenAlex.':
        'Réponses supprimées. La prochaine analyse interrogera de nouveau '
        'OpenAlex pour tout.',
    'Apagar respostas guardadas':
        'Supprimer les réponses enregistrées',
    'As respostas do OpenAlex ficam guardadas para não gastar pedidos. O que '
    'não foi encontrado volta a ser procurado ao fim de 7 dias.':
        'Les réponses d’OpenAlex sont enregistrées pour économiser des '
        'requêtes. Ce qui n’a pas été trouvé est recherché de nouveau après 7 '
        'jours.',
    'Procurar: %s':
        'Parcourir\u00a0: %s',
    'PDF protegido por palavra-passe':
        'PDF protégé par mot de passe',
    'PDF cifrado: para o ler, instale o PyMuPDF (ver README)':
        'PDF chiffré\u00a0: pour le lire, installez PyMuPDF (voir README)',
}
