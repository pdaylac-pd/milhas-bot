import requests
from bs4 import BeautifulSoup
import json
import os
import time
import schedule
from datetime import datetime
import re

# ============================================================
# CONFIGURAÇÃO — preencha com seus dados
# ============================================================
TELEGRAM_TOKEN = "8595604968:AAHZVbmcKCGa2OvYvdCThrZJduzMDFPRBV8"
TELEGRAM_CHAT_ID = "5739429758"
BONUS_MINIMO = 80  # % mínimo de bônus para alertar (ex: 80%)
INTERVALO_HORAS = 6  # verificar a cada X horas
# ============================================================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

ESTADO_FILE = "promocoes_vistas.json"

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
        "parse_mode": "HTML"
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        return r.status_code == 200
    except Exception as e:
        print(f"Erro ao enviar Telegram: {e}")
        return False

def extrair_percentual(texto):
    """Extrai percentual de bônus de um texto"""
    padrao = re.findall(r'(\d+)\s*%', texto)
    if padrao:
        return max([int(p) for p in padrao])
    return 0

def verificar_melhores_destinos():
    """Monitora blog Melhores Destinos por promoções Smiles+Itaú"""
    promos = []
    try:
        urls = [
            "https://www.melhoresdestinos.com.br/categoria/milhas/smiles",
            "https://www.melhoresdestinos.com.br/categoria/milhas/transferencia-de-pontos",
        ]
        for url in urls:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            
            artigos = soup.find_all("article") or soup.find_all("div", class_=re.compile(r"post|article|card"))
            
            for artigo in artigos[:20]:
                titulo_el = artigo.find(["h2", "h3", "h1", "a"])
                if not titulo_el:
                    continue
                titulo = titulo_el.get_text(strip=True)
                link_el = artigo.find("a", href=True)
                link = link_el["href"] if link_el else url
                
                # Filtra por palavras-chave relevantes
                palavras = ["smiles", "itaú", "itau", "bônus", "bonus", "transferência", "transferencia", "promoção", "promocao"]
                titulo_lower = titulo.lower()
                
                if any(p in titulo_lower for p in palavras):
                    percentual = extrair_percentual(titulo)
                    promos.append({
                        "fonte": "Melhores Destinos",
                        "titulo": titulo,
                        "link": link,
                        "percentual": percentual
                    })
        
        print(f"[Melhores Destinos] {len(promos)} promoções encontradas")
    except Exception as e:
        print(f"Erro Melhores Destinos: {e}")
    
    return promos

def verificar_maxmilhas():
    """Monitora blog MaxMilhas por promoções"""
    promos = []
    try:
        url = "https://blog.maxmilhas.com.br/milhas/smiles"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        artigos = soup.find_all(["article", "div"], class_=re.compile(r"post|card|article"))
        
        for artigo in artigos[:15]:
            titulo_el = artigo.find(["h2", "h3", "h1"])
            if not titulo_el:
                continue
            titulo = titulo_el.get_text(strip=True)
            link_el = artigo.find("a", href=True)
            link = link_el["href"] if link_el else url
            
            palavras = ["smiles", "itaú", "itau", "bônus", "bonus", "transferência", "transferencia"]
            if any(p in titulo.lower() for p in palavras):
                percentual = extrair_percentual(titulo)
                promos.append({
                    "fonte": "MaxMilhas Blog",
                    "titulo": titulo,
                    "link": link,
                    "percentual": percentual
                })
        
        print(f"[MaxMilhas] {len(promos)} promoções encontradas")
    except Exception as e:
        print(f"Erro MaxMilhas: {e}")
    
    return promos

def verificar_passageiro_de_primeira():
    """Monitora Passageiro de Primeira"""
    promos = []
    try:
        url = "https://passageirodeprimeira.com/category/milhas-aereas/smiles/"
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        
        artigos = soup.find_all("article")
        for artigo in artigos[:15]:
            titulo_el = artigo.find(["h2", "h3"])
            if not titulo_el:
                continue
            titulo = titulo_el.get_text(strip=True)
            link_el = artigo.find("a", href=True)
            link = link_el["href"] if link_el else url
            
            palavras = ["itaú", "itau", "bônus", "bonus", "transferência", "transferencia", "promoção"]
            if any(p in titulo.lower() for p in palavras):
                percentual = extrair_percentual(titulo)
                promos.append({
                    "fonte": "Passageiro de Primeira",
                    "titulo": titulo,
                    "link": link,
                    "percentual": percentual
                })
        
        print(f"[Passageiro de Primeira] {len(promos)} promoções encontradas")
    except Exception as e:
        print(f"Erro Passageiro de Primeira: {e}")
    
    return promos

def verificar_promocoes():
    print(f"\n{'='*50}")
    print(f"🔍 Verificando promoções em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    print(f"{'='*50}")
    
    estado = carregar_estado()
    novas_promos = []
    
    # Coleta de todas as fontes
    todas_promos = []
    todas_promos.extend(verificar_melhores_destinos())
    todas_promos.extend(verificar_maxmilhas())
    todas_promos.extend(verificar_passageiro_de_primeira())
    
    for promo in todas_promos:
        chave = f"{promo['fonte']}_{promo['titulo'][:50]}"
        
        # Verifica se é nova e se atinge o bônus mínimo
        ja_vista = chave in estado
        bônus_ok = promo["percentual"] == 0 or promo["percentual"] >= BONUS_MINIMO
        
        if not ja_vista and bônus_ok:
            novas_promos.append(promo)
            estado[chave] = datetime.now().isoformat()
    
    # Envia alertas
    if novas_promos:
        print(f"🚨 {len(novas_promos)} novas promoções encontradas!")
        
        for promo in novas_promos:
            emoji = "🔥" if promo["percentual"] >= 100 else "✈️"
            bonus_txt = f" — <b>{promo['percentual']}% de bônus</b>" if promo["percentual"] > 0 else ""
            
            mensagem = (
                f"{emoji} <b>PROMOÇÃO DE MILHAS DETECTADA</b>{bonus_txt}\n\n"
                f"📰 <b>Fonte:</b> {promo['fonte']}\n"
                f"📌 <b>Título:</b> {promo['titulo']}\n"
                f"🔗 <b>Link:</b> {promo['link']}\n\n"
                f"⏰ {datetime.now().strftime('%d/%m/%Y às %H:%M')}"
            )
            
            if enviar_telegram(mensagem):
                print(f"✅ Alerta enviado: {promo['titulo'][:60]}")
            else:
                print(f"❌ Falha ao enviar alerta")
            
            time.sleep(1)
        
        salvar_estado(estado)
    else:
        print("✅ Nenhuma promoção nova encontrada")
    
    return len(novas_promos)

def teste_telegram():
    """Testa se o Telegram está configurado corretamente"""
    msg = (
        "🤖 <b>Bot de Milhas ativo!</b>\n\n"
        "✅ Configuração OK\n"
        f"🔍 Monitorando promoções Smiles + Itaú\n"
        f"⚡ Bônus mínimo configurado: {BONUS_MINIMO}%\n"
        f"⏱ Verificando a cada {INTERVALO_HORAS}h\n\n"
        "Aguardando promoções... ✈️"
    )
    return enviar_telegram(msg)

if __name__ == "__main__":
    print("🚀 Iniciando Bot de Monitoramento de Milhas")
    print(f"📊 Bônus mínimo: {BONUS_MINIMO}%")
    print(f"⏱  Intervalo: a cada {INTERVALO_HORAS} horas")
    
    # Teste inicial do Telegram
    if TELEGRAM_TOKEN == "SEU_TOKEN_AQUI":
        print("\n⚠️  Configure seu TELEGRAM_TOKEN e TELEGRAM_CHAT_ID antes de rodar!")
    else:
        print("\n📱 Testando conexão com Telegram...")
        if teste_telegram():
            print("✅ Telegram OK!")
        else:
            print("❌ Erro no Telegram — verifique o token e chat_id")
    
    # Primeira verificação imediata
    verificar_promocoes()
    
    # Agenda verificações periódicas
    schedule.every(INTERVALO_HORAS).hours.do(verificar_promocoes)
    
    print(f"\n⏰ Próxima verificação em {INTERVALO_HORAS} horas")
    print("💡 Pressione Ctrl+C para parar\n")
    
    while True:
        schedule.run_pending()
        time.sleep(60)
