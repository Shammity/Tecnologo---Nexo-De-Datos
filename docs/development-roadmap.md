# Plan de desarrollo y migracion

Este documento centraliza los pasos planificados para convertir Nexo de Datos
en una aplicacion estable con convivencia Flask + C#, PostgreSQL y
responsabilidades separadas por tipo de operacion.

Documentos relacionados:

- [Arquitectura](/C:/Users/Larry/OneDrive/Escritorio/sexoooooo/Tecnologo---Nexo-De-Datos/docs/architecture.md)
- [Inventario hibrido](/C:/Users/Larry/OneDrive/Escritorio/sexoooooo/Tecnologo---Nexo-De-Datos/docs/hybrid-route-inventory.md)
- [Seguimiento PostgreSQL y C#](/C:/Users/Larry/OneDrive/Escritorio/sexoooooo/Tecnologo---Nexo-De-Datos/docs/postgres-csharp-migration-tracker.md)
- [Migracion PostgreSQL](/C:/Users/Larry/OneDrive/Escritorio/sexoooooo/Tecnologo---Nexo-De-Datos/docs/postgresql-migration.md)
- [Despliegue](/C:/Users/Larry/OneDrive/Escritorio/sexoooooo/Tecnologo---Nexo-De-Datos/DEPLOYMENT.md)

## Estado objetivo

- Flask conserva las URLs publicas y actua como puerta de entrada durante la
  migracion.
- C# ASP.NET Core administra consultas, escrituras, reglas de negocio y
  transacciones.
- Python conserva PDF, Excel, ZIP, plantillas, archivos adjuntos y correo.
- PostgreSQL es la base activa y fuente oficial de datos.
- Las sesiones, permisos y respuestas se comparan antes de cambiar el destino
  interno de una ruta.
- Las operaciones destructivas requieren confirmacion, respaldo y alcance
  documentado.

## Fase 1 — Preparar y validar el entorno

- [ ] Revisar que el entorno Python, el entorno virtual y las dependencias sean
  reproducibles en Windows y Linux.
- [ ] Confirmar que la aplicacion Flask inicia con PostgreSQL local.
- [ ] Confirmar que la API C# inicia con las variables `DB_*` o `POSTGRES_*`.
- [ ] Crear una base local exclusiva para desarrollo.
- [ ] Completar las variables locales de `.env`.
- [ ] Definir una estrategia segura de secretos para desarrollo, Docker y
  produccion.
- [ ] Evitar usar cuentas o datos sintéticos fuera de desarrollo.
- [ ] Documentar los comandos exactos de inicio, detención y verificación.
- [ ] Agregar pruebas automatizadas minimas de arranque y salud.

**Criterio de finalizacion:** ambos servicios arrancan, se conectan a
PostgreSQL y pueden comprobarse mediante endpoints o scripts reproducibles.

## Fase 2 — Terminar la migracion PostgreSQL

- [ ] Confirmar que existen las 27 tablas esperadas.
- [ ] Comparar conteos con el origen MySQL antes de retirar respaldos históricos.
- [ ] Verificar claves primarias y foraneas.
- [ ] Verificar secuencias e identidad en tablas con IDs autogenerados.
- [ ] Instalar y probar `trg_estudiantes_before_delete`.
- [ ] Confirmar que el trigger registra usuario, IP, agente y relaciones antes
  de eliminar un estudiante.
- [ ] Convertir todo SQL activo restante desde sintaxis MySQL a PostgreSQL.
- [ ] Corregir placeholders, upserts, tipos, enums y errores especificos.
- [ ] Validar las rutas principales contra la instancia PostgreSQL migrada.
- [ ] Crear un respaldo PostgreSQL independiente.
- [ ] Restaurar el respaldo en una base de prueba.

**Criterio de finalizacion:** estructura, datos, claves, secuencias, trigger y
rutas principales funcionan exclusivamente sobre PostgreSQL y el respaldo puede
restaurarse.

## Fase 3 — Definir identidad compartida Flask ↔ C#

- [ ] Elegir una estrategia para compartir identidad y roles:
  - Sesion compartida mediante cookie secreta compartida, o
  - identidades firmadas de corta duracion emitidas por Flask.
- [ ] Definir expiracion, revocacion y refresco de la identidad.
- [ ] Identificar en C# los roles administrativos y sus permisos exactos.
- [ ] Eliminar el intercambio de identidad basado en headers confiados sin
  autenticacion segura.
- [ ] Mantener el secreto `CSHARP_PROXY_SECRET` fuera de Git y usar TLS o red
  privada en despliegue.
- [ ] Registrar intentos fallidos y denegaciones sin exponer secretos.
- [ ] Establecer la ruta exacta para obtener el usuario en Flask y C#.
- [ ] Proteger nuevamente todas las rutas C# por modulo y metodo.
- [ ] Comparar respuestas de autorizacion entre Flask y C#.

**Criterio de finalizacion:** Flask y C# reconocen el mismo usuario, rol,
expiracion y permisos sin aceptar headers internos no autorizados.

## Fase 4 — Comparar y validar Auth y Usuarios

- [ ] Revisar login, logout y comprobacion de sesion.
- [ ] Revisar registro de usuarios y rol Profesor asignado.
- [ ] Revisar cambio de contraseña y verificacion de contraseña actual.
- [ ] Confirmar compatibilidad BCrypt con los hashes existentes.
- [ ] Validar expiracion y renovacion de la cookie C#.
- [ ] Comparar errores y formatos de respuesta con Flask.
- [ ] Revisar altas, modificaciones, activaciones y eliminaciones.
- [ ] Confirmar auditoria de operaciones administrativas.
- [ ] Activar el proxy solo despues de las pruebas comparativas.

**Criterio de finalizacion:** auth y usuarios tienen contratos, permisos,
auditoria y respuestas equivalentes en Flask y C#.

## Fase 5 — Completar Estudiantes y Academico

- [ ] Validar CRUD completo de estudiantes.
- [ ] Revisar filtros por grado y grupo.
- [ ] Validar documento, nombres, telefono y fecha de nacimiento.
- [ ] Revisar relaciones del estudiante y eliminacion transaccional.
- [ ] Confirmar el trigger y la limpieza de relaciones al eliminar.
- [ ] Validar grados, grupos y materias.
- [ ] Validar asignaciones entre docente, grado, grupo y materia.
- [ ] Comparar respuestas, permisos y datos con Flask.
- [ ] Activar el proxy de `estudiantes` y `academico` solo despues de validarlos.

**Criterio de finalizacion:** estudiantes y academico estan comparados,
validados y pueden atenderse por C# detras de las mismas URLs.

## Fase 6 — Completar Docentes y Horarios

- [ ] Validar consultas administrativas de docentes.
- [ ] Validar docentes disponibles y asignaciones actuales.
- [ ] Validar el panel `mis-materias`.
- [ ] Validar el panel `mi-horario`.
- [ ] Mantener en Python el POST masivo de asignaciones hasta comparar contrato.
- [ ] Validar permisos por rol en escrituras y consultas.
- [ ] Validar cruces de horario del grupo.
- [ ] Validar cruces de horario del docente.
- [ ] Validar altas, modificaciones y eliminaciones.
- [ ] Mantener exportacion PDF de horarios en Python.
- [ ] Comparar auditoria y efectos sobre registros historicos.
- [ ] Activar los proxies de `docentes` y `horarios` por metodo y ruta.

**Criterio de finalizacion:** CRUD y consultas de horarios estan validados;
PDF permanece en Python y no hay conflictos historicos.

## Fase 7 — Separar Calificaciones

### Datos funcionales para C#

- [ ] Migrar filtros de grados, grupos, materias y periodos.
- [ ] Migrar consulta de tabla de calificaciones.
- [ ] Migrar actividades.
- [ ] Migrar notas individuales.
- [ ] Migrar notas por lote.
- [ ] Validar permisos por docente, coordinador y administrador.
- [ ] Validar periodos modificables y periodos cerrados.
- [ ] Comparar respuestas y efectos de escritura con Flask.

### Documentos y archivos que permanecen en Python

- [ ] Conservar generacion y descarga de plantillas Excel.
- [ ] Conservar lectura y escritura de planillas.
- [ ] Conservar acuerdos pedagogicos.
- [ ] Conservar sincronizacion y estructura de carpetas.
- [ ] Conservar carga manual de planillas.
- [ ] Conservar descarga institucional.
- [ ] Conservar archivos ZIP por periodo.
- [ ] Conservar historial y copias anteriores.
- [ ] Corregir diferencias de nombres de respuestas del frontend.
- [ ] Definir carpeta oficial en servidor para planillas.
- [ ] Definir carga web, carpeta compartida o agente de escritorio.
- [ ] Definir politica de conflictos, versiones y archivado.
- [ ] Definir comportamiento sin conexion o ante cargas simultaneas.

**Criterio de finalizacion:** C# administra los datos y Python administra los
documentos sin duplicar notas ni perder el historial.

## Fase 8 — Consolidar Asistencia

- [ ] Definir la convivencia entre `registros` legacy y asistencia moderna.
- [ ] Comparar tablas, estados y efectos de ambas implementaciones.
- [ ] Consolidar el endpoint moderno sin romper la interfaz actual.
- [ ] Migrar filtros, estudiantes, tabla y guardado de asistencia a C#.
- [ ] Migrar resumen y consolidados funcionales a C#.
- [ ] Mantener carga y aprobacion de justificantes con manejo de archivo en
  Python.
- [ ] Mantener descarga de justificantes en Python.
- [ ] Mantener reportes generales y consolidados Excel en Python.
- [ ] Validar escritura de tablas modernas y tablas legacy.
- [ ] Retirar dependencias legacy solo despues de confirmar consumidores.
- [ ] Conservar alias existentes durante la transicion.

**Criterio de finalizacion:** existe una sola fuente funcional de asistencia
consecutiva y los documentos siguen conservando su formato institucional.

## Fase 9 — Implementar modulos restantes

### Periodos

- [ ] Migrar consulta, alta, modificacion y estado a C#.
- [ ] Probar resumen de avance por grado.
- [ ] Tratar `reset-ciclo` como operacion destructiva separada.
- [ ] Documentar tablas, archivos, secuencias y permisos afectados.
- [ ] Exigir respaldo y confirmacion antes de ejecutar el reset.

### Comunicados

- [ ] Migrar CRUD a C#.
- [ ] Probar reglas de audiencia: Todos, Estudiantes, Docentes, Padres y
  Administrativo.
- [ ] Validar roles administrativos.
- [ ] Definir vigencia y estados activo/inactivo.

### Observador

- [ ] Migrar CRUD de observaciones a C#.
- [ ] Separar seguimiento, auditoria y datos de estudiantes.
- [ ] Mantener formatos PDF en Python.
- [ ] Validar formulario, fechas y tipos de observacion.

### Reportes y correo

- [ ] Mantener boletines, Excel, PDF, adjuntos y SMTP en Python.
- [ ] Evaluar migracion individual de consultas simples de reportes.
- [ ] Migrar primero operaciones de datos; no mezclar generacion documental.
- [ ] Probar envio individual y masivo.
- [ ] Validar credenciales SMTP y plantillas.
- [ ] Revisar logs y auditoria.

**Criterio de finalizacion:** cada modulo conserva URL, permisos, datos y
documentos correctos, aun cuando su implementacion se reparta entre Flask,
C# y Python.

## Fase 10 — Seguridad, calidad y operacion

- [ ] Revisar autenticacion y autorizacion en todas las rutas.
- [ ] Evitar confiar en headers internas fuera del proxy firmado.
- [ ] Aplicar proteccion CSRF donde corresponda.
- [ ] Configurar cookies seguras y HTTPS en produccion.
- [ ] Configurar CORS por ambiente.
- [ ] Revisar cargas de archivos por extension, tamaño y ruta.
- [ ] Evitar rutas que permitan lectura fuera de `storage/uploads`.
- [ ] Registrar errores sin cuerpos de solicitud ni contraseñas.
- [ ] Revisar dependencias Python y NuGet.
- [ ] Crear pruebas automatizadas por modulo.
- [ ] Ejecutar validacion contra PostgreSQL con datos sintéticos.
- [ ] Ejecutar validacion de proxy Flask ↔ C#.
- [ ] Comprobar rendimiento de consultas y eliminaciones masivas.
- [ ] Documentar recuperacion ante fallos.
- [ ] Definir respaldos de PostgreSQL y `storage/uploads`.

## Fase 11 — Despliegue

- [ ] Completar `.env.production` sin secretos versionados.
- [ ] Configurar base PostgreSQL externa y accesible.
- [ ] Confirmar TLS entre clientes y servidor.
- [ ] Configurar TLS con el proveedor PostgreSQL si es requerido.
- [ ] Construir y arrancar con Docker Compose.
- [ ] Confirmar persistencia de `app_uploads`.
- [ ] Confirmar persistencia de `postgres_data`.
- [ ] Probar reinicio y recreacion de contenedores.
- [ ] Restaurar respaldos en un entorno limpio.
- [ ] Configurar Gunicorn, ASP.NET Core y proxy inverso.
- [ ] Configurar registros y rotacion.
- [ ] Verificar health checks.
- [ ] Realizar una prueba final antes del corte de produccion.
- [ ] Mantener Flask como fallback hasta estabilizar C#.

**Criterio de finalizacion:** despliegue reproducible, persistente, seguro y con
retroceso a Flask disponible.

## Orden recomendado inmediato

1. Identidad compartida Flask/C#.
2. Validacion completa de PostgreSQL.
3. Pruebas comparativas de Auth y Usuarios.
4. Activacion y comparacion de Estudiantes y Academico.
5. Docentes y Horarios.
6. Calificaciones por responsabilidad.
7. Consolidacion de asistencia.
8. Periodos, comunicados y observador.
9. Reportes, boletines y correo.
10. Seguridad, pruebas y despliegue.
