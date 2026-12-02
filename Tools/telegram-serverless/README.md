# Telegram Serverless nativo: preflight de APK

## Estado
Borrador sin despliegue. El bot designado es @comunidadtelebotsapkbot. El identificador del canal, el operador y las etapas autorizadas no se asumen. release-config.js está desactivado; no contiene credenciales. GitHub compila y prueba, Telegram Serverless aloja el código del bot. El handler solo valida identidad y permiso mediante /apk_preflight en DM del operador configurado; no puede publicar en un canal.

## Controles antes de publicar
- El plan valida el SHA-256 de los bytes del APK y requiere manifiesto, paquete, versión, certificado permitido, Crashlytics cuando aplique, ZIP y ELF por ABI. La evidencia debe generarse y verificarse en CI de confianza; un JSON de un PR, valores de ejemplo o un artefacto con firma temporal no autorizan publicación. No usar la firma de Play como certificado de una descarga directa.
- Verificar instalación, arranque y reanudación, sin crash ni ANR, en API mínima y actual por cada ABI presente; confirmar la página real de 16 KiB para ABIs de 64 bits. Para ARM64 exigir pruebas físicas en Galaxy A56 SM-A566B y Tab A9+ 5G SM-X216B. Para RC/estable, también UI y actualización sin perder datos. Cualquier combinación sin evidencia bloquea la publicación; esta matriz no promete cobertura de todos los modelos Android.
- El Bot API alojado limita sendDocument a 50 MB. El plan para APKs mayores exige un asset público de Release expresamente aprobado con los mismos bytes, y no acepta URLs firmadas o de Artifacts privadas. No publica el Release ni el mensaje por sí mismo.
- Deducir un resultado por digest + canal y guardar el message_id cuando exista envío real. No reintentar un envío de resultado incierto sin conciliación; no habilitar envío automático hasta verificar el destino, etapas, identidad, permisos, procedencia de la evidencia y tamaño. Hacer antes una prueba end-to-end con una APK no diagnóstica en un destino de prueba autorizado.

## Integración que queda pendiente
Los endpoints de Telegram Serverless documentados son invocados por Mini Apps con contexto de usuario; no son webhooks públicos para GitHub Actions. No se simula un usuario ni se supone soporte de un cron. Una publicación nativa puede aprobarse desde Telegram y consumir un manifiesto de release de procedencia comprobada. Para automatizar sin intervención, validar primero un puente soportado; la alternativa sería un job protegido de GitHub que use Bot API directamente, sin servidor propio, solo si el propietario acepta esa ruta. No activar los dos emisores para la misma versión. Comprobar qué módulos tiene el bot: un push de Telegram Serverless sustituye el conjunto desplegado, incluidas eliminaciones. No desplegar este árbol sin revisión de lo que ya existe.

Fuentes: [Telegram Serverless](https://core.telegram.org/bots/serverless/), [Telegram Bot API](https://core.telegram.org/bots/api#senddocument), [Android 16 KiB](https://developer.android.com/guide/practices/page-sizes).
