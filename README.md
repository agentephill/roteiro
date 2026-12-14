<p align="center"><img src="assets/capa.png" alt="Roteiro: cole o link de um Reel, receba o seu roteiro na mesma forma" width="100%"></p>

# Roteiro

**Cole o link de um Reel que viralizou. O Claude assiste, mede a forma, separa o que é forma do que é conteúdo, e escreve um vídeo seu, com a sua história e a sua prova. Pega a forma, nunca as falas.**

Funciona com Reels, TikToks, YouTube Shorts e vídeos do X, de até 3 minutos.

---

## O que ele faz

| | |
|---|---|
| 🎬 **Assiste** | Baixa o vídeo, transcreve a fala com o tempo de cada frase, marca cada corte no segundo e lê o texto que aparece na tela. |
| 📏 **Mede a forma** | Quantos planos e quanto dura cada um, quanto dura o gancho, quando a fala começa, quantas palavras por segundo, onde estão as pausas e onde o volume sobe. Em vídeo de animação, sem cortes, ele acha as batidas pela troca do texto na tela. Números, não chute. |
| 🧩 **Separa** | Raio-x em dois blocos: a **forma** que você pode pegar (tipo de gancho, estrutura, ritmo, mecânica) e o **conteúdo** que é do autor (falas, piadas, personagens, números, texto na tela). |
| 🎙 **Pergunta o que é seu** | Uma rodada de até 3 perguntas: o tema, uma história ou prova sua, e a chamada final. Sem prova, ele deixa um espaço `[teu número aqui]` em vez de inventar. |
| 🔀 **Muda de propósito** | Sugere 3 desvios (outro gancho, outro cenário, outra virada) para o vídeo não virar cópia. Dá para misturar 2 Reels: a estrutura de um com o gancho do outro. |
| ✍️ **Escreve e confere** | Roteiro em tabela, teste de cópia e teste de tempo: se o seu texto não cabe no tempo da referência, ele corta. |
| 📦 **Entrega o pacote** | 3 ganchos para testar, legenda, primeiro comentário, palavra-chave, legenda `.srt` e uma página com **teleprompter** para abrir no celular. |
| 📚 **Guarda a forma** | Cada forma analisada vira uma ficha (só a forma, nunca as falas). Depois é só dizer "usa a forma lista-3-erros", sem baixar nada. |

## O que você precisa

- Um **Mac** (só funciona no Mac).
- O **[Claude Code](https://claude.com/claude-code)**, que pede um **plano pago do Claude (Pro ou acima)** ou créditos da API.
- O **[Homebrew](https://brew.sh)**.
- Uns **1 GB livre** no disco: o modelo de transcrição tem ~490 MB, e as ferramentas (ffmpeg, yt-dlp, whisper) ocuparam ~220 MB num Mac de teste. Num Mac sem Homebrew pode ser um pouco mais.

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

- `compara estes 3: <link> <link> <link>`: analisa até 3 vídeos, põe os números lado a lado e recomenda uma forma.
- `usa a forma <nome>`: escreve com uma forma que você já analisou antes, sem baixar o vídeo de novo.
- `mistura esses dois: <link> <link>`: a estrutura de um com o gancho do outro.

**O que você recebe**

- O roteiro em tabela (`Tempo | Fala | Na tela | Corte`), 3 ganchos para testar, a legenda do post, o primeiro comentário e a palavra-chave.
- Na Mesa, em `roteiros/`: uma página `.html` com o roteiro em letra grande e um teleprompter (rola sozinho, play/pausa, velocidade). Ao lado, a legenda `.srt` no ritmo da referência.
- **Para gravar lendo no iPhone:** coloque o `.html` no iCloud Drive (ou mande por AirDrop e salve em Arquivos), abra no app **Arquivos**, toque em compartilhar e escolha **Safari**. A pré-visualização do Arquivos não roda o teleprompter.

**Antes e depois** (mesmo Reel de referência, tema "um agente que responde meus e-mails"):

| Versão antiga: troca o tema, copia o resto | Versão nova: usa a sua história |
|---|---|
| "A partir de hoje, a sua caixa de entrada é minha." *(repete a fala de abertura do original)* | "Segunda de manhã. 312 e-mails sem resposta." *(o seu resultado primeiro)* |
| Os mesmos dois bonecos, a mesma cidade neon | A tela real da sua caixa de entrada |
| Números inventados ("respondido às 8") | Os seus 41 rascunhos, e `[teu print aqui]` onde falta prova |
| Virada igual à do original | Virada com a sua opinião: "ele não manda nada sozinho, e é por isso que funciona" |
| 4 frases iguais às do original | Teste: nenhuma frase copiada |

<sub>Exemplo de um teste real. O seu sai com a sua história e o ritmo do vídeo que você mandar.</sub>

## O que fica no Mac e o que vai para a internet

- **O vídeo** é baixado para uma pasta temporária no seu Mac, analisado ali e **apagado logo depois**. Ele nunca é enviado para nenhum site. A transcrição e a leitura do texto da tela também rodam no Mac.
- **Vai para o Claude** (a Anthropic), porque é ele quem faz a análise e escreve: a transcrição, a legenda do post, o texto lido na tela, os quadros do vídeo e as suas respostas.
- **O download** fala com o site do vídeo (Instagram, TikTok, YouTube ou X). A instalação baixa as ferramentas pelo Homebrew e o modelo de transcrição do Hugging Face.
- **Fica no seu Mac**: o roteiro (`.html` e `.srt`) em `roteiros/` na Mesa, e as fichas de forma em `~/.claude/roteiro/formas/`.
- **O que é apagado e quando**: o vídeo baixado é apagado logo após a análise; quadros e transcrição são apagados no fim da conversa ou, no máximo, na próxima vez que você usar a skill. (Se você fechar a janela antes do fim, a próxima análise apaga as pastas que tenham mais de 2 horas.) Se a análise der erro ou você interromper, a pasta é apagada na hora.

## Bom saber

- **Reel privado ou que pede login:** ele avisa. Baixe o vídeo pelo celular ou pelo navegador e **arraste o arquivo para a janela do Claude Code** (ou cole o caminho do arquivo) no lugar do link. Vídeo gravado em pé no iPhone (`.MOV`) também serve.
- **Vídeo de mais de 3 minutos:** o download é recusado. A skill é feita para vídeos curtos. Se você mandar um arquivo seu mais longo, ele pergunta antes de analisar (até 10 minutos, demora mais).
- **O download falhou de repente:** os sites mudam. Rode `brew upgrade yt-dlp` e tente de novo.
- **Vídeo sem fala ou só com música:** ele avisa que a transcrição não é confiável e trabalha com os cortes, o texto na tela e a legenda.
- **Música por baixo da voz:** as pausas são medidas pelo tempo entre as palavras, e ele avisa que mediu assim.
- **O teste de cópia** aponta qualquer trecho de 4 palavras ou mais em sequência igual à fala, ao texto na tela ou à legenda do original (também quando o original é em outra língua: ele compara com a tradução). É uma checagem automática, **não é garantia jurídica**.
- **Custo:** cada vídeo gasta pouco do seu plano, porque ele olha uma ou duas folhas com os quadros, e não quadro por quadro.

---

<p align="center">Feito por <a href="https://instagram.com/agentephill">@agentephill</a> · Licença MIT</p>
