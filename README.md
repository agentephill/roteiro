<p align="center"><img src="assets/capa.png" alt="Roteiro: cole o link de um Reel, receba o seu roteiro na mesma forma" width="100%"></p>

# Roteiro

**Cole o link de um Reel que viralizou. O Claude assiste, desmonta e escreve o seu roteiro na mesma forma.**

Funciona com Reels, TikToks, YouTube Shorts e vídeos do X. Roda no seu Mac: o vídeo não vai para nenhum site.

---

## O que ele faz

| | |
|---|---|
| 🎬 **Assiste** | Baixa o vídeo, transcreve a fala com o tempo de cada frase e marca cada corte, no segundo. |
| 🧩 **Desmonta** | Mostra o raio-x: gancho, estrutura, ritmo dos cortes, texto na tela e chamada final. |
| ✍️ **Escreve o seu** | Mesma estrutura, mesmo ritmo, mesmo tipo de gancho. O conteúdo é o seu, nunca as falas do outro. |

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

Você recebe:

**1. O raio-x do vídeo**
> **Gancho:** um personagem dá uma ordem ao outro nos 3 primeiros segundos.
> **Estrutura:** diálogo de 36 falas curtas, uma virada no meio, chamada no fim.
> **Ritmo:** um corte a cada ~5 s, legenda grande em cada cena.

**2. O seu roteiro, pronto para gravar**

| Tempo | Fala | Na tela | Corte |
|---|---|---|---|
| 0–3 s | "A partir de hoje, quem responde teus e-mails sou eu." | Personagem A, close | — |
| 3–5 s | "Você? E quem te mandou?" | Personagem B, assustado | corte |
| … | … | … | … |

<sub>Exemplo ilustrativo. O seu sai com o tamanho e o ritmo do vídeo que você mandar.</sub>

## Bom saber

- **Reel privado ou que pede login:** ele avisa. Baixe o vídeo pelo celular e mande o arquivo no lugar do link.
- **Vídeo sem fala:** ele trabalha com os cortes, o texto na tela e a legenda.
- **Custo:** cada vídeo gasta pouco, porque ele olha uma folha com todos os quadros, e não quadro por quadro.

---

<p align="center">Feito por <a href="https://instagram.com/agentephill">@agentephill</a> · Licença MIT</p>
