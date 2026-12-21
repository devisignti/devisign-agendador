# Agendador do Instagram da Devisign

Publica sozinho, no dia e horário da agenda, os posts e stories da pasta Devisign-Instagram (v15).
Roda de graça no GitHub Actions usando a API oficial do Instagram. Não precisa deixar computador ligado.

## O que ele publica
- **38 posts** (carrosséis e posts únicos), cada um com a legenda e as hashtags já prontas.
- **23 stories** sem figurinha: os "Post novo no feed" e o lembrete antes do feriado.
- **Fica com você, pelo app:** os stories de enquete, quiz e caixinha de perguntas, porque a API não coloca figurinhas interativas. Também ficam com você a localização e o texto alternativo, porque o script não os envia.

O GitHub confere a agenda só perto dos horários usados (9:00, 12:00, 12:30 e 19:00, horário de Brasília), 7 vezes por dia, e publica o que chegou no horário, com tolerância de 3 horas. Isso gasta cerca de 220 dos 2.000 minutos grátis por mês do GitHub. **Se mudar algum horário na agenda para fora desses, ajuste também o `cron` em `.github/workflows/publicar.yml`.** Se algo passar de 3 horas de atraso, ele **não publica** e anota em `estado/publicados.json`, na parte "perdidos", para você postar à mão.

## Configuração (uma vez só, cerca de 30 minutos)

### 1. Gerar o token na Meta
Feito com o portfólio empresarial **Devisign** e o app **Devisign Agendador**, em developers.facebook.com.
1. Em **Contas do Instagram** do portfólio, o @devisign.ti tem que estar adicionado, com você atribuído com controle total.
2. No app, vá em **Casos de utilização → Personalizar → API setup with Unified login**.
3. Em **1. Configure your app**, clique em **Create new configuration** e mantenha **System-user access token**, **Instagram account** e as permissões **instagram_basic** e **instagram_content_publish**.
4. Em **App roles → Roles**, adicione **devisign.ti** como **Instagram Tester**. Depois aceite o convite no app do Instagram.
5. Em **2. Generate access tokens**, clique em **Add account**, entre com devisign.ti e clique em **Generate token**.

Esse token **não expira**, então não precisa renovar.

### 2. Criar o repositório público das imagens
Este repositório (devisign-agendador) fica **privado**, com o código e os segredos. Mas o Instagram só busca imagens por um link público.
Por isso o agendador usa um segundo repositório, **público e vazio**, só para as imagens:
1. Crie em github.com o repositório **devisignti/devisign-midia**, marque **Public** e a opção **Add a README file**.
2. Ele fica vazio quase o tempo todo. Minutos antes de cada post, o agendador envia ali as imagens daquele post e as apaga logo depois de publicar.

### 3. Salvar os segredos e a variável no GitHub
No repositório **devisign-agendador**: **Settings → Secrets and variables → Actions**.

Na aba **Secrets** (botão **New repository secret**):
- `IG_TOKEN`: o token do passo 1.
- `GH_PAT`: um token do GitHub, para o agendador colocar e apagar as imagens no devisign-midia. Crie em **github.com → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**:
  - **Resource owner:** devisignti
  - **Repository access:** *Only select repositories* → **devisign-agendador** e **devisign-midia**
  - **Permissions:** **Contents: Read and write**
  - **Validade:** até abril

O repositório das imagens (`devisignti/devisign-midia`) e o ID da conta (`17841476198300405`) já estão no arquivo `.github/workflows/publicar.yml`. Para trocar, crie as variáveis `MIDIA_REPO` ou `IG_USER_ID` na aba **Variables**.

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
- **Token:** o token de usuário do sistema não expira. Se um dia ele for revogado, por exemplo ao remover o app ou trocar a senha, gere outro (passo 1) e atualize o `IG_TOKEN`.
