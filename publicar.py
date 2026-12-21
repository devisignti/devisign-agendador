"""Publica no Instagram os posts e stories da agenda.json que já chegaram no horário.

Usa a API oficial do Instagram (Instagram API com login do Instagram).
Só usa a biblioteca padrão do Python.

Modos:
  python3 publicar.py --simular      mostra o que seria publicado agora e os próximos itens (não precisa de token)
  python3 publicar.py --verificar    testa o token, a conta e as imagens sem publicar nada
  python3 publicar.py                publica o que estiver no horário (é o que o GitHub roda sozinho)

Variáveis de ambiente:
  IG_TOKEN        token de acesso (obrigatório para publicar e verificar)
  IG_USER_ID      ID da conta do Instagram; use com o token de usuário do sistema (Unified login)
  MIDIA_URL_BASE  endereço público da pasta do projeto (o GitHub Actions preenche sozinho)
  ATRASO_MAX_H    quantas horas de atraso ainda aceita publicar (padrão 3)
  MIDIA_REPO      repositório PÚBLICO só para as imagens (ex.: devisignti/devisign-midia).
                  Use quando este repositório for privado: as imagens de cada post são enviadas
                  para lá minutos antes de publicar e apagadas logo depois.
  GH_PAT          token do GitHub com permissão de escrita no MIDIA_REPO (só com MIDIA_REPO)
"""
import base64, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
# Com IG_USER_ID (token de usuário do sistema, que não expira) a API é a do Facebook;
# sem ele, usa o token de login do Instagram (60 dias).
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()
API = os.environ.get("IG_API_BASE") or ("https://graph.facebook.com/v23.0" if IG_USER_ID else "https://graph.instagram.com")
ESTADO = os.path.join(AQUI, "estado", "publicados.json")
AGENDA = json.load(open(os.path.join(AQUI, "agenda.json"), encoding="utf-8"))
FUSO = ZoneInfo(AGENDA["fuso"])
ATRASO = timedelta(hours=float(os.environ.get("ATRASO_MAX_H", "3")))


def base_midia():
    b = os.environ.get("MIDIA_URL_BASE")
    if not b and os.environ.get("GITHUB_REPOSITORY"):
        b = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ.get('GITHUB_REF_NAME', 'main')}/"
    return (b or "").rstrip("/") + "/"


GH_API = os.environ.get("GH_API_BASE", "https://api.github.com")


def github(metodo, caminho, corpo=None):
    req = urllib.request.Request(f"{GH_API}/{caminho}", method=metodo,
                                 data=json.dumps(corpo).encode() if corpo is not None else None,
                                 headers={"Authorization": f"Bearer {os.environ['GH_PAT']}",
                                          "Accept": "application/vnd.github+json", "User-Agent": "agendador"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r) if r.status != 204 else {}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise RuntimeError(f"GitHub respondeu {e.code}: {e.read().decode(errors='replace')[:300]}") from None


class Midia:
    """Deixa as imagens de um item num endereço público e limpa depois."""
    def __init__(self, item):
        self.item, self.enviados = item, []

    def __enter__(self):
        repo = os.environ.get("MIDIA_REPO")
        if not repo:
            return [base_midia() + i for i in self.item["imagens"]]
        ramo = (github("GET", f"repos/{repo}") or {}).get("default_branch", "main")
        urls = []
        for i in self.item["imagens"]:
            atual = github("GET", f"repos/{repo}/contents/{i}?ref={ramo}")
            corpo = {"message": f"Imagem para {self.item['id']}", "branch": ramo,
                     "content": base64.b64encode(open(os.path.join(AQUI, i), "rb").read()).decode()}
            if atual:
                corpo["sha"] = atual["sha"]
            r = github("PUT", f"repos/{repo}/contents/{i}", corpo)
            self.enviados.append((i, r["content"]["sha"], ramo))
            urls.append(f"https://raw.githubusercontent.com/{repo}/{ramo}/{i}")
        time.sleep(5)  # dá tempo de o link público ficar disponível
        return urls

    def __exit__(self, *a):
        repo = os.environ.get("MIDIA_REPO")
        for i, sha, ramo in self.enviados:
            try:
                github("DELETE", f"repos/{repo}/contents/{i}", {"message": f"Remove {i}", "sha": sha, "branch": ramo})
            except Exception as ex:
                print(f"Aviso: não consegui apagar {i} do repositório de imagens: {ex}")
        return False


def chamar(metodo, caminho, **params):
    params["access_token"] = os.environ["IG_TOKEN"]
    dados = urllib.parse.urlencode(params).encode()
    url = f"{API}/{caminho}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + dados.decode())
    else:
        req = urllib.request.Request(url, data=dados, method="POST")
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            corpo = e.read().decode(errors="replace")
            if e.code >= 500 and tentativa < 2:
                time.sleep(10 * (tentativa + 1)); continue
            raise RuntimeError(f"Instagram respondeu {e.code}: {corpo}") from None
        except urllib.error.URLError:
            if tentativa < 2:
                time.sleep(10 * (tentativa + 1)); continue
            raise


def esperar_pronto(container):
    for _ in range(30):
        st = chamar("GET", container, fields="status_code,status").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"O Instagram não aceitou a mídia ({st}).")
        time.sleep(5)
    raise RuntimeError("A mídia demorou demais para ficar pronta.")


def conta():
    if IG_USER_ID:
        eu = chamar("GET", IG_USER_ID, fields="username")
        return IG_USER_ID, eu.get("username", "?")
    eu = chamar("GET", "me", fields="user_id,username")
    return eu.get("user_id") or eu["id"], eu.get("username", "?")


def criar_containers(uid, item, urls):
    if item["tipo"] == "story":
        return chamar("POST", f"{uid}/media", image_url=urls[0], media_type="STORIES")["id"]
    if item["tipo"] == "imagem":
        return chamar("POST", f"{uid}/media", image_url=urls[0], caption=item["legenda"])["id"]
    filhos = []
    for u in urls:
        c = chamar("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"]
        esperar_pronto(c); filhos.append(c)
    return chamar("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(filhos), caption=item["legenda"])["id"]


def publicar(uid, item):
    with Midia(item) as urls:
        c = criar_containers(uid, item, urls)
        esperar_pronto(c)
        return chamar("POST", f"{uid}/media_publish", creation_id=c)["id"]


def ler_estado():
    if os.path.exists(ESTADO):
        return json.load(open(ESTADO, encoding="utf-8"))
    return {"publicados": {}, "perdidos": {}, "erros": {}}


def salvar_estado(e):
    os.makedirs(os.path.dirname(ESTADO), exist_ok=True)
    json.dump(e, open(ESTADO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def quando(item):
    return datetime.fromisoformat(item["quando"]).replace(tzinfo=FUSO)


def separar(agora, e):
    feitos = set(e["publicados"]) | set(e["perdidos"])
    devidos, perdidos, proximos = [], [], []
    for it in AGENDA["itens"]:
        if it["id"] in feitos:
            continue
        q = quando(it)
        if q > agora:
            proximos.append(it)
        elif agora - q > ATRASO:
            perdidos.append(it)
        else:
            devidos.append(it)
    return devidos, perdidos, proximos


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    agora = datetime.now(FUSO)
    e = ler_estado()
    devidos, perdidos, proximos = separar(agora, e)

    if modo == "--simular":
        print(f"Agora: {agora:%d/%m/%Y %H:%M}")
        print(f"Publicaria agora: {[i['id'] for i in devidos] or 'nada'}")
        print(f"Passaram do horário (ficam para você postar à mão): {[i['id'] for i in perdidos] or 'nenhum'}")
        print("Próximos:")
        for it in proximos[:10]:
            print(f"  {quando(it):%d/%m %H:%M}  {it['tipo']:9} {it['titulo'][:60]}")
        return

    if not os.environ.get("IG_TOKEN"):
        if modo == "--verificar":
            sys.exit("Falta o segredo IG_TOKEN (o token do Instagram). Veja o passo 3 do README.")
        print("::warning::Agendador ainda não configurado: falta o segredo IG_TOKEN. Nada foi publicado.")
        return

    if modo == "--verificar":
        uid, user = conta()
        print(f"Token OK. Conta: @{user}")
        lim = chamar("GET", f"{uid}/content_publishing_limit", fields="quota_usage,config")
        print("Limite de publicação:", json.dumps(lim.get("data", lim), ensure_ascii=False))
        it = (proximos or devidos)[0]
        print(f"Testando as imagens de '{it['titulo']}' (cria o rascunho, NÃO publica)...")
        with Midia(it) as urls:
            c = criar_containers(uid, it, urls); esperar_pronto(c)
        print("Imagens aceitas pelo Instagram. Tudo pronto. O rascunho de teste expira sozinho em 24 h.")
        return

    for it in perdidos:
        e["perdidos"][it["id"]] = {"quando": it["quando"], "titulo": it["titulo"], "pasta": it["pasta"]}
        print(f"PASSOU DO HORÁRIO (postar à mão): {it['titulo']} ({it['quando']})")
    if not devidos:
        print("Nada para publicar agora."); salvar_estado(e); return
    uid, user = conta()
    falhou = False
    for it in devidos:
        try:
            mid = publicar(uid, it)
            e["publicados"][it["id"]] = {"media_id": mid, "em": datetime.now(FUSO).isoformat(timespec="minutes"), "titulo": it["titulo"]}
            e["erros"].pop(it["id"], None)
            print(f"PUBLICADO em @{user}: {it['titulo']}")
        except Exception as ex:
            falhou = True
            e["erros"][it["id"]] = {"em": datetime.now(FUSO).isoformat(timespec="minutes"), "erro": str(ex)[:500]}
            print(f"ERRO em {it['titulo']}: {ex}")
        salvar_estado(e)
    if falhou:
        sys.exit(1)  # o GitHub marca a execução em vermelho e avisa por e-mail; tenta de novo na próxima rodada


if __name__ == "__main__":
    main()
