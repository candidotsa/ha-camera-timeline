# Camera Timeline num Synology, passo a passo

[English](SYNOLOGY.md) · Guia feito por IA (Claude)

Do princípio ao fim são uns 30 minutos. Não é preciso linha de comandos nem Home Assistant. O nome
de um ou outro botão pode mudar com a versão do DSM.

**Versão inicial:** ainda não foi experimentada num Synology verdadeiro. Se algum passo não for como
está aqui, diz-nos nos [issues](https://github.com/candidotsa/ha-camera-timeline/issues).

- [1. Ver se o NAS serve](#1-ver-se-o-nas-serve)
- [2. Preparar as câmaras](#2-preparar-as-câmaras)
- [3. Criar as pastas](#3-criar-as-pastas)
- [4. Escrever a configuração](#4-escrever-a-configuração)
- [5. Criar o projeto](#5-criar-o-projeto)
- [6. Entrar e experimentar](#6-entrar-e-experimentar)
- [7. Ver fora de casa](#7-ver-fora-de-casa)
- [8. Ligar o microfone (HTTPS)](#8-ligar-o-microfone-https)
- [9. Mudar e atualizar](#9-mudar-e-atualizar)
- [Se não funcionar](#se-não-funcionar)

## 1. Ver se o NAS serve

1. Entra no DSM, a página do NAS, com uma conta de administrador.
2. Abre **Painel de Controlo > Centro de Informações**. A versão tem de ser **DSM 7.2** ou mais recente.
3. Abre o **Centro de Pacotes**, procura **Container Manager** e instala-o. Se não aparecer, o teu
   modelo não o suporta, e esta app não funciona nele.
4. Aponta o **endereço do NAS** na rede, por exemplo `192.168.1.10`. Está em **Painel de Controlo >
   Rede > Interface de Rede**.

## 2. Preparar as câmaras

As câmaras precisam de um cartão SD e de um destes firmwares: **yi-hack**, ou o
[**Dafang** 2.6.0 ou mais recente](https://github.com/candidotsa/Xiaomi-Dafang-Hacks).

Para cada câmara:

1. Abre a página dela no browser e **aponta o endereço**, por exemplo `http://192.168.1.50`. Se tiver
   um número no fim, como em `http://192.168.1.50:8080`, esse número é a **porta**: aponta-o também.
2. Aponta o **utilizador e a palavra-passe** com que entras nessa página.
3. Põe-na a **gravar sempre**:
   - yi-hack: desliga **Save Video on Motion**.
   - Dafang: liga **Live > Record all the time**.
4. Para ver em direto, confirma que o **RTSP** está ligado.
5. No router, reserva um **endereço fixo** para cada câmara. Se o endereço mudar, a app deixa de a
   encontrar.

## 3. Criar as pastas

**Para a configuração:**

1. Abre o **File Station**. A pasta partilhada `docker` já deve existir, criada pelo Container Manager.
   Se não existir, cria-a como a seguinte.
2. Dentro de `docker`, cria a pasta `camera-timeline`.
3. Dentro de `camera-timeline`, cria a pasta `data`.

**Para as cópias dos vídeos:**

4. Abre **Painel de Controlo > Pasta Partilhada > Criar**.
5. Dá-lhe o nome `cameras` e escolhe o volume, normalmente **Volume 1**. O resto pode ficar como está.

No fim tens de ter estas duas pastas, com os nomes em minúsculas:

```
docker/camera-timeline/data
cameras
```

## 4. Escrever a configuração

1. No computador, abre um editor de texto simples (no Windows, o **Bloco de Notas**). O Word não serve.
2. Cola isto:

```yaml
users:
  - name: ana
    password: "escolhe uma palavra-passe"

cameras:
  - name: Entrada
    host: 192.168.1.50
    username: root
    password: "a palavra-passe da câmara"
  - name: Jardim
    host: 192.168.1.51
    username: root
    password: "a palavra-passe da câmara"

copy_to: copies
max_gb: 200
keep_free_percent: 10
```

3. Muda o que é teu:
   - Em `users`, o **nome e a palavra-passe com que vais entrar na app**, com pelo menos 8 caracteres.
     Não uses a do NAS nem a das câmaras.
   - Em `cameras`, cada câmara com o nome que quiseres, o endereço (`host`, sem `http://`), o
     utilizador e a palavra-passe da página dela. Para mais câmaras, repete as quatro linhas.
   - Se o endereço de uma câmara tinha porta, junta uma linha `port: 8080` por baixo do `host`.
   - Em `max_gb`, o espaço máximo para as cópias. Cada câmara gasta cerca de **22 GB por dia** a
     2000 kbps: 200 GB dão uns 4 dias com duas câmaras. Quando enche, apaga as mais antigas.
4. Três cuidados, porque este ficheiro é exigente:
   - Alinha com **espaços**, nunca com a tecla Tab, e deixa as linhas alinhadas como no exemplo.
   - Deixa as palavras-passe entre aspas. Se alguma tiver `"` ou `\`, usa aspas simples: `'assim'`.
   - Deixa um espaço depois dos dois pontos.
5. Grava com o nome exato **`config.yaml`**. No Bloco de Notas, em **Guardar com o tipo**, escolhe
   **Todos os ficheiros**, senão fica `config.yaml.txt` e a app não o encontra.
6. No **File Station**, abre `docker/camera-timeline/data` e arrasta para lá o `config.yaml`.

**Para mais pessoas**, junta-as em `users`. Com `cameras`, a pessoa só vê essas; sem isso, vê todas:

```yaml
users:
  - name: ana
    password: "a palavra-passe da ana"
  - name: rui
    password: "a palavra-passe do rui"
    cameras: Jardim
```

## 5. Criar o projeto

1. Abre o **Container Manager**, escolhe **Projeto** à esquerda e carrega em **Criar**.
2. Em **Nome do projeto**, escreve `camera-timeline`.
3. Em **Caminho**, carrega em **Definir caminho** e escolhe a pasta `docker/camera-timeline`. Não é a `data`.
4. Em **Origem**, escolhe **Criar docker-compose.yml**.
5. Cola isto na caixa que aparece:

```yaml
services:
  camera-timeline:
    image: ghcr.io/candidotsa/camera-timeline:latest
    container_name: camera-timeline
    restart: unless-stopped
    ports:
      - "8099:8099"
    environment:
      TZ: Europe/Lisbon
    volumes:
      - ./data:/data
      - /volume1/cameras:/media/copies
    depends_on:
      - go2rtc

  go2rtc:
    image: alexxit/go2rtc:1.11.0
    container_name: camera-timeline-go2rtc
    restart: unless-stopped
```

6. Só há duas coisas a verificar:
   - **O fuso horário**, em `TZ`. Tem de ser o mesmo das câmaras. Nos Açores é `Atlantic/Azores`, no
     Brasil pode ser `America/Sao_Paulo`.
   - **A pasta das cópias**, em `/volume1/cameras`. Se a criaste noutro volume ou com outro nome, muda
     só a parte antes dos dois pontos, por exemplo `/volume2/videos:/media/copies`.
7. Carrega em **Seguinte**. Se perguntar por um **portal Web**, deixa desligado e segue.
8. Confirma que está escolhido para iniciar o projeto depois de o criar e carrega em **Concluído**.
9. O NAS vai buscar as imagens, o que pode demorar uns minutos. No fim deve aparecer `Exit Code: 0`, e
   em **Projeto** o `camera-timeline` fica com a bola verde.

## 6. Entrar e experimentar

1. No browser, abre `http://ENDEREÇO-DO-NAS:8099`, por exemplo `http://192.168.1.10:8099`.
2. Entra com o nome e a palavra-passe que puseste em `users`.
3. Da primeira vez, a app demora uns minutos a ler os cartões. As câmaras aparecem em cima e as
   gravações em azul na linha do tempo.
4. Arrasta a linha do tempo para uma hora qualquer e carrega em reproduzir.
5. Carrega em **Direto** para ver a câmara agora. Nas que têm motor aparecem setas.
6. Passados uns minutos, abre a pasta `cameras` no File Station: devem começar a aparecer vídeos, numa
   pasta por câmara. Na linha do tempo, o que já foi copiado fica com uma linha verde por baixo.

**No telemóvel:** abre o mesmo endereço no browser, ligado ao Wi-Fi de casa, e usa **Adicionar ao ecrã
principal** no menu do browser.

## 7. Ver fora de casa

**Não abras a porta 8099 no router.** O caminho mais simples e seguro é uma VPN. Com o Tailscale, que é
grátis para uso pessoal:

1. No **Centro de Pacotes**, instala o **Tailscale**, abre-o e cria conta ou entra.
2. Instala a app **Tailscale** no telemóvel e entra com a mesma conta.
3. Na app do telemóvel, vê o endereço do NAS, que começa por `100.`
4. Com o Tailscale ligado, abre `http://100.x.y.z:8099` no telemóvel.

## 8. Ligar o microfone (HTTPS)

Só é preciso para **falar pela câmara**: os browsers não dão o microfone a páginas sem HTTPS. Tudo o
resto funciona sem isto.

1. Precisas de um nome com certificado para o NAS. Se não tens, cria-o em **Painel de Controlo > Acesso
   Externo > DDNS > Adicionar**, com o fornecedor **Synology**, e aceita o certificado Let's Encrypt.
   Ficas com um nome como `aminhacasa.synology.me`.
2. Abre **Painel de Controlo > Portal de Início de Sessão > Avançadas > Proxy Inverso** e carrega em **Criar**.
3. Preenche:

   | | Origem | Destino |
   |---|---|---|
   | Protocolo | HTTPS | HTTP |
   | Nome do anfitrião | o nome do passo 1 | `localhost` |
   | Porta | `8098` | `8099` |

4. Abre o separador **Cabeçalho Personalizado**, carrega em **Criar > WebSocket** e grava. Sem isto não
   há imagem em direto.
5. Abre `https://aminhacasa.synology.me:8098`. Se não abrir em casa, o teu router não deixa usar esse
   nome por dentro da rede.

Se abrires esta porta no router, qualquer pessoa na internet chega à página de entrada: usa
palavras-passe longas. Com VPN não precisas de a abrir.

## 9. Mudar e atualizar

**Mudar câmaras ou pessoas:** altera o `config.yaml` no computador e envia-o outra vez para
`docker/camera-timeline/data`, substituindo o antigo. A app dá por isso em segundos e recomeça sozinha.
Se o ficheiro tiver um erro, continua com a configuração anterior.

**Atualizar a app:**

1. No Container Manager, abre **Imagem**. Quando houver uma versão nova, aparece **Atualização
   disponível** ao lado de `ghcr.io/candidotsa/camera-timeline`.
2. Carrega aí e confirma. A configuração, a lista e os vídeos ficam como estavam.

**Remover:** em **Projeto**, escolhe o `camera-timeline`, depois **Ação > Parar** e **Ação > Eliminar**.
Os vídeos copiados ficam na pasta `cameras` até os apagares.

## Se não funcionar

A maior parte das respostas está no registo: **Container Manager > Contentor > camera-timeline >
Registo**.

| O que acontece | O que fazer |
|---|---|
| O projeto falha com `Bind mount failed` | Uma das pastas do passo 3 não existe, ou o nome não é igual ao do texto do projeto. Cria-a e usa **Ação > Compilar** |
| O projeto falha com `port is already allocated` | Outro programa usa a porta 8099. Muda para `"8100:8099"` e abre com `:8100` |
| O projeto falha com `denied` ou `unauthorized` | A imagem não está acessível. Avisa nos [issues](https://github.com/candidotsa/ha-camera-timeline/issues) |
| A página não abre | Vê se a bola está verde em **Projeto**. Se usas a firewall do DSM, deixa passar a porta 8099 na rede de casa |
| «Ainda ninguém pode entrar» | O `config.yaml` não está na pasta `data`, chama-se `config.yaml.txt`, ou a palavra-passe tem menos de 8 caracteres |
| O registo diz `has a problem: line 7` | Há um erro nessa linha ou na de cima: normalmente um Tab, linhas desalinhadas ou aspas por fechar |
| «Demasiadas tentativas» | Espera o tempo que a página diz. Depois de quatro erros, cada tentativa espera mais |
| «A câmara recusou o utilizador ou a palavra-passe» | Experimenta os mesmos dados na página da própria câmara |
| «A câmara não responde» | Vê se a página dela abre no browser, se o endereço mudou e se falta o `port` |
| «Sem imagem em direto» | Liga o RTSP na câmara. Se só falha por HTTPS, falta o **WebSocket** do passo 8 |
| As horas estão erradas | O `TZ` do projeto e o fuso horário da câmara têm de ser iguais |
| Não aparecem cópias | Espera uns minutos: a app copia devagar e para enquanto alguém está a ver essa câmara |
| Não há marcas de movimento nas Yi | É normal sem o Home Assistant: as Yi não dizem o movimento nas gravações |

Ao pedir ajuda, junta o registo, mas **nunca o `config.yaml`**, porque tem as palavras-passe.
