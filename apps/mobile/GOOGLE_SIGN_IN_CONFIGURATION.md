# Google Sign-In Configuration Guide

Esta guía te ayudará a configurar Google Sign-In en la aplicación móvil de NiceHouse.

## 📋 Resumen de Cambios

Se ha implementado Google Sign-In como método único de autenticación, eliminando:
- ✅ Autenticación con email/password
- ✅ Dependencias de AWS Amplify/Cognito
- ✅ Pantallas de registro y recuperación de contraseña

## 🔧 Configuración Requerida

### 1. Google Cloud Console

Asegúrate de tener configurado tu proyecto en Google Cloud Console:

1. Ve a https://console.cloud.google.com/
2. Selecciona o crea un proyecto
3. Navega a **APIs & Services > Credentials**
4. Crea dos OAuth 2.0 Client IDs:

#### a) iOS Client ID
- Application type: **iOS**
- Bundle ID: `com.nicehouse.nicehouse_mobile`
- Guarda el Client ID (formato: `XXXXX.apps.googleusercontent.com`)

#### b) Web Client ID (para verificación en backend)
- Application type: **Web application**
- Authorized redirect URIs: Agrega tus URLs de backend
- Guarda el Client ID (formato: `XXXXX.apps.googleusercontent.com`)

### 2. Configurar IDs en Mobile App

Edita el archivo: `lib/core/config/google_config.dart`

```dart
class GoogleConfig {
  /// Reemplaza con tu iOS Client ID
  static const String iosClientId = 'TU_IOS_CLIENT_ID.apps.googleusercontent.com';

  /// Reemplaza con tu Web Client ID
  static const String webClientId = 'TU_WEB_CLIENT_ID.apps.googleusercontent.com';

  // ... resto del código
}
```

### 3. Configurar iOS Info.plist

Edita el archivo: `ios/Runner/Info.plist`

Busca la sección de Google Sign-In URL Scheme (línea ~80) y reemplaza:

```xml
<string>com.googleusercontent.apps.YOUR_IOS_CLIENT_ID_HERE</string>
```

Con:

```xml
<string>com.googleusercontent.apps.TU_IOS_CLIENT_ID_INVERTIDO</string>
```

**Ejemplo:**
- Si tu iOS Client ID es: `123456789-abc123.apps.googleusercontent.com`
- El URL Scheme debe ser: `com.googleusercontent.apps.123456789-abc123`

### 4. Configurar Backend

Edita el archivo: `apps/api/app/config.py`

Agrega la configuración del Google Web Client ID:

```python
class Settings(BaseSettings):
    # ... otras configuraciones ...

    # Google OAuth
    GOOGLE_WEB_CLIENT_ID: str = "TU_WEB_CLIENT_ID.apps.googleusercontent.com"
```

O configura la variable de entorno:

```bash
export GOOGLE_WEB_CLIENT_ID="TU_WEB_CLIENT_ID.apps.googleusercontent.com"
```

### 5. Instalar Dependencias Backend

```bash
cd apps/api
poetry install
# O si usas pip:
# pip install -r requirements.txt
```

La dependencia `google-auth==2.29.0` ya fue agregada a `pyproject.toml`.

### 6. Generar Código de Serialización (Mobile)

El modelo `AuthResponse` usa `json_serializable`. Genera el código necesario:

```bash
cd apps/mobile
flutter pub run build_runner build --delete-conflicting-outputs
```

Esto generará el archivo: `lib/data/models/auth_response_model.g.dart`

## 🚀 Testing

### Backend

Prueba el endpoint con curl (reemplaza con un token real de Google):

```bash
curl -X POST http://localhost:8000/api/v1/auth/google \
  -H "Content-Type: application/json" \
  -d '{"id_token": "GOOGLE_ID_TOKEN_AQUI"}'
```

Respuesta esperada:

```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbG...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbG...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": "uuid-aqui",
    "email": "usuario@gmail.com",
    "first_name": "Usuario",
    "last_name": "Google",
    "role": "USER",
    "status": "ACTIVE"
  }
}
```

### Mobile

1. Ejecuta la app en un dispositivo físico o simulador
2. Toca el botón "Continuar con Google"
3. Selecciona una cuenta de Google
4. Deberías ser redirigido a la pantalla principal (Home)

**Nota:** Google Sign-In puede no funcionar en simuladores iOS. Usa un dispositivo físico para pruebas completas.

## 📁 Archivos Creados

### Mobile
- `lib/core/config/google_config.dart` - Configuración de Google OAuth
- `lib/data/models/google_user_model.dart` - Modelo de usuario de Google
- `lib/data/models/auth_response_model.dart` - Modelo de respuesta de autenticación
- `lib/data/services/google_auth_service.dart` - Servicio de autenticación
- `lib/presentation/providers/google_auth_provider.dart` - Provider de Riverpod
- `lib/presentation/screens/auth/login_screen.dart` - Pantalla simplificada (reemplazada)

### Backend
- Modificado: `apps/api/app/routers/auth.py` - Endpoint `/auth/google` con verificación de tokens
- Modificado: `apps/api/pyproject.toml` - Agregada dependencia `google-auth`

## 🔍 Troubleshooting

### Error: "No se pudo obtener el token de Google"

- Verifica que los Client IDs estén configurados correctamente en `google_config.dart`
- Asegúrate de que el Bundle ID coincida con el configurado en Google Cloud Console

### Error: "Invalid token audience"

- El Web Client ID en el backend no coincide con el configurado en Google Cloud Console
- Verifica la variable `GOOGLE_WEB_CLIENT_ID` en settings

### Error: "Authentication failed"

- Verifica que el backend esté ejecutándose
- Revisa los logs del backend para más detalles: `apps/api/logs/`
- Verifica que la URL del API esté correcta en `AppConfig.apiUrl`

### Simulador iOS no funciona

- Google Sign-In requiere un dispositivo físico para funcionar correctamente
- Usa un iPhone real conectado por USB para testing

## 📝 Próximos Pasos

1. ✅ Configurar Google Cloud Console
2. ✅ Actualizar configuraciones en mobile y backend
3. ✅ Generar código de serialización
4. ⬜ Ejecutar tests
5. ⬜ Probar flujo completo en dispositivo físico
6. ⬜ Agregar manejo de token refresh
7. ⬜ Implementar biometric login (opcional)

## 🎨 Recursos Adicionales

- [Google Sign-In for iOS](https://developers.google.com/identity/sign-in/ios/start)
- [google_sign_in Flutter Package](https://pub.dev/packages/google_sign_in)
- [Google OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)
