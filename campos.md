# Campos de la consulta

- `clave` selecciona el origen HTTPS completo en el mapa fijo `ORIGENES`. El origen incluye el esquema, el host y el puerto cuando está configurado explícitamente. La selección ocurre antes de construir la solicitud.
- `identificador` aporta el último segmento debajo de `/productos/`. Se codifica en UTF-8 con escapes porcentuales. Las barras pasan a `%2F` y los valores `.` y `..` también se escapan. La prueba divide la ruta antes de decodificar el segmento y recupera el identificador original.
