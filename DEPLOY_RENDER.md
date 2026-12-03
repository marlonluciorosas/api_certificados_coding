# Deploy no Render

O arquivo [`render.yaml`](render.yaml) configura dois serviços gratuitos a partir deste repositório. A interface recebe a URL pública da API durante o build, e a API libera CORS para a URL pública da interface.

- `eventos-api`: FastAPI em `backend/`, com SQLite no armazenamento temporário do serviço;
- `eventos-frontend`: Next.js em `frontend/`, configurado para chamar a API.

## Publicar

1. Envie este projeto para um repositório GitHub.
2. No Render, escolha **New > Blueprint** e conecte o repositório.
3. Revise os serviços e aplique o Blueprint.
4. Aguarde o deploy dos dois serviços. As referências no `render.yaml` propagam automaticamente os hosts entre eles.
5. Abra a URL do serviço `eventos-frontend`. A API também fica acessível em `/docs` no host de `eventos-api`.

O Blueprint gera `EVENTOS_SECRET_KEY` e ativa a carga inicial de demonstração em um banco vazio. Este modo gratuito usa armazenamento temporário: os dados criados no site podem desaparecer quando a API reiniciar, dormir ou receber novo deploy. A carga de demonstração é executada ao iniciar para recriar os registros de exemplo. Para desligá-la, altere `EVENTOS_SEED_ON_STARTUP` para `false` nas variáveis do serviço da API e faça novo deploy.

As credenciais de demonstração estão no README do backend. Troque a senha da conta administrativa logo após o primeiro acesso se o serviço ficar público.

## Atualizações futuras

Com o auto deploy habilitado, cada atualização enviada à branch conectada inicia novo build. Os serviços gratuitos podem dormir após 15 minutos sem tráfego e levar cerca de um minuto para acordar. Para preservar dados, migre a API para um banco externo persistente ou use serviço pago com disco persistente.
