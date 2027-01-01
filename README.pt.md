# Camera Timeline para Home Assistant

[English](README.md)

Volta atrás no tempo nas câmaras com firmware [yi-hack](https://github.com/roleoroleo) ou
[Dafang](https://github.com/candidotsa/Xiaomi-Dafang-Hacks), como na app original: arrasta a linha
do tempo para qualquer momento do dia e a gravação começa a dar a partir daí.

<p>
  <img src="images/desktop.png" alt="A linha do tempo de uma câmara simulada, com movimentos e cópias" width="64%">
  <img src="images/phone.jpg" alt="Imagem em direto no telemóvel, com as setas para mexer a câmara e o botão para falar" width="30%">
</p>

<sub>À esquerda, uma câmara simulada; à direita, uma câmara real, em direto no telemóvel com a interface em português.</sub>

- Todas as câmaras numa página, também no telemóvel, através do Home Assistant
- Mostra o que as câmaras já gravam nos cartões: não é preciso outro gravador
- Zoom de 24 horas até 10 minutos, velocidade até 8× e botões para saltar entre movimentos
- Imagem em direto pelo go2rtc, com setas para mexer as câmaras que têm motor e um botão para
  falar pela câmara
- Escolhes que câmaras cada utilizador do Home Assistant vê
- Cópias opcionais para um disco, apagando as mais antigas quando está quase cheio

**Versão inicial**, feita por IA (Claude) e testada sobretudo com câmaras simuladas. Conta-nos nas
[issues](https://github.com/candidotsa/ha-camera-timeline/issues) como corre com as tuas.

## Instalação

1. No Home Assistant, vai a **Definições > Apps > Instalar app**, abre o menu no canto superior
   direito, escolhe **Repositórios** e adiciona `https://github.com/candidotsa/ha-camera-timeline`.
2. Instala o **Camera Timeline** (o Home Assistant constrói-o, o que demora alguns minutos).
3. Preenche a [configuração](camera_timeline/DOCS.md#configuration), inicia a app e liga
   **Mostrar na barra lateral**.

Com o Home Assistant em português, as opções aparecem com nomes e descrições em português no
separador Configuração. A [documentação completa](camera_timeline/DOCS.md) está em inglês.

## Sem Home Assistant

Também corre num contentor Docker com login próprio, por exemplo num NAS Synology:
[passo a passo num Synology](docker/SYNOLOGY.pt.md), ou [noutro computador com Docker](docker/README.pt.md).

## Experimentar sem câmaras

`camera_timeline/tests/fake_cameras.py` simula seis câmaras (precisa do ffmpeg). Respondem em
127.0.1.1 a 127.0.1.6, porta 8800, com o utilizador `root` e a palavra-passe `fake`.

## Traduções

Tudo está escrito em inglês, com tradução para português:

| Parte | Ficheiro |
|---|---|
| Opções da app (separador Configuração) | `camera_timeline/translations/<língua>.yaml` |
| A própria página | a tabela `WORDS` em `camera_timeline/app/public/app.js` |

Para acrescentar uma língua, copia as entradas em inglês, traduz e abre um pull request.
