# Ferramentas do site

## `artigos.py`: a seção de artigos

Cada artigo é um arquivo em `artigos-fonte/<slug>.md`: um cabeçalho entre `---` e o texto em
markdown simples (`##` e `###`, parágrafos, listas com `- `, `**negrito**`, `*itálico*`,
`[link](url)`). Uma linha só em negrito vira subtítulo. O título vem do cabeçalho, nunca do
texto. A última seção é `## Referências`, que fica fora da contagem do tempo de leitura.

```
---
titulo: o H1, em forma de pergunta ou com as palavras que a pessoa busca
titulo_seo: versão curta para o Google (se passar de 65 com o nome, sai sem o nome)
descricao: até 160 caracteres; já responde, vira o subtítulo e o texto do Google
slug: endereco-do-artigo
publicado_em: AAAA-MM-DD
atualizado_em: AAAA-MM-DD
status: rascunho        (ou publicado)
palavras_chave: separadas, por, vírgula
---
```

Depois de criar ou mudar um artigo: `python3 ferramentas/artigos.py` (com `--og` para refazer as
imagens de compartilhamento) e commit de tudo o que mudou.

O script gera:

- `artigos/<slug>/index.html`: a página, com canonical, Open Graph, `BlogPosting` e
  `BreadcrumbList` em JSON-LD, a autora como entidade (CRM, RQE, formação, Instagram), o tempo de
  leitura (palavras ÷ 200) e um único chamado para agendar;
- `artigos/<slug>/og.png`: a imagem de compartilhamento, 1200×630, na identidade dela;
- `artigos/index.html`: a lista (`CollectionPage` com `ItemList`);
- `sitemap.xml` e `llms.txt`: só com o que está publicado.

**Rascunho** fica no ar com `noindex`, fora da lista, do sitemap e do `llms.txt`, e com um aviso
no topo: é o endereço para a Dra. Ana revisar no celular. **Publicar** é trocar `status:` para
`publicado` e acertar `publicado_em` para o dia; quando o primeiro artigo for publicado, o link
"Artigos" entra no menu da home (`index.html`).

## Régua de texto (resumo)

- Uma tese por artigo; os `##` são os passos da explicação, com as palavras de quem busca.
- A abertura já responde; o fim diz o que fazer, não resume.
- Nada de promessa, comparação de técnica ou número sem fonte. Conteúdo médico é da Dra. Ana:
  só publica com o sim dela.
- Pelo menos um link interno quando houver artigo ou seção relacionada, e o artigo antigo ganha
  o link de volta.
- Referências no fim, com autor, revista e ano conferidos na fonte.

## Depois de publicar

1. Reenviar o `sitemap.xml` no Google Search Console da propriedade do site.
2. Pedir a indexação do endereço novo na inspeção de URL do Search Console.
3. Uma vez por mês, perguntar a ChatGPT, Gemini e Perplexity as dúvidas que os artigos respondem,
   sem citar o nome dela, e anotar se o site aparece.
