# Parte 3 — Esquema estrela e ETL com Apache Hop

O Apache Hop lê três fontes e povoa um esquema estrela das turmas de graduação no banco
`dw` do RDS:

```
 PostgreSQL da Parte 1 (RDS) ──┐
 MongoDB da Parte 2 (EC2) ─────┼──► área de preparação (dw.staging) ──► dimensões e fato (dw.public)
 CSV do dados.ufs.br ──────────┘
```

O modelo, as fontes e as regras de integração estão em
[`ESQUEMA-ESTRELA.md`](ESQUEMA-ESTRELA.md).

## Estrutura

| Caminho | O que é |
|---|---|
| `sql/00-criar-banco-dw.sql` | cria o banco `dw` |
| `sql/01-usuario-etl.sql` | cria o usuário `etl`, usado pelo Hop, e dá leitura na fonte |
| `sql/02-esquema-dw.sql` | cria as tabelas (staging e esquema estrela) e as permissões do `etl` |
| `sql/03-consultas-verificacao.sql` | consultas para conferir a carga e tirar os prints |
| `sql/mongo-usuario-etl.js` | cria o usuário `etl` (só leitura) no MongoDB |
| `sql/extracao/`, `sql/carga/` | cópia, para leitura, do SQL que está dentro dos pipelines |
| `baixar_dados.py` | baixa os 10 CSV da UFS para `hop/dados` |
| `hop/` | **o projeto do Apache Hop** (é esta pasta que se abre no Hop) |
| `hop/carga-dw.hwf` | workflow que executa tudo, na ordem |
| `hop/pipelines/01` a `03` | extração: PostgreSQL, MongoDB e CSV → staging |
| `hop/pipelines/04` a `08` | carga: 4 dimensões e a tabela de fatos |
| `hop/metadata/` | conexões `universidade`, `dw` e `mongodb` (usam as variáveis do ambiente) |
| `hop/ambiente/ambiente.json` | IPs, usuários e senhas |

---

## Passo a passo

### Passo 0 — Instalar o Java 21 e o Apache Hop

O Hop é um programa em Java. A versão atual (2.20.0) precisa do Java 21.

1. **Descubra a versão do Hop do laboratório** (pergunte ao professor ou abra o Hop de lá
   e veja em *Help > About*). Instalem a mesma versão em casa: assim o que funcionar em
   casa funciona no dia da avaliação. Se não der para saber, usem a 2.20.0.
2. **Java 21:** baixe o *Microsoft Build of OpenJDK 21* para Windows (arquivo `.msi`,
   x64) em https://learn.microsoft.com/pt-br/java/openjdk/download e instale com as opções padrão.
   A página do Hop indica os Java da Oracle e da Microsoft e avisa que o da Adoptium tem
   problemas conhecidos.
   Para conferir, abra um PowerShell novo e digite `java -version`: deve aparecer `21`.
3. **Hop:** em https://hop.apache.org/download/ baixe o `apache-hop-client-2.20.0.zip`
   (ou o da versão do laboratório). Descompacte numa pasta sem espaços e sem acentos, por
   exemplo `C:\hop`.
4. Para abrir o Hop, dê dois cliques em `C:\hop\hop-gui.bat`. A primeira abertura demora
   um pouco.
5. **Instalar o plugin do MongoDB.** Desde a versão 2.19, o MongoDB não vem no Hop: é um
   plugin opcional (`hop-tech-mongodb`). No Hop, abra *Tools > Marketplace*, aba
   *Plugins*, procure **mongodb**, instale e **feche e abra o Hop de novo**. Pelo terminal,
   na pasta do Hop, dá no mesmo: `.\hop.bat marketplace install hop-tech-mongodb`. Precisa
   de internet. Sem o plugin, aparece o erro *"There is no plugin installed which handles
   metadata type 'mongodb-connection'"*.

### Passo 1 — Banco `dw` e usuário `etl` no RDS (pgAdmin)

Faça tudo conectado como `professor`, no servidor do RDS que vocês já usam.

1. Clique no banco **postgres** > *Query Tool*. Abra o arquivo `sql/00-criar-banco-dw.sql`
   (ícone de pasta) e execute com **F5**. Clique com o botão direito em *Databases* >
   *Refresh*: o banco `dw` aparece.
2. Ainda no banco **postgres**, abra e execute `sql/01-usuario-etl.sql`. Ele cria o usuário
   `etl` (senha `etl_ufs_2026`) e dá a ele leitura no esquema `universidade`.
3. Clique no banco **dw** > *Query Tool*. Abra e execute `sql/02-esquema-dw.sql`.
4. Confira: em *dw > Schemas*, `public` tem 5 tabelas (as dimensões e o fato) e `staging`
   tem 18. Todas estão vazias.

> Se um dia vocês rodarem de novo o script da Parte 1 (ele apaga e recria o esquema
> `universidade`), rodem de novo o `01-usuario-etl.sql`: as permissões do `etl` somem
> junto com o esquema.

### Passo 2 — Usuário `etl` no MongoDB (Compass)

1. Abra o MongoDB Compass e conecte como na Parte 2 (usuário `professor`).
2. Clique em **>_ MONGOSH**, na parte de baixo da tela.
3. Cole o comando do arquivo `sql/mongo-usuario-etl.js` e tecle Enter. A resposta deve ser
   `{ ok: 1 }`. O usuário `etl` só pode ler o banco `universidade`.

### Passo 3 — Baixar os CSV da UFS

No terminal do VS Code, na pasta principal do projeto:

```
py baixar_dados.py
```

Ele salva 10 arquivos em `hop/dados` (Unidades, Componentes, Docentes e Turmas de 2020 a
2026). Se preferir baixar pelo navegador, os links estão em `hop/dados/LEIA-ME.md`.

### Passo 4 — Conferir o arquivo do ambiente

Abra `hop/ambiente/ambiente.json`. Ele já tem os dados de vocês: endpoint do RDS, IP da EC2
e usuário `etl`. Confira principalmente **`MONGO_HOST`**: é o IP público atual da EC2, que
**muda toda vez que o lab da AWS reinicia**.

Se esse arquivo não existir (por exemplo, depois de clonar do GitHub), copie
`ambiente-exemplo.json` com o nome `ambiente.json` e preencha.

### Passo 5 — Abrir o projeto no Hop

O Hop organiza o trabalho em **projetos** (uma pasta com pipelines, workflows e conexões) e
**ambientes** (os valores das variáveis, como IPs e senhas).

1. **Criar o projeto.** No alto, à esquerda, ao lado da lista de projetos, clique no ícone
   de **adicionar projeto** (+).
   - Na aba **Parent project**, apague o texto `default` e deixe o campo **vazio**. O
     projeto não precisa herdar nada do projeto `default` do Hop. Se aparecer o erro
     *"Project 'default' home folder ... does not exist"*, clique em OK (ele pode aparecer
     mais de uma vez) e faça isso.
   - Na aba **Basic**: *Name* `parte3-dw`; em *Home folder*, clique em *Browse* e escolha a
     pasta **`hop`** deste projeto.
   - Deixe o resto como está e clique em **OK**.
   - Se o Hop perguntar se quer criar um ambiente, responda que sim e siga o item 2
     na janela que abrir.
2. **Criar o ambiente.** Ao lado da lista de ambientes, clique no ícone de **adicionar
   ambiente** (+).
   - *Name:* `dw-local`
   - *Project:* `parte3-dw`
   - Em *Configuration files*, adicione um arquivo existente e escolha
     `hop/ambiente/ambiente.json`.
   - Clique em **OK** e deixe `dw-local` selecionado na lista de ambientes.

### Passo 6 — Testar as conexões

1. Na barra de ícones da esquerda, clique em **Metadata** (passe o mouse sobre os ícones
   para ver o nome de cada um).
2. Em *Relational Database Connection*, dê dois cliques em **universidade** e clique em
   **Test**. Deve aparecer que a conexão funcionou. Faça o mesmo com **dw**.
3. Em *MongoDB Connection*, abra **mongodb** e clique em **Test**.

Se der erro, veja [Problemas comuns](#problemas-comuns).

### Passo 7 — Executar o workflow

1. Volte para a tela de edição (ícone *Data orchestration*, o primeiro da barra da
   esquerda) e abra o arquivo `carga-dw.hwf` (*File > Open*).
2. Clique em **Run** (▶) e depois em **Launch** (a configuração `local` já vem escolhida).
3. Cada passo ganha um ✓ verde quando termina. Embaixo aparecem o log e o tempo de cada
   passo. A carga completa leva alguns minutos, porque são cerca de 100 mil turmas da UFS
   passando pela internet.

Para mostrar um passo de cada vez, abram um pipeline (`hop/pipelines/...`), cliquem em
**Run** e vejam, na aba *Metrics*, quantas linhas cada transform leu e gravou.

### Passo 8 — Conferir no pgAdmin

No banco **dw**, abra `sql/03-consultas-verificacao.sql` e execute uma consulta de cada vez
(selecione o texto e tecle F5). A consulta 1 conta as linhas de cada tabela (antes da carga,
tudo 0). As outras mostram as turmas da universidade com as métricas, os membros
integrados das duas origens e exemplos de análise.


## Problemas comuns

| Mensagem ou sintoma | Causa provável e solução |
|---|---|
| a mensagem de erro mostra `${PG_HOST}` ou outra variável | o ambiente `dw-local` não está selecionado (passo 5) |
| conexão `mongodb`: *timed out* | IP da EC2 mudou (atualize `MONGO_HOST`), EC2 desligada ou porta 27017 sem o seu IP no *security group* |
| conexão `universidade` ou `dw`: *timed out* | porta 5432 sem o seu IP no *security group* do RDS, ou a rede bloqueia a porta |
| `password authentication failed for user "etl"` | rode de novo o `01-usuario-etl.sql`; a senha tem de ser igual à `ETL_PASSWORD` |
| `permission denied for table ...` na extração do PostgreSQL | o script da Parte 1 foi rodado de novo: rode o `01-usuario-etl.sql` |
| MongoDB: `Authentication failed` | o usuário `etl` não foi criado no MongoDB (passo 2) |
| `relation "staging...." does not exist` | o `02-esquema-dw.sql` não foi executado no banco **dw** |
| CSV: arquivo não encontrado | rode `py baixar_dados.py`; os nomes dos arquivos não podem mudar |
| acentos estranhos nos nomes | os CSV precisam estar em UTF-8, como vêm do portal (não abra e salve no Excel) |
| o Hop não abre | confira `java -version` (precisa ser 21) |
| `no plugin installed which handles metadata type 'mongodb-connection'` | falta o plugin do MongoDB (passo 0, item 5) |
| `Project 'default' home folder 'config/projects/default' does not exist` | o Hop não achou a pasta do projeto `default` dele. No nosso projeto, deixe *Parent project* vazio (passo 5). Para sumir de vez: abra o Hop com dois cliques no `hop-gui.bat` da pasta do Hop e confira se existe `config\projects\default` dentro dela |

Executar pelo terminal, sem abrir a interface (opcional, depois do passo 5):

```
C:\hop\hop-run.bat -j parte3-dw -e dw-local -r local -f "CAMINHO\DO\PROJETO\hop\carga-dw.hwf"
```
