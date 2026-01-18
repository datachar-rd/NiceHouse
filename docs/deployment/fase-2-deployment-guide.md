# Guía de Despliegue - Fase 2: Core Features

## Introducción

Esta guía proporciona instrucciones detalladas para desplegar todas las funcionalidades core de la Fase 2 de NiceHouse RD, incluyendo mapas interactivos, sistema de tours, chat en tiempo real, verificación de identidad, notificaciones y analytics.

## Arquitectura de Despliegue

### Componentes Principales

**Servicios de Aplicación:**
- **API Backend**: FastAPI con endpoints REST
- **WebSocket Server**: Socket.IO para chat en tiempo real
- **Celery Workers**: Procesamiento de tareas en background
- **Celery Beat**: Tareas programadas

**Servicios de Infraestructura:**
- **PostgreSQL + PostGIS**: Base de datos principal
- **Redis**: Cache y message broker
- **ElasticSearch**: Analytics y búsqueda
- **Nginx**: Load balancer y proxy reverso

**Servicios de Monitoreo:**
- **Prometheus**: Recolección de métricas
- **Grafana**: Dashboards y visualización
- **Alertmanager**: Gestión de alertas

## Prerrequisitos

### Requisitos del Sistema

**Hardware Mínimo (Producción):**
- CPU: 4 cores
- RAM: 16GB
- Almacenamiento: 100GB SSD
- Ancho de banda: 100Mbps

**Hardware Recomendado (Producción):**
- CPU: 8 cores
- RAM: 32GB
- Almacenamiento: 500GB SSD
- Ancho de banda: 1Gbps

**Software Requerido:**
- Docker 20.10+
- Docker Compose 2.0+
- Git
- AWS CLI (configurado)
- OpenSSL (para certificados SSL)

### Servicios Externos

**Amazon Web Services:**
- Location Service (mapas y geocoding)
- S3 (almacenamiento de archivos)
- Textract (OCR de documentos)
- Cognito (autenticación)

**Servicios de Terceros:**
- WhatsApp Business API
- Firebase Cloud Messaging
- Certificados SSL (Let's Encrypt o comercial)

## Configuración Inicial

### 1. Clonar el Repositorio

```bash
git clone https://github.com/nicehouse-rd/platform.git
cd platform
git checkout fase-2
```

### 2. Configurar Variables de Entorno

```bash
# Copiar template de producción
cp deployment/environments/.env.production.template .env.production

# Editar variables de entorno
nano .env.production
```

**Variables Críticas a Configurar:**
- `DATABASE_URL`: Conexión a PostgreSQL
- `AWS_ACCESS_KEY_ID` y `AWS_SECRET_ACCESS_KEY`: Credenciales AWS
- `JWT_SECRET`: Clave secreta para tokens
- `WHATSAPP_API_TOKEN`: Token de WhatsApp Business
- `FCM_SERVER_KEY`: Clave de Firebase

### 3. Configurar Amazon Location Service

```bash
# Crear mapa para República Dominicana
aws location create-map \
    --map-name nicehouse-map-prod \
    --configuration Style=VectorEsriStreets \
    --pricing-plan RequestBasedUsage

# Crear índice de lugares
aws location create-place-index \
    --index-name nicehouse-places-prod \
    --data-source Esri \
    --pricing-plan RequestBasedUsage
```

### 4. Configurar Certificados SSL

```bash
# Crear directorio para certificados
mkdir -p deployment/nginx/ssl

# Generar certificados con Let's Encrypt
certbot certonly --standalone \
    -d nicehouse.do \
    -d www.nicehouse.do \
    -d api.nicehouse.do

# Copiar certificados
cp /etc/letsencrypt/live/nicehouse.do/fullchain.pem deployment/nginx/ssl/nicehouse.do.crt
cp /etc/letsencrypt/live/nicehouse.do/privkey.pem deployment/nginx/ssl/nicehouse.do.key
```

## Proceso de Despliegue

### Despliegue Automatizado

```bash
# Hacer ejecutable el script de despliegue
chmod +x deployment/scripts/deploy-fase2.sh

# Ejecutar despliegue completo
./deployment/scripts/deploy-fase2.sh production true true
```

**Parámetros del Script:**
- `production`: Ambiente de despliegue
- `true`: Habilitar backup automático
- `true`: Habilitar rollback automático en caso de error

### Despliegue Manual

#### 1. Preparar Infraestructura

```bash
# Crear red de Docker
docker network create nicehouse-network

# Iniciar servicios de base de datos
docker-compose -f deployment/fase-2-deployment.yml up -d postgres redis elasticsearch
```

#### 2. Ejecutar Migraciones

```bash
# Esperar a que la base de datos esté lista
sleep 30

# Ejecutar migraciones de Alembic
docker-compose -f deployment/fase-2-deployment.yml run --rm api alembic upgrade head
```

#### 3. Iniciar Servicios de Aplicación

```bash
# Iniciar API y WebSocket
docker-compose -f deployment/fase-2-deployment.yml up -d api websocket

# Iniciar workers de Celery
docker-compose -f deployment/fase-2-deployment.yml up -d celery-worker celery-beat
```

#### 4. Configurar Load Balancer

```bash
# Iniciar Nginx
docker-compose -f deployment/fase-2-deployment.yml up -d nginx
```

#### 5. Iniciar Monitoreo

```bash
# Iniciar Prometheus y Grafana
docker-compose -f deployment/fase-2-deployment.yml up -d prometheus grafana
```

## Verificación Post-Despliegue

### 1. Health Checks Automáticos

```bash
# Verificar estado de todos los servicios
docker-compose -f deployment/fase-2-deployment.yml ps

# Verificar logs de servicios críticos
docker-compose -f deployment/fase-2-deployment.yml logs api
docker-compose -f deployment/fase-2-deployment.yml logs websocket
```

### 2. Pruebas de Conectividad

```bash
# Probar API principal
curl -f https://nicehouse.do/health

# Probar WebSocket
curl -f https://nicehouse.do/ws/health

# Probar base de datos
docker-compose -f deployment/fase-2-deployment.yml exec postgres pg_isready

# Probar Redis
docker-compose -f deployment/fase-2-deployment.yml exec redis redis-cli ping

# Probar ElasticSearch
curl -f http://localhost:9200/_cluster/health
```

### 3. Pruebas Funcionales

```bash
# Probar endpoints críticos
curl -X GET https://nicehouse.do/api/v1/properties/
curl -X GET https://nicehouse.do/api/v1/maps/geocode?address="Santo Domingo"

# Probar autenticación
curl -X POST https://nicehouse.do/api/v1/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com","password":"testpass"}'
```

## Configuración de Monitoreo

### Acceso a Dashboards

**Grafana:**
- URL: http://localhost:3000
- Usuario: admin
- Contraseña: (configurada en GRAFANA_PASSWORD)

**Prometheus:**
- URL: http://localhost:9090
- Métricas disponibles en /metrics

### Configurar Alertas

```bash
# Configurar Slack para alertas (opcional)
curl -X POST http://localhost:9093/api/v1/receivers \
    -H "Content-Type: application/json" \
    -d '{
        "name": "slack-alerts",
        "slack_configs": [{
            "api_url": "YOUR_SLACK_WEBHOOK_URL",
            "channel": "#alerts",
            "title": "NiceHouse Alert"
        }]
    }'
```

### Dashboards Predefinidos

**Dashboard Principal:**
- Métricas de API (requests, latencia, errores)
- Estado de servicios
- Uso de recursos del sistema
- Métricas de negocio (propiedades vistas, tours, mensajes)

**Dashboard de Infraestructura:**
- Estado de base de datos
- Métricas de Redis
- Estado de ElasticSearch
- Uso de CPU, memoria y disco

## Mantenimiento y Operaciones

### Backups Automáticos

Los backups se ejecutan automáticamente cada día a las 2:00 AM:

```bash
# Verificar último backup
ls -la backups/

# Restaurar desde backup manualmente
./deployment/scripts/restore-backup.sh backups/20250830_020000
```

### Actualizaciones

```bash
# Actualizar a nueva versión
git pull origin fase-2
./deployment/scripts/deploy-fase2.sh production true true
```

### Escalamiento

**Escalar Workers de Celery:**
```bash
docker-compose -f deployment/fase-2-deployment.yml up -d --scale celery-worker=4
```

**Escalar API:**
```bash
docker-compose -f deployment/fase-2-deployment.yml up -d --scale api=3
```

### Logs y Debugging

```bash
# Ver logs en tiempo real
docker-compose -f deployment/fase-2-deployment.yml logs -f api

# Ver logs de errores específicos
docker-compose -f deployment/fase-2-deployment.yml logs api | grep ERROR

# Acceder a contenedor para debugging
docker-compose -f deployment/fase-2-deployment.yml exec api bash
```

## Solución de Problemas

### Problemas Comunes

**1. Servicios No Inician:**
```bash
# Verificar recursos del sistema
free -h
df -h

# Verificar logs de Docker
docker-compose -f deployment/fase-2-deployment.yml logs
```

**2. Base de Datos No Conecta:**
```bash
# Verificar estado de PostgreSQL
docker-compose -f deployment/fase-2-deployment.yml exec postgres pg_isready

# Verificar configuración de red
docker network ls
docker network inspect nicehouse-network
```

**3. WebSocket No Funciona:**
```bash
# Verificar configuración de Nginx
docker-compose -f deployment/fase-2-deployment.yml exec nginx nginx -t

# Verificar logs de WebSocket
docker-compose -f deployment/fase-2-deployment.yml logs websocket
```

### Rollback de Emergencia

```bash
# Rollback automático (si está habilitado)
./deployment/scripts/rollback.sh

# Rollback manual
docker-compose -f deployment/fase-2-deployment.yml down
# Restaurar backup de base de datos
# Restaurar configuración anterior
docker-compose -f deployment/fase-2-deployment.yml up -d
```

## Seguridad

### Configuraciones de Seguridad

**Firewall:**
```bash
# Permitir solo puertos necesarios
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS
ufw enable
```

**SSL/TLS:**
- Certificados renovados automáticamente
- Configuración de seguridad en Nginx
- Headers de seguridad habilitados

**Secrets Management:**
- Variables sensibles en archivos .env
- Rotación regular de secrets
- Acceso limitado a credenciales

### Auditoría y Compliance

**Logs de Auditoría:**
- Todos los accesos registrados
- Cambios en datos sensibles auditados
- Logs centralizados en ElasticSearch

**Compliance Dominicano:**
- Verificación de cédulas según algoritmo oficial
- Protección de datos personales
- Auditoría de transacciones

## Contacto y Soporte

**Equipo de DevOps:**
- Email: devops@nicehouse.do
- Slack: #devops-alerts
- Teléfono de emergencia: +1 (809) 555-0199

**Documentación Adicional:**
- [API Documentation](../api/fase-2-endpoints.md)
- [User Guides](../user-guides/)
- [Monitoring Runbooks](./monitoring-runbooks.md)

---

*Esta guía se actualiza con cada release. Última actualización: Agosto 2025*