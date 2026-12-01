#!/usr/bin/env python3
"""Gera a seção de artigos do site a partir de artigos-fonte/*.md.

Uso:  python3 ferramentas/artigos.py            (gera páginas, lista, sitemap, llms.txt)
      python3 ferramentas/artigos.py --og       (idem, e renderiza as imagens de compartilhamento)

Só biblioteca padrão do Python. Detalhes e passo a passo em ferramentas/LEIA-ME.md.
"""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.join(RAIZ, "artigos-fonte")
SITE = "https://anadebortoli.com.br"
WHATSAPP = "https://wa.me/message/LVHUUN47TTDFE1"
INSTAGRAM = "https://www.instagram.com/anadebortolii/"
MARCA = "Dra. Ana De Bortoli"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# Autora: a mesma entidade em todas as páginas (consistência de dados ajuda busca e IA).
AUTORA = {
    "@type": "Person",
    "@id": SITE + "/#autora",
    "name": "Dra. Ana De Bortoli",
    "alternateName": "Ana Luiza De Bortoli Winckler",
    "jobTitle": "Otorrinolaringologista",
    "url": SITE + "/",
    "image": SITE + "/assets/img/ana-retrato.jpg",
    "alumniOf": [
        {"@type": "CollegeOrUniversity", "name": "Universidade de Caxias do Sul"},
        {"@type": "Hospital", "name": "Hospital Edmundo Vasconcelos"},
    ],
    "hasCredential": [
        {"@type": "EducationalOccupationalCredential", "name": "CRM-SP 221636"},
        {"@type": "EducationalOccupationalCredential", "name": "RQE 136554 (Otorrinolaringologia)"},
    ],
    "knowsAbout": ["Otorrinolaringologia", "Cirurgia de amígdala e adenoide",
                   "Radiofrequência (coblation)", "Cirurgia endoscópica nasal"],
    "sameAs": [INSTAGRAM],
}


# ---------------------------------------------------------------- leitura

def ler_fonte(caminho):
    texto = open(caminho, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", texto, re.S)
    if not m:
        sys.exit(f"{caminho}: falta o cabeçalho entre ---")
    meta = {}
    for linha in m.group(1).splitlines():
        if ":" in linha:
            k, v = linha.split(":", 1)
            meta[k.strip()] = v.strip()
    for campo in ("titulo", "descricao", "slug", "publicado_em", "status"):
        if not meta.get(campo):
            sys.exit(f"{caminho}: falta o campo '{campo}'")
    if meta["status"] not in ("rascunho", "publicado"):
        sys.exit(f"{caminho}: status deve ser rascunho ou publicado")
    if len(meta["descricao"]) > 160:
        sys.exit(f"{caminho}: descricao com {len(meta['descricao'])} caracteres (máximo 160)")
    meta.setdefault("atualizado_em", meta["publicado_em"])
    meta.setdefault("titulo_seo", meta["titulo"])
    meta["corpo_md"] = m.group(2).strip()
    meta["palavras"] = len(re.findall(r"\w+", corpo_sem_referencias(meta["corpo_md"])))
    meta["minutos"] = max(1, round(meta["palavras"] / 200))
    meta["url"] = f"{SITE}/artigos/{meta['slug']}/"
    return meta


def corpo_sem_referencias(md):
    return re.split(r"^## Referências", md, flags=re.M)[0]


# ---------------------------------------------------------------- markdown mínimo

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: link(m.group(1), m.group(2)), t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", t)
    return t


def link(texto, url):
    externo = url.startswith("http") and not url.startswith(SITE)
    alvo = ' target="_blank" rel="noopener"' if externo else ""
    return f'<a href="{url}"{alvo}>{texto}</a>'


def md_para_html(md):
    saida, para, lista = [], [], []

    def fecha():
        if para:
            saida.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if lista:
            saida.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in lista) + "</ul>")
            lista.clear()

    for linha in md.splitlines():
        s = linha.strip()
        if not s:
            fecha()
        elif s.startswith("### "):
            fecha(); saida.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith("## "):
            fecha(); saida.append(f'<h2 id="{ancora(s[3:])}">{inline(s[3:])}</h2>')
        elif re.fullmatch(r"\*\*[^*]+\*\*", s):
            fecha(); saida.append(f"<h3>{inline(s[2:-2])}</h3>")
        elif s.startswith("- "):
            if para:
                fecha()
            lista.append(s[2:])
        elif lista and linha.startswith("  "):
            lista[-1] += " " + s
        else:
            if lista:
                fecha()
            para.append(s)
    fecha()
    return "\n".join(saida)


def ancora(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


# ---------------------------------------------------------------- moldes

def data_br(iso):
    meses = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
    d = dt.date.fromisoformat(iso)
    return f"{d.day} de {meses[d.month - 1]} de {d.year}"


def cabecalho(titulo, descricao, url, robots, og_tipo, og_img, extra_meta="", jsonld=(), css=("base", "artigos")):
    links_css = "\n".join(f'<link rel="stylesheet" href="/assets/css/{c}.css">' for c in css)
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in jsonld)
    e = lambda x: html.escape(x, quote=True)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#E4E1DA">
<link rel="icon" href="/assets/img/monograma.png">
<meta property="og:type" content="{og_tipo}">
<meta property="og:site_name" content="{MARCA}">
<meta property="og:locale" content="pt_BR">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:image" content="{og_img}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(titulo)}">
<meta name="twitter:description" content="{e(descricao)}">
<meta name="twitter:image" content="{og_img}">
{extra_meta}<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Alex+Brush&family=Poppins:ital,wght@0,400;0,500;0,700;1,400;1,700&family=Tinos:ital,wght@0,400;1,400&display=swap" rel="stylesheet">
{links_css}
{ld}
</head>
<body>
<div class="script" aria-hidden="true">cuidar</div>
<header class="topo">
  <div class="topo-dentro">
    <a class="marca" href="/"><img src="/assets/img/monograma.png" alt=""><span>{MARCA}</span></a>
    <nav class="menu">
      <a href="/#cirurgias">Cirurgias</a>
      <a href="/artigos/">Artigos</a>
      <a href="/#formacao">Formação</a>
      <a class="agendar-topo" href="{WHATSAPP}" target="_blank" rel="noopener">Agendar</a>
    </nav>
  </div>
</header>
"""


RODAPE = f"""<footer class="rodape-site">
  Dra. Ana De Bortoli Winckler · Médica<br>
  CRM-SP 221636 · Otorrinolaringologista · RQE 136554<br>
  <a href="{INSTAGRAM}">@anadebortolii</a> · <a href="/hub/">Links</a>
  <p class="aviso-legal">As informações deste site são educativas e não substituem a consulta médica.</p>
</footer>
</body>
</html>
"""


def pagina_artigo(a):
    rascunho = a["status"] == "rascunho"
    og = f"{SITE}/artigos/{a['slug']}/og.png"
    tags = "".join(f'<meta property="article:tag" content="{html.escape(t.strip())}">\n'
                   for t in a.get("palavras_chave", "").split(",") if t.strip())
    extra = (f'<meta name="author" content="{AUTORA["name"]}">\n'
             f'<meta property="article:published_time" content="{a["publicado_em"]}">\n'
             f'<meta property="article:modified_time" content="{a["atualizado_em"]}">\n'
             f'<meta property="article:author" content="{SITE}/">\n{tags}')
    ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": a["titulo"],
        "description": a["descricao"],
        "image": og,
        "datePublished": a["publicado_em"],
        "dateModified": a["atualizado_em"],
        "author": AUTORA,
        "publisher": {"@type": "Person", "@id": SITE + "/#autora", "name": AUTORA["name"]},
        "mainEntityOfPage": {"@type": "WebPage", "@id": a["url"]},
        "inLanguage": "pt-BR",
        "keywords": a.get("palavras_chave", ""),
        "wordCount": a["palavras"],
    }
    trilha = {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Início", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Artigos", "item": SITE + "/artigos/"},
            {"@type": "ListItem", "position": 3, "name": a["titulo"], "item": a["url"]},
        ],
    }
    robots = "noindex, nofollow" if rascunho else "index, follow, max-image-preview:large, max-snippet:-1"
    titulo_seo = a["titulo_seo"] if len(a["titulo_seo"] + " | " + MARCA) > 65 else a["titulo_seo"] + " | " + MARCA
    aviso = ('<p class="aviso-rascunho">Rascunho para revisão da Dra. Ana. Esta página ainda não '
             'aparece na lista de artigos nem no Google.</p>\n') if rascunho else ""
    atualizado = (f' · atualizado em {data_br(a["atualizado_em"])}'
                  if a["atualizado_em"] != a["publicado_em"] else "")
    return cabecalho(titulo_seo, a["descricao"], a["url"], robots, "article", og, extra, (ld, trilha)) + f"""
<main class="artigo">
  {aviso}<nav class="trilha" aria-label="Trilha"><a href="/">Início</a> / <a href="/artigos/">Artigos</a></nav>
  <h1>{html.escape(a["titulo"])}</h1>
  <p class="linha-fina">{html.escape(a["descricao"])}</p>
  <p class="assinatura">Por <a href="/#formacao">Dra. Ana De Bortoli</a>, otorrinolaringologista · <time datetime="{a["publicado_em"]}">{data_br(a["publicado_em"])}</time>{atualizado} · {a["minutos"]} min de leitura</p>
  <article class="corpo">
{md_para_html(a["corpo_md"])}
  </article>
  <aside class="autora">
    <img src="/assets/img/ana-retrato.jpg" alt="Dra. Ana De Bortoli" width="96" height="96" loading="lazy">
    <div>
      <p class="nome">Dra. Ana De Bortoli</p>
      <p>Otorrinolaringologista em São Paulo (CRM-SP 221636 · RQE 136554). Opera amígdala e adenoide com radiofrequência (coblation) e faz cirurgia endoscópica do nariz e dos seios da face, em adultos e crianças.</p>
      <a class="botao principal" href="{WHATSAPP}" target="_blank" rel="noopener"><span class="texto">Agendar consulta pelo WhatsApp</span></a>
    </div>
  </aside>
  <p class="voltar"><a href="/artigos/">Todos os artigos</a></p>
</main>
""" + RODAPE


def pagina_lista(publicados):
    url = SITE + "/artigos/"
    desc = ("Artigos da Dra. Ana De Bortoli, otorrinolaringologista em São Paulo, sobre respiração, "
            "sono, amígdala, adenoide e cirurgia com radiofrequência (coblation).")
    robots = "index, follow" if publicados else "noindex, follow"
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage", "name": "Artigos", "url": url,
        "description": desc, "inLanguage": "pt-BR",
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#site", "name": MARCA, "url": SITE + "/"},
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": a["url"], "name": a["titulo"]}
            for i, a in enumerate(publicados)]},
    }
    if publicados:
        itens = "\n".join(
            f'    <li><a href="/artigos/{a["slug"]}/"><span class="titulo">{html.escape(a["titulo"])}</span>'
            f'<span class="resumo">{html.escape(a["descricao"])}</span>'
            f'<span class="meta">{data_br(a["publicado_em"])} · {a["minutos"]} min de leitura</span></a></li>'
            for a in publicados)
        corpo = f'  <ul class="lista-artigos">\n{itens}\n  </ul>'
    else:
        corpo = '  <p class="vazio">Os primeiros artigos chegam em breve.</p>'
    return cabecalho("Artigos | " + MARCA, desc, url, robots, "website",
                     SITE + "/assets/img/ana-retrato.jpg", jsonld=(ld,)) + f"""
<main class="artigo">
  <p class="rotulo-secao">Artigos</p>
  <h1>Para entender antes da <em>consulta</em></h1>
  <p class="linha-fina">Respiração, sono, ronco, amígdala, adenoide e cirurgia com radiofrequência (coblation), explicados para pacientes e famílias.</p>
{corpo}
</main>
""" + RODAPE


# ---------------------------------------------------------------- arquivos do site

def sitemap(publicados):
    hoje = dt.date.today().isoformat()
    urls = [(SITE + "/", hoje), (SITE + "/hub/", hoje)]
    if publicados:
        urls.append((SITE + "/artigos/", max(a["atualizado_em"] for a in publicados)))
        urls += [(a["url"], a["atualizado_em"]) for a in publicados]
    linhas = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + linhas + "\n</urlset>\n")


def llms(publicados):
    linhas = [
        f"# {MARCA}", "",
        "> Otorrinolaringologista adulto e infantil em São Paulo (CRM-SP 221636, RQE 136554). "
        "Cirurgia de amígdala e adenoide com radiofrequência (coblation) e cirurgia endoscópica do nariz "
        "e dos seios da face. Atendimento particular, consultório na Rua Oscar Freire, 2250, Pinheiros.", "",
        "## Páginas", "",
        f"- [Início]({SITE}/): quem é, o que opera, radiofrequência, formação, consultório e como agendar",
        f"- [Links]({SITE}/hub/): agendar pelo WhatsApp, local de atendimento e Instagram",
    ]
    if publicados:
        linhas += ["", "## Artigos", ""]
        linhas += [f"- [{a['titulo']}]({a['url']}): {a['descricao']}" for a in publicados]
    return "\n".join(linhas) + "\n"


def og_png(a, destino):
    """Imagem de compartilhamento 1200×630 na identidade dela (fundo claro, serifa, monograma)."""
    titulo = html.escape(a["titulo"])
    pagina = f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Alex+Brush&family=Poppins:wght@400;500&family=Tinos:ital@0;1&display=swap" rel="stylesheet">
<style>
*{{margin:0;box-sizing:border-box}} body{{width:1200px;height:630px;background:#E4E1DA;color:#5B4D40;font-family:Poppins,sans-serif;position:relative;overflow:hidden}}
.s{{position:absolute;right:-30px;bottom:-60px;font-family:'Alex Brush';font-size:300px;color:#998C78;opacity:.129}}
.c{{position:absolute;left:90px;top:80px;width:1000px}}
.r{{font-size:18px;letter-spacing:.28em;text-transform:uppercase;color:#998C78}}
h1{{margin-top:34px;font-family:'Times New Roman',Tinos,serif;font-weight:400;font-size:66px;line-height:1.02;letter-spacing:-.035em}}
.a{{position:absolute;left:90px;bottom:70px;display:flex;align-items:center;gap:16px;font-size:20px}}
.a img{{width:44px}}
</style></head><body><div class="s">cuidar</div>
<div class="c"><p class="r">Artigo</p><h1>{titulo}</h1></div>
<div class="a"><img src="file://{RAIZ}/assets/img/monograma.png"><span>Dra. Ana De Bortoli · Otorrinolaringologista</span></div>
</body></html>"""
    with tempfile.TemporaryDirectory() as tmp:
        arq = os.path.join(tmp, "og.html")
        open(arq, "w", encoding="utf-8").write(pagina)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--allow-file-access-from-files", "--virtual-time-budget=4000",
                        "--window-size=1200,630", f"--screenshot={destino}", "file://" + arq],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def grava(caminho, conteudo):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    open(caminho, "w", encoding="utf-8").write(conteudo)
    print("  " + os.path.relpath(caminho, RAIZ))


def main():
    gerar_og = "--og" in sys.argv
    artigos = [ler_fonte(os.path.join(FONTES, f)) for f in sorted(os.listdir(FONTES)) if f.endswith(".md")]
    publicados = sorted([a for a in artigos if a["status"] == "publicado"],
                        key=lambda a: a["publicado_em"], reverse=True)
    for a in artigos:
        pasta = os.path.join(RAIZ, "artigos", a["slug"])
        grava(os.path.join(pasta, "index.html"), pagina_artigo(a))
        og = os.path.join(pasta, "og.png")
        if gerar_og or not os.path.exists(og):
            og_png(a, og)
            print("  " + os.path.relpath(og, RAIZ))
    grava(os.path.join(RAIZ, "artigos", "index.html"), pagina_lista(publicados))
    grava(os.path.join(RAIZ, "sitemap.xml"), sitemap(publicados))
    grava(os.path.join(RAIZ, "llms.txt"), llms(publicados))
    print(f"{len(publicados)} publicado(s), {len(artigos) - len(publicados)} rascunho(s).")


if __name__ == "__main__":
    main()
