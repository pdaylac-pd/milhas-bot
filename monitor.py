import requests
from bs4 import BeautifulSoup
import json
import os
import time
from datetime import datetime
import re

# ============================================================
# CONFIGURAÇÃO
# ============================================================
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8595604968:AAHZVbmcKCGa2OvYvdCThrZJduzMDFPRBV8")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "5739429758")
BONUS_MINIMO = 20  # % mínimo de bônus para alertar
# ============================================================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

ESTADO_FILE = "promocoes_vistas.json"

# Palavras-chave gerais de transferência e bônus
PALAVRAS_TRANSFERENCIA = [
    "transferência", "transferencia", "transfer",
    "bônus", "bonus", "bonificação", "bonificacao",
    "promoção", "promocao", "oferta", "especial"
]

# Programas de origem monitorados
PROGRAMAS_ORIGEM = [
    "itaú", "itau", "iupp",
    "livelo",
    "c6", "c6 bank", "c6bank",
    "bradesco", "next",
    "santander", "esfera"
]

# Destino alvo
PROGRAMA_DESTINO = ["smiles", "gol smiles"]

def carregar_estado():
    if os.path.exists(ESTADO_FILE):
        with open(ESTADO_FILE, "r") as f:
            return json.load(f)
    return {}

def salvar_estado(estado):
    with open(ESTADO_FILE, "w") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)

def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": mensagem,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        return r.status_code == 200
    except Exception as e:
        print(f"Erro ao enviar Telegram: {e}")
        return False

def extrair_percentual(texto):
    padrao = re.findall(r'(\d+)\s*%', texto)
    return max([int(p) for p in padrao]) if padrao else 0

def eh_relevante(titulo):
    """Verifica se o título é relevante para transferência com bônus para Smiles"""
    titulo_lower = titulo.lower()
    
    # Deve mencionar Smiles como destino
    tem_smiles = any(p in titulo_lower for p in PROGRAMA_DESTINO)
    
    # Deve mencionar transferência ou bônus
    tem_transferencia = any(p in titulo_lower for p in PALAVRAS_TRANSFERENCIA)
    
    # Deve mencionar pelo menos um programa de origem OU ter bônus/transferência + smiles
    tem_origem = any(p in titulo_lower for p in PROGRAMAS_ORIGEM)
    
    return tem_smiles and tem_transferencia

def identificar_origem(titulo):
    """Identifica o programa de origem da transferência"""
    titulo_lower = titulo.lower()
    origens = []
    mapa = {
        "itaú": ["itaú", "itau", "iupp"],
        "Livelo": ["livelo"],
        "C6 Bank": ["c6 bank", "c6bank", "c6"],
        "Bradesco": ["bradesco", "next"],
        "Santander": ["santander", "esfera"],
    }
    for nome, variantes in mapa.items():
        if any(v in titulo_lower for v in variantes):
            origens.append(nome)
    return " + ".join(origens) if origens else "Programa não identificado"

def scrape_artigos(url, seletores=None):
    """Função genérica de scraping"""
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        artigos = []
        elementos = soup.find_all("article") or soup.find_all("div", class_=re.compile(r"post|card|article|item"))
        
        for el in elementos[:25]:
            titulo_el = el.find(["h2", "h3", "h1"])
            link_el = el.find("a", href=True)
            if titulo_el:
                titulo = titulo_el.get_text(strip=True)
                link = link_el["href"] if link_el else url
                if titulo:
                    artigos.append({"titulo": titulo, "link": link})
        return artigos
    except Exception as e:
        print(f"Erro ao acessar {url}: {e}")
        return []

# ============================================================
# FONTES DE MONITORAMENTO
# ============================================================

def verificar_melhores_destinos():
    promos = []
    urls = [
        "https://www.melhoresdestinos.com.br/categoria/milhas/smiles",
        "https://www.melhoresdestinos.com.br/categoria/milhas/transferencia-de-pontos",
    ]
    for url in urls:
        for artigo in scrape_artigos(url):
            if eh_relevante(artigo["titulo"]):
                artigo["fonte"] = "Melhores Destinos"
                artigo["percentual"] = extrair_percentual(artigo["titulo"])
                promos.append(artigo)
    print(f"[Melhores Destinos] {len(promos)} promoções relevantes")
    return promos

def verificar_maxmilhas():
    promos = []
    url = "https://blog.maxmilhas.com.br/milhas/smiles"
    for artigo in scrape_artigos(url):
        if eh_relevante(artigo["titulo"]):
            artigo["fonte"] = "MaxMilhas Blog"
            artigo["percentual"] = extrair_percentual(artigo["titulo"])
            promos.append(artigo)
    print(f"[MaxMilhas] {len(promos)} promoções relevantes")
    return promos

def verificar_passageiro_de_primeira():
    promos = []
    urls = [
        "https://passageirodeprimeira.com/category/milhas-aereas/smiles/",
        "https://passageirodeprimeira.com/category/milhas-aereas/transferencia-de-pontos/",
    ]
    for url in urls:
        for artigo in scrape_artigos(url):
            if eh_relevante(artigo["titulo"]):
                artigo["fonte"] = "Passageiro de Primeira"
                artigo["percentual"] = extrair_percentual(artigo["titulo"])
                promos.append(artigo)
    print(f"[Passageiro de Primeira] {len(promos)} promoções relevantes")
    return promos

def verificar_pontosmilhas():
    promos = []
    urls = [
        "https://blog.pontosmilhas.com.br/smiles/",
        "https://blog.pontosmilhas.com.br/transferencia/",
    ]
    for url in urls:
        for artigo in scrape_artigos(url):
            titulo_lower = artigo["titulo"].lower()
            tem_bonus = any(p in titulo_lower for p in ["bônus", "bonus", "bonificação", "promoção", "transferência"])
            tem_smiles = "smiles" in titulo_lower
            if tem_smiles and tem_bonus:
                artigo["fonte"] = "PontosMilhas"
                artigo["percentual"] = extrair_percentual(artigo["titulo"])
                promos.append(artigo)
    print(f"[PontosMilhas] {len(promos)} promoções relevantes")
    return promos

def verificar_livelo_blog():
    promos = []
    urls = [
        "https://www.livelo.com.br/blog/categoria/milhas",
        "https://www.livelo.com.br/blog/categoria/transferencia",
    ]
    for url in urls:
        for artigo in scrape_artigos(url):
            titulo_lower = artigo["titulo"].lower()
            tem_bonus = any(p in titulo_lower for p in ["bônus", "bonus", "smiles", "transferência", "promoção"])
            if tem_bonus:
                artigo["fonte"] = "Livelo Blog"
                artigo["percentual"] = extrair_percentual(artigo["titulo"])
                promos.append(artigo)
    print(f"[Livelo Blog] {len(promos)} promoções relevantes")
    return promos

def verificar_smiles_site():
    promos = []
    urls = [
        "https://www.smiles.com.br/bancos",
        "https://www.smiles.com.br/acumule-milhas/transferencia-de-pontos",
    ]
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            
            # Busca por textos de bônus na página
            textos = soup.find_all(string=re.compile(r'\d+\s*%.*bônus|bônus.*\d+\s*%', re.IGNORECASE))
            for texto in textos[:10]:
                pct = extrair_percentual(texto)
                if pct >= BONUS_MINIMO:
                    promos.append({
                        "fonte": "Smiles.com.br",
                        "titulo": texto.strip()[:120],
                        "link": url,
                        "percentual": pct
                    })
        except Exception as e:
            print(f"Erro Smiles: {e}")
    print(f"[Smiles.com.br] {len(promos)} promoções relevantes")
    return promos

# ============================================================
# ENGINE PRINCIPAL
# ============================================================

def verificar_promocoes():
    print(f"\n{'='*50}")
    print(f"🔍 Verificando em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print(f"{'='*50}")
    
    estado = carregar_estado()
    novas_promos = []
    
    todas = []
    todas.extend(verificar_melhores_destinos())
    todas.extend(verificar_maxmilhas())
    todas.extend(verificar_passageiro_de_primeira())
    todas.extend(verificar_pontosmilhas())
    todas.extend(verificar_livelo_blog())
    todas.extend(verificar_smiles_site())
    
    for promo in todas:
        chave = f"{promo['fonte']}_{promo['titulo'][:60]}"
        bonus_ok = promo["percentual"] == 0 or promo["percentual"] >= BONUS_MINIMO
        
        if chave not in estado and bonus_ok:
            novas_promos.append(promo)
            estado[chave] = datetime.now().isoformat()
    
    if novas_promos:
        print(f"🚨 {len(novas_promos)} novas promoções!")
        for promo in novas_promos:
            emoji = "🔥" if promo["percentual"] >= 100 else "⭐" if promo["percentual"] >= 50 else "✈️"
            bonus_txt = f" — <b>{promo['percentual']}% de bônus</b>" if promo["percentual"] > 0 else ""
            origem = identificar_origem(promo["titulo"])
            
            mensagem = (
                f"{emoji} <b>PROMOÇÃO SMILES DETECTADA</b>{bonus_txt}\n\n"
                f"🏦 <b>Origem:</b> {origem} → Smiles\n"
                f"📰 <b>Fonte:</b> {promo['fonte']}\n"
                f"📌 <b>Título:</b> {promo['titulo']}\n"
                f"🔗 <b>Link:</b> {promo['link']}\n\n"
                f"⏰ {datetime.now().strftime('%d/%m/%Y às %H:%M')}"
            )
            
            if enviar_telegram(mensagem):
                print(f"✅ Alerta enviado: {promo['titulo'][:60]}")
            time.sleep(1)
        
        salvar_estado(estado)
    else:
        print("✅ Nenhuma promoção nova encontrada")
    
    return len(novas_promos)

if __name__ == "__main__":
    print("🚀 Bot de Monitoramento de Milhas — Smiles")
    print(f"📊 Bônus mínimo: {BONUS_MINIMO}%")
    print(f"🏦 Programas: Itaú, Livelo, C6 Bank, Bradesco, Santander")
    verificar_promocoes()
