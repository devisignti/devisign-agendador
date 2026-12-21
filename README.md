# Agendador do Instagram da Devisign

Publica sozinho, no dia e horário da agenda, os posts e stories da pasta Devisign-Instagram (v15).
Roda de graça no GitHub Actions usando a API oficial do Instagram. Não precisa deixar computador ligado.

## O que ele publica
- **38 posts** (carrosséis e posts únicos), cada um com a legenda e as hashtags já prontas.
- **23 stories** sem figurinha: os "Post novo no feed" e o lembrete antes do feriado.
- **Fica com você, pelo app:** os stories de enquete, quiz e caixinha de perguntas, porque a API não coloca figurinhas interativas. Também ficam com você a localização e o texto alternativo, porque o script não os envia.

A cada 30 minutos o GitHub confere a agenda e publica o que chegou no horário, com tolerância de 3 horas. Se algo passar de 3 horas de atraso, ele **não publica** e anota em `estado/publicados.json`, na parte "perdidos", para você postar à mão.

## Configuração (uma vez só, cerca de 30 minutos)

### 1. Criar o app na Meta (para gerar o token)
1. Entre em **developers.facebook.com** com o Facebook que administra a Devisign e clique em **Meus apps → Criar app**.
2. No caso de uso, escolha a opção de **gerenciar mensagens e conteúdo no Instagram**. Se pedir o tipo, escolha **Empresa**.
3. No painel do app, abra **Instagram → Configuração da API com login do Instagram** (o nome pode variar um pouco).
4. Em **Gerar tokens de acesso**, clique em **Adicionar conta**, entre com o Instagram **devisign.ti** e autorize, inclusive a permissão de **publicar conteúdo**.
5. Clique em **Gerar token** e copie o token. Ele vale 60 dias, e o próprio agendador renova toda semana.

O app pode ficar em **modo de desenvolvimento**, porque só vai publicar na sua própria conta. Não precisa de análise da Meta.

### 2. Criar o repositório público das imagens
Este repositório (devisign-agendador) fica **privado**, com o código e os segredos. Mas o Instagram só busca imagens por um link público.
Por isso o agendador usa um segundo repositório, **público e vazio**, só para as imagens:
1. Crie em github.com o repositório **devisignti/devisign-midia**, marque **Public** e a opção **Add a README file**.
2. Ele fica vazio quase o tempo todo. Minutos antes de cada post, o agendador envia ali as imagens daquele post e as apaga logo depois de publicar.

### 3. Salvar os segredos e a variável no GitHub
No repositório **devisign-agendador**: **Settings → Secrets and variables → Actions**.

Na aba **Secrets** (botão **New repository secret**):
- `IG_TOKEN`: o token do passo 1.
- `GH_PAT`: um token do GitHub. Crie em **github.com → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**:
  - **Resource owner:** devisignti
  - **Repository access:** *Only select repositories* → **devisign-agendador** e **devisign-midia**
  - **Permissions:** **Contents: Read and write** e **Secrets: Read and write**
  - **Validade:** até abril

Na aba **Variables** (botão **New repository variable**):
- `MIDIA_REPO` com o valor `devisignti/devisign-midia`

Se um dia você preferir deixar o devisign-agendador público, apague a variável `MIDIA_REPO`. Aí as imagens saem direto deste repositório e o devisign-midia deixa de ser necessário.

Nunca cole esses tokens em conversas, e-mails ou arquivos do repositório.

### 4. Testar sem publicar
Em **Actions → Publicar no Instagram → Run workflow**, deixe o modo **verificar** e clique em **Run workflow**.
Se aparecer "Tudo pronto", o token, a conta e as imagens estão certos. Nada foi publicado.

Pronto. A partir daí ele publica sozinho.

## No dia a dia
- **O que já saiu:** `estado/publicados.json` (publicados, perdidos e erros).
- **Se der erro:** o GitHub avisa por e-mail, a execução fica vermelha e ele tenta de novo na rodada seguinte, se ainda estiver dentro das 3 horas.
- **Pausar tudo:** Actions → Publicar no Instagram → **⋯ → Disable workflow**.
- **Mudar uma arte, legenda ou data:** altere a pasta Devisign-Instagram e rode `python3 montar_agenda.py ../Devisign-Instagram`, ou peça para o Claude fazer isso. Depois envie as mudanças para o repositório.

## Bom saber
- **Privacidade:** as artes e as legendas ficam no repositório privado. Só as imagens de cada post ficam públicas no devisign-midia, por alguns minutos antes de sair no Instagram.
- **Atraso:** o GitHub pode atrasar alguns minutos nos horários de pico. O post das 12:00 pode sair às 12:05 ou 12:20.
- **Limite da Meta:** 100 publicações por dia pela API. A agenda usa no máximo 2.
- **Token:** se ficar mais de 60 dias sem renovar, ele expira. Basta gerar outro (passo 1) e atualizar o `IG_TOKEN`.
