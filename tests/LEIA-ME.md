# Testes do ForgeX

A bateria abre o app num navegador de verdade (Chromium), com celulares simulados (iPhone e Android) e um Firebase falso em memoria. Nada fala com o banco de verdade.

## Rodar no computador

```
pip install -r tests/requirements.txt
python -m playwright install chromium
node verify.mjs
python tests/rodar.py            # todos os casos
python tests/rodar.py t07 t03    # so alguns casos (pelo nome do arquivo)
```

Para comparar com outra copia do app (por exemplo, a versao anterior): `FORGEX_RAIZ=/caminho/da/copia python tests/rodar.py`.

## No GitHub

O fluxo `.github/workflows/publicar.yml` roda o validador e esta bateria a cada envio. O site so e publicado se tudo passar.

## Casos

| Arquivo | O que garante |
| --- | --- |
| t01_telas | Todas as telas abrem sem erro e sem vazar, em iPhone e Android |
| t02_aparelhos | Barra de abas visivel no Android; compensacao do cronometro so no iPhone |
| t03_editar_treino | Editar treino finalizado com toques reais: busca, adicionar, aviso de exercicio vazio, salvar |
| t04_menu_preso | O menu nunca fica preso fora da tela; em celular lento, a janela que ainda esta subindo nao fecha |
| t05_alvos_toque | Alvos de toque de 44 pontos no treino em andamento e no feed |
| t06_imagens | Imagem que nao carrega mostra substituto, nunca o icone quebrado |
| t07_duelo | Duelo com 3 celulares, convites e regra do placar |
| t08_recordes | Desempate do recorde de carga e comparacao com amigos |
| t09_fila | Fila de envio: foto grande, recusa do banco, login vencido, valor novo durante o envio |
| t10_proximo_treino | Proximo treino reconhece duelo com ficha de outra pessoa |
| t11_novidades | Inicio mais leve, carga sugerida e diagnostico |
| t12_placar_servidor | Placar do duelo calculado no servidor |
| t13_lembretes | Lembrete de treino e resumo semanal |
| t14_privado | Perfil privado (pedidos e aprovacao) |
| t15_novidades | Janela de novidades (uma unica vez) |
| t16_carga_tremor | Sugestao de carga plausivel e rolagem sem tremor |
| t17_academia | Busca de academia (servidores instaveis) |
| t18_resumo | Resumo da semana no app |
| t19_juntados | Exercicios repetidos juntados |
| t20_aviso_resumo | Aviso dos exercicios juntados e resumo da semana |
| t21_descanso_proximo | Descanso chama o proximo exercicio depois da ultima serie |
| t22_nota_troca | Trocar exercicio tira a nota do que saiu (treino, ficha e duelo) e devolve se voltar |
| t23_lembrete_ja_treinou | Lembrete nao toca em quem ja treinou no dia (vale desde o comeco do treino) |
| t24_panturrilha_em_pe | Panturrilha em pe de volta (a da maquina vira apelido dela, sem perder historico) |
| t25_assistente | Assistente de ficha: perguntas com o porque e os estudos, relatorio, historico, lesoes, troca, gravacao e respostas antigas |
| t26_notificacoes | Central de notificacoes: curtidas agrupadas, comentarios, seguidores e pedidos, duelos, novidades, avisos, resumo, relatorio e recordes; contador, filtros, acoes e abertura pela notificacao |
| t27_retrospectiva | Retrospectiva do ano: numeros conferidos, stories (avancar com transicao, voltar, pausar, arrastar e voltar do Android), imagens de compartilhar, video do ano (MP4 gerado no aparelho: painel, progresso, toca no navegador, compartilhar, cancelar e aparelho sem suporte), card no Inicio, Perfil e sino |
| t28_comentarios | Comentarios: balao com destaque e previa no cartao, folha nova (autor, @mencoes, Responder, reacoes, enviar, excluir com 2 toques, ao vivo), seguir/silenciar a conversa, conversa no sino, bloqueado some, sem nome de usuario, e quem o servidor avisa (dono, conversa, silenciados, bloqueios, conta privada) |
| t29_tela_presa | iPhone que ficou com a tela na altura do teclado: as barras nao param no meio da tela (abas, cronometro e a de tempo e volume do treino); e vibracao no toque |
| t30_nativo | App da loja (Android): ponte com o aplicativo, descanso na tela bloqueada, pular e +15 dos dois lados, widget, convites, e nada disso aparecendo no iPhone ou no navegador |
| t31_google | Entrar com o Google: ida e volta, conta nova, conta que ja existia, juntar e trocar de conta, criar senha, excluir confirmando com o Google e erros |
| t32_saude | Conexao Saude (Android): ligar e desligar, o que vai pra la, peso da balanca, batimentos e calorias no treino, recusas, troca de conta, e nada disso no iPhone ou no navegador |
| t33_primeira_vez | Primeira abertura: a folha que oferece os avisos aparece uma vez por aparelho (iPhone instalado, iPhone no Safari, navegador, app da loja), escolhas, recusa, internet que falha no meio, quem nao deve ver e telas pequenas |

## Ao mudar a versao

```
node scripts/versao.mjs 11.40.0
```
Troca a versao no app, no cache do service worker e no validador de uma vez.

## Copia de teste (antes de ir pra todos)

1. Envie a versao nova pro ramo `teste` (no VS Code: criar/trocar para o ramo `teste`, commit e push).
2. O GitHub roda os testes e, passando, publica em **https://iron-gym-aa932--teste-*.web.app** (o endereco exato aparece no fim do passo "Publicar a copia de teste" no GitHub Actions). O endereco vale 30 dias e e renovado a cada envio.
3. Abra no celular, entre com uma conta de teste e confira. A copia usa o MESMO banco de dados do app de verdade: entre com uma conta de teste, nao com a sua, pra nao mexer nos seus treinos.
4. Deu tudo certo? Leve a mesma versao pro ramo `main` (merge). Ai sim ela vai pro site de verdade.

A copia de teste fica num endereco diferente do site de verdade, entao o login e os dados guardados no celular sao separados.
