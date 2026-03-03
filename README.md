# 🎬 TikTok DL — Deploy no Railway

## Como colocar no ar (passo a passo)

### 1. Crie uma conta no GitHub
Acesse https://github.com e crie uma conta grátis.

### 2. Crie um repositório novo
- Clique em "New repository"
- Nome: `tiktok-dl`
- Deixe como "Public"
- Clique em "Create repository"

### 3. Suba os arquivos
Na página do repositório criado, clique em "uploading an existing file" e suba estes 3 arquivos:
- `app.py`
- `requirements.txt`
- `Procfile`

### 4. Crie conta no Railway
- Acesse https://railway.app
- Clique em "Login with GitHub"
- Autorize o Railway

### 5. Deploy
- No Railway, clique em "New Project"
- Selecione "Deploy from GitHub repo"
- Escolha o repositório `tiktok-dl`
- Railway vai detectar tudo automaticamente e fazer o deploy!

### 6. Acesse seu site
- Após o deploy (1-2 minutos), vá em "Settings" → "Networking" → "Generate Domain"
- Seu site vai ter uma URL tipo: `tiktok-dl-production.up.railway.app`

## Pronto! 🎉
Acesse a URL e comece a usar — cole links do TikTok e baixe sem marca d'água!
