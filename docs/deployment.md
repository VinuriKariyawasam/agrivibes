# Deployment Guide

## Production environment

- AWS EC2, Sydney region (ap-southeast-2)
- Ubuntu 24.04 LTS
- t3.small instance
- 30 GiB gp3 root storage
- Docker Engine and Docker Compose
- 4 GiB swap
- Public frontend: http://32.237.93.174:7860

## Infrastructure setup

1. Launch an Ubuntu EC2 instance.
2. Create or select an SSH key pair.
3. Configure inbound SSH port 22 for the administrator's IP /32.
4. Allow TCP port 7860 for the public frontend.
5. Do not expose backend port 8000 or FieldSat port 8001.
6. Connect using SSH.
7. Install Git, Docker Engine and the Docker Compose plugin.
8. Verify Docker installation.

Example:

    sudo docker run hello-world
    sudo docker compose version

Use the official Docker Ubuntu installation guide:
https://docs.docker.com/engine/install/ubuntu/

## Repository setup

    git clone https://github.com/VinuriKariyawasam/agrivibes.git
    cd agrivibes
    cp .env.example .env
    chmod 600 .env

Populate the root .env with the required service credentials.

## Configuration

| Variable | Purpose |
|---|---|
| OPENAI_API_KEY | LLM and moderation access |
| PINECONE_API_KEY | Agricultural vector database |
| COPERNICUS_CLIENT_ID | Satellite service authentication |
| COPERNICUS_CLIENT_SECRET | Satellite service authentication |
| LANGFUSE_PUBLIC_KEY | Observability authentication |
| LANGFUSE_SECRET_KEY | Observability authentication |
| LANGFUSE_BASE_URL | Langfuse endpoint |
| LANGFUSE_ENVIRONMENT | Set to production |
| MODERATION | Enable moderation |
| GUARDRAILS | Enable safety controls |
| FRONTEND_PORT | Public frontend port, 7860 |

Use the Langfuse endpoint variable supported by the repository
configuration and the credentials supplied by the provider.

No additional API credentials are required by the two extensions.

Never commit .env files, SSH private keys or service credentials.

The Pinecone index must be configured for the embedding model.
This project uses text-embedding-3-small with dimension 1536.

The sample agricultural documents must be ingested through
the backend document endpoint before knowledge-based queries.

## Build and start

    sudo docker compose --parallel 1 build
    sudo docker compose up -d --wait --wait-timeout 180
    sudo docker compose ps

All three containers should report healthy.

## Internal communication

Docker Compose configures:

- FIELDSAT_URL=http://fieldsat:8001/mcp
- AGRIVIBE_API=http://backend:8000
- AGRIVIBE_BACKEND_MODE=lesson2
- AGRIVIBE_TIMEOUT=180

The backend uses a single production worker without development
reload. The frontend is published on port 7860.

## Updating the deployment

    cd ~/agrivibes
    git pull origin main
    sudo docker compose build backend
    sudo docker compose up -d --wait --wait-timeout 180
    sudo docker compose ps

Recreating the backend clears its in-memory conversation state.
Cloud Pinecone documents remain available.

The deployed implementation was updated to commit 747a295.

## Monitoring and troubleshooting

    sudo docker compose ps
    sudo docker compose logs --tail=100 backend
    sudo docker compose logs --tail=100 fieldsat
    sudo docker compose logs --tail=100 frontend

Production traces are available through Langfuse.

If SSH times out, confirm the instance is running and update
the SSH security group rule to the administrator's current IP.

If satellite data is unavailable, the application should
acknowledge the missing evidence rather than fabricate values.

## Security and known limitations

The public frontend currently uses HTTP without authentication.
It is intended for a temporary academic demonstration.

The frontend uses a shared demonstration farmer identity.
Do not enter sensitive personal or agricultural information.

The EC2 root volume is unencrypted due to an earlier KMS
access issue. This is a deployment limitation.

The public IP is not guaranteed to remain unchanged after
an EC2 stop and restart.

## Cost controls and teardown

Monitor AWS charges and OpenAI usage during the demonstration.

Configure an AWS budget alert and the available OpenAI project
spending or usage controls.

These cost-control settings require verification in the
respective provider accounts.

AWS budget alerts are notifications, not guaranteed hard caps.

Keep the deployment running until the viva is completed.

After the viva:

1. Stop the Docker Compose services.
2. Terminate the EC2 instance when no longer required.
3. Verify that unused storage and other billable resources
   have been removed.
4. Revoke temporary credentials where appropriate.

Do not terminate the instance before assessment is complete.
