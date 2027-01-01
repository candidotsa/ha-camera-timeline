# Camera Timeline sem Home Assistant

[English](README.md)

A mesma app num contentor Docker, com login próprio: num NAS Synology ou em qualquer computador com
Docker. Feita por IA (Claude). Com o Home Assistant, usa [a app](../README.pt.md), e nunca as duas
com as mesmas câmaras: duas ao mesmo tempo dão-lhes trabalho a mais.

**Versão inicial**, testada com câmaras simuladas e ainda não num Synology verdadeiro. Conta-nos nos
[issues](https://github.com/candidotsa/ha-camera-timeline/issues) como correu.

## O que é preciso

- Câmaras com cartão SD, a gravar sempre, com yi-hack ou com o firmware Dafang 2.6.0 ou mais recente
- Um Synology com DSM 7.2 ou mais recente e o **Container Manager** (aparece no Centro de Pacotes se
  o teu modelo o tiver), ou Docker com Compose, em amd64 ou arm64

## Num Synology

Segue o [passo a passo](SYNOLOGY.pt.md): vai de ver se o NAS serve até ao telemóvel, com o que fazer
quando algo falha.

## Noutro computador com Docker

Põe o `docker-compose.yaml` numa pasta, o `config.yaml` na pasta `data` dentro dela, e corre
`docker compose up -d`. Para atualizar, `docker compose pull && docker compose up -d`.

## A configuração

| Opção | O que faz |
|---|---|
| `users` | `name` e `password` (pelo menos 8 caracteres) de cada pessoa. Com `cameras`, só vê essas |
| `cameras` | `name`, `host`, `username` e `password` da página da câmara, e `port` se não for a 80 |
| `copy_to` | `copies` para copiar os vídeos para o NAS, ou `""` para ficarem só nos cartões |
| `max_gb` | O espaço máximo para as cópias, em GB. As mais antigas são apagadas |
| `keep_free_percent` | Apaga também as mais antigas quando o disco tem menos do que isto livre |
| `max_days` | Apaga as que têm mais dias do que isto. `0` é sem limite |
| `home_assistant` | `url` e `token`, só para marcar o movimento das câmaras Yi (ver abaixo) |

- **O direto** funciona sozinho: cada câmara diz onde está a imagem, se tiver o RTSP ligado. Para usar
  outro, escreve o endereço em `live`, por exemplo `rtsp://192.168.1.50/ch0_0.h264`.
- **Movimento**: a Dafang marca-o sozinha. As Yi não o dizem nas gravações, por isso sem o Home
  Assistant a linha do tempo delas não tem marcas de movimento. Com ele, junta `motion_entity` a cada uma.

## Fora de casa e o microfone

Não abras a porta 8099 à internet: as palavras-passe iam sem proteção. Usa uma VPN (no Synology,
**VPN Server** ou **Tailscale**) ou https.

O botão de falar só funciona por **https**. No Synology: **Painel de Controlo > Portal de Início de
Sessão > Avançadas > Proxy Inverso > Criar**, com HTTPS e uma porta livre na origem, e `http`,
`localhost`, `8099` no destino. Em **Cabeçalho Personalizado**, escolhe **Criar > WebSocket**, senão
não há imagem em direto.

## Bom saber

- As palavras-passe estão no `config.yaml`: só dá acesso à pasta a quem as pode ver.
- Depois de quatro palavras-passe erradas, cada nova tentativa espera mais tempo, até cinco minutos.
- Cada browser fica com a sessão aberta 90 dias depois da última visita. Mudar a palavra-passe de uma
  pessoa fecha a sessão em todos os browsers dela.
