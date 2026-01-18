# Local DB Tunnel to Private RDS

RDS debe permanecer privado. Para depurar localmente, crea un túnel seguro con AWS Systems Manager (SSM) a través de un EC2 dentro de la VPC.

## Requisitos
- EC2 en la misma VPC/subred que RDS, con SSM Agent y rol `AmazonSSMManagedInstanceCore`.
- Security Group de RDS permite inbound 5432 desde el SG del EC2.
- AWS CLI + Session Manager Plugin instalados.

## Abrir el túnel
Usa el helper:

```bash
scripts/db-tunnel.sh i-0123456789abcdef your-rds-endpoint.region.rds.amazonaws.com 5432 5433 us-east-1
```

Esto expone la RDS en `localhost:5433`.

## Conectarte localmente
- Variable para API (temporal en tu shell):
```bash
export DATABASE_URL=postgresql+asyncpg://<user>:<pass>@127.0.0.1:5433/<db>
```

- psql:
```bash
psql -h 127.0.0.1 -p 5433 -U <user> -d <db>
```

## Consejos
- Mantén la RDS privada en todo momento. Evita exponerla públicamente.
- Si varios devs necesitan acceso, evalúa AWS Client VPN o EC2 Instance Connect Endpoint.

