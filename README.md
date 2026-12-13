<p align="center"><img src="assets/capa.png" alt="Roteiro: cole o link de um Reel, receba o seu roteiro na mesma forma" width="100%"></p>

# Roteiro

**Cole o link de um Reel que viralizou. O Claude assiste, separa o que é forma do que é conteúdo, e escreve um vídeo seu, com a sua história e a sua prova. Pega a forma, nunca as falas.**

Funciona com Reels, TikToks, YouTube Shorts e vídeos do X. Roda no seu Mac: o vídeo não vai para nenhum site.

---

## O que ele faz

| | |
|---|---|
| 🎬 **Assiste** | Baixa o vídeo, transcreve a fala com o tempo de cada frase e marca cada corte, no segundo. |
| 🧩 **Separa** | Raio-x em dois blocos: a **forma** que você pode pegar (tipo de gancho, estrutura, ritmo, mecânica) e o **conteúdo** que é do autor (falas, piadas, personagens, números). |
| 🎙 **Pergunta o que é seu** | Uma rodada de até 3 perguntas: o tema, uma história ou prova sua, e a chamada final. Sem prova, ele deixa um espaço `[teu número aqui]` em vez de inventar. |
| 🔀 **Muda de propósito** | Sugere 3 desvios (outro gancho, outro cenário, outra virada) para o vídeo não virar cópia. Dá para misturar 2 Reels: a estrutura de um com o gancho do outro. |
| ✍️ **Escreve e confere** | Roteiro em tabela, pronto para gravar, e um teste automático que aponta qualquer frase igual à do original. |

## Instalar (1 minuto)

Você precisa de um **Mac** com o **[Claude Code](https://claude.com/claude-code)** e o **[Homebrew](https://brew.sh)**.

Abra o Terminal, cole e aperte Enter:

```sh
curl -fsSL https://raw.githubusercontent.com/agentephill/roteiro/main/instalar.sh | sh
```

Na primeira vez, ele baixa o modelo de transcrição (~480 MB). Depois, nunca mais.

> Prefere não mexer no Terminal? Abra o Claude Code e cole:
> `Instala a skill deste repositório: github.com/agentephill/roteiro`

## Usar

Abra o Claude Code e cole o link com o pedido:

```
https://www.instagram.com/reel/... escreve o meu sobre <seu tema>, na mesma forma
```

Ele te faz até 3 perguntas e entrega o roteiro.

**Antes e depois** (mesmo Reel de referência, tema "um agente que responde meus e-mails"):

| Versão antiga: troca o tema, copia o resto | Versão nova: usa a sua história |
|---|---|
| "A partir de hoje, a sua caixa de entrada é minha." *(repete a fala de abertura do original)* | "Segunda de manhã. 312 e-mails sem resposta." *(o seu resultado primeiro)* |
| Os mesmos dois bonecos, a mesma cidade neon | A tela real da sua caixa de entrada |
| Números inventados ("respondido às 8") | Os seus 41 rascunhos, e `[teu print aqui]` onde falta prova |
| Virada igual à do original | Virada com a sua opinião: "ele não manda nada sozinho, e é por isso que funciona" |
| 4 frases iguais às do original | Teste: nenhuma frase copiada |

<sub>Exemplo de um teste real. O seu sai com a sua história e o ritmo do vídeo que você mandar.</sub>

## Bom saber

- **Reel privado ou que pede login:** ele avisa. Baixe o vídeo pelo celular e mande o arquivo no lugar do link.
- **Vídeo sem fala:** ele trabalha com os cortes, o texto na tela e a legenda.
- **Custo:** cada vídeo gasta pouco, porque ele olha uma folha com todos os quadros, e não quadro por quadro.

---

<p align="center">Feito por <a href="https://instagram.com/agentephill">@agentephill</a> · Licença MIT</p>
