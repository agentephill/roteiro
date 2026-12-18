<p align="center"><img src="assets/capa.png" alt="Roteiro: cole o link de um Reel, receba o seu roteiro na mesma forma" width="100%"></p>

# Roteiro

**Cole o link de um Reel que viralizou. O Claude assiste, mede a forma, explica o que cada batida faz e por que ela prende quem assiste, e escreve um vídeo seu, com a sua história e a sua prova. Pega o porquê, nunca as falas.**

A IA costuma escrever mal porque copia os passos de um viral (afirmação forte, lista numerada, CTA) e perde o motivo de cada passo funcionar. Esta skill guarda o motivo.

Funciona com Reels, TikToks, YouTube Shorts e vídeos do X, de até 3 minutos.

---

## O que ele faz

| | |
|---|---|
| 👥 **Conhece o seu público** | Antes de tudo, até 3 perguntas: quem assiste, a dor e o desejo, e as palavras que essas pessoas usam. Ele guarda e usa nas próximas vezes. |
| 🎬 **Assiste** | Baixa o vídeo, transcreve a fala com o tempo de cada frase, marca cada corte no segundo e lê o texto que aparece na tela. |
| 💡 **Explica o vídeo** | Mandou só o link? Ele conta o que o vídeo diz, o que ele cita, o que fazer agora e o que não deu para confirmar. Sem perguntas e sem roteiro. |
| 📏 **Mede a forma** | Quantos planos e quanto dura cada um, quanto dura o gancho, quando a fala começa, palavras por segundo, pausas, se os cortes caem nas pausas e onde o volume sobe. Em vídeo de animação, sem cortes, ele acha as batidas pela troca do texto na tela. |
| 🧠 **Explica o porquê** | Para cada batida: o que ela faz e por que funciona na cabeça de quem assiste (lacuna de curiosidade, quebra de padrão, prova, especificidade, loop aberto, recompensa...). |
| 🧩 **Separa tópico e formato** | O ângulo do assunto (e por que o seu público liga) de um lado; a estrutura e a edição do outro. Dá para pegar o formato de um vídeo e o ângulo de outro. |
| 🌎 **Compara vários nichos** | Até 5 vídeos, do seu nicho e de outros. Mostra o que se repete entre nichos (o que mais funciona) e o que é só de um nicho, e recomenda o que usar. |
| ✍️ **Escreve e confere** | Roteiro com fala e texto na tela lado a lado, e o porquê de cada batida. Três testes: cópia, tempo e **cara de IA**. |
| 🤖 **Tira a cara de IA** | Aponta e reescreve o que soa como texto gerado: "Você já se perguntou...", "não é só X, é Y", três adjetivos seguidos, final motivacional, promessa sem número, frase simétrica demais. |
| 🔎 **Revisa o seu roteiro** | "revisa meu roteiro": nota por batida, o que está fraco e por quê, e reescreve só as linhas que precisam. |
| 📦 **Entrega o pacote** | 3 ganchos para testar, legenda, primeiro comentário, palavra-chave, legenda `.srt` e uma página com **teleprompter** para abrir no celular. |
| 📚 **Guarda a forma** | Cada forma analisada vira uma ficha (só a forma e o porquê, nunca as falas). Depois é só dizer "usa a forma lista-3-erros", sem baixar nada. |

## O que você precisa

- O **[Claude Code](https://claude.com/claude-code)** (plano pago do Claude, Pro ou acima, ou créditos da API) e o **[Homebrew](https://brew.sh)** instalado.
- Uns **1 GB livre** no disco: o modelo de transcrição tem ~490 MB, e as ferramentas (ffmpeg, yt-dlp, whisper) ocupam ~220 MB.

## Instalar (5 a 20 minutos na primeira vez)

Abra o Terminal, cole e aperte Enter:

```sh
curl -fsSL https://raw.githubusercontent.com/agentephill/roteiro/main/instalar.sh | sh
```

O tempo depende da sua internet e do que você já tem: o Homebrew instala ffmpeg, yt-dlp e whisper, e o modelo de transcrição (~490 MB) é baixado uma vez só. Se a internet cair, rode o mesmo comando de novo: o download continua de onde parou. Ele só escreve **Pronto** quando tudo está no lugar; se algo falhar, ele diz em que passo parou. A leitura do texto da tela é opcional: se ela não instalar, ele avisa e o resto funciona.

> Prefere não mexer no Terminal? Abra o Claude Code e cole:
> `Instala a skill deste repositório: github.com/agentephill/roteiro`

## Usar

Abra o Claude Code e cole o link com o pedido:

```
https://www.instagram.com/reel/... escreve o meu sobre <seu tema>, na mesma forma
```

Ele te faz até 3 perguntas e entrega o roteiro.

Outros pedidos:

- `<link>` sozinho, ou `me explica: <link>`: o que o vídeo ensina e o passo a passo para usar.
- `compara estes: <link> <link> <link>`: até 5 vídeos, do seu nicho e de outros. Números lado a lado, o que se repete entre nichos e uma recomendação.
- `mistura esses dois: <link> <link>`: o formato de um com o ângulo ou o gancho do outro.
- `usa a forma <nome>`: escreve com uma forma que você já analisou antes, sem baixar o vídeo de novo.
- `revisa meu roteiro: <cole o roteiro>` (com ou sem links de referência): nota por batida, o porquê do que está fraco, e reescreve só o que precisa.
- `muda meu público`: refaz as 3 perguntas sobre quem assiste.

**O que você recebe**

- O roteiro em tabela (`Tempo | Fala | Na tela | Corte | Por quê`), 3 ganchos para testar, a legenda do post, o primeiro comentário e a palavra-chave.
- Na Mesa, em `roteiros/`: uma página `.html` com o roteiro em letra grande e um teleprompter (rola sozinho, play/pausa, velocidade). Ao lado, a legenda `.srt` no ritmo da referência.
- **Para gravar lendo no celular (iPhone):** coloque o `.html` no iCloud Drive (ou mande por AirDrop e salve em Arquivos), abra no app **Arquivos**, toque em compartilhar e escolha **Safari**. A pré-visualização do Arquivos não roda o teleprompter.

**Antes e depois** (mesmo Reel de referência, tema "um agente que responde meus e-mails"):

| Versão antiga: troca o tema, copia o resto | Versão nova: usa a sua história |
|---|---|
| "A partir de hoje, a sua caixa de entrada é minha." *(repete a fala de abertura do original)* | "Segunda de manhã. 312 e-mails sem resposta." *(o seu resultado primeiro)* |
| Os mesmos dois bonecos, a mesma cidade neon | A tela real da sua caixa de entrada |
| Números inventados ("respondido às 8") | Os seus 41 rascunhos, e `[teu print aqui]` onde falta prova |
| Virada igual à do original | Virada com a sua opinião: "ele não manda nada sozinho, e é por isso que funciona" |
| 4 frases iguais às do original | Teste: nenhuma frase copiada |
| Copia os passos: afirmação, lista, CTA | Guarda o porquê de cada passo: a lacuna de curiosidade do gancho, a prova no meio, a troca no CTA |
| "Você já se perguntou por que...?" e "não é só X, é Y" | Teste anti-IA: abre no fato, sem fórmula de texto gerado |

<sub>As cinco primeiras linhas são de um teste real; as duas últimas mostram o que os testes novos apontam. O seu sai com a sua história e o ritmo do vídeo que você mandar.</sub>

## O que fica no seu computador e o que vai para a internet

- **O vídeo** é baixado para uma pasta temporária no seu computador, analisado ali e **apagado logo depois**. Ele nunca é enviado para nenhum site. A transcrição e a leitura do texto da tela também rodam no seu computador.
- **Vai para o Claude** (a Anthropic), porque é ele quem faz a análise e escreve: a transcrição, a legenda do post, o texto lido na tela, os quadros do vídeo, as suas respostas e o roteiro que você pedir para revisar.
- **O download** fala com o site do vídeo (Instagram, TikTok, YouTube ou X). A instalação baixa as ferramentas pelo Homebrew e o modelo de transcrição do Hugging Face.
- **Fica no seu computador**: o roteiro (`.html` e `.srt`) em `roteiros/` na Mesa, as fichas de forma em `~/.claude/roteiro/formas/` e o perfil do seu público em `~/.claude/roteiro/publico.md`.
- **O que é apagado e quando**: o vídeo baixado é apagado logo após a análise; quadros e transcrição são apagados no fim da conversa ou, no máximo, na próxima vez que você usar a skill. (Se você fechar a janela antes do fim, a próxima análise apaga as pastas que tenham mais de 2 horas.) Se a análise der erro ou você interromper, a pasta é apagada na hora.

## Bom saber

- **Reel privado ou que pede login:** ele avisa. Baixe o vídeo pelo celular ou pelo navegador e **arraste o arquivo para a janela do Claude Code** (ou cole o caminho do arquivo) no lugar do link. Vídeo gravado em pé no iPhone (`.MOV`) também serve.
- **Vídeo de mais de 3 minutos:** o download é recusado. A skill é feita para vídeos curtos. Se você mandar um arquivo seu mais longo, ele pergunta antes de analisar (até 10 minutos, demora mais).
- **O download falhou de repente:** os sites mudam. Rode `brew upgrade yt-dlp` e tente de novo.
- **Vídeo sem fala ou só com música:** ele avisa que a transcrição não é confiável e trabalha com os cortes, o texto na tela e a legenda.
- **Música por baixo da voz:** as pausas são medidas pelo tempo entre as palavras, e ele avisa que mediu assim.
- **O teste de cara de IA** é uma lista de marcas comuns de texto gerado, em português. Ele aponta, o Claude reescreve. Não garante que ninguém vá achar que foi IA; garante que essas marcas não estão lá.
- **O teste de cópia** aponta qualquer trecho de 4 palavras ou mais em sequência igual à fala, ao texto na tela ou à legenda do original (também quando o original é em outra língua: ele compara com a tradução). É uma checagem automática, **não é garantia jurídica**.
- **Custo:** cada vídeo gasta pouco do seu plano, porque ele olha uma ou duas folhas com os quadros, e não quadro por quadro.

## Créditos

- **Princípios de conteúdo** inspirados na skill [content-principles](https://github.com/aiwithremy/content-principles), de Remy Gaskell ([AI with Remy](https://www.instagram.com/aiwithremy)): escrever para uma pessoa só, cada linha fazer querer a próxima, abrir a pergunta antes de responder, trocar o geral pelo específico, desarmar a dúvida que faz rolar a tela. Aquele repositório não tem licença, então nenhum texto foi copiado: as ideias foram reescritas aqui com outras palavras.
- **Análise da edição** inspirada no [rea-video](https://github.com/JuneYaooo/rea-video), de JuneYaooo (licença Apache-2.0): o tipo de imagem de cada plano (rosto, tela gravada, cartão de texto, IA), enquadramento, jump cut e punch-in, se os cortes caem nas pausas da fala, e a diferença entre legenda e texto de destaque. Nenhum código foi copiado; as ideias foram reimplementadas aqui.

---

<p align="center">Feito por <a href="https://instagram.com/agentephill">@agentephill</a> · Grátis, licença MIT</p>
