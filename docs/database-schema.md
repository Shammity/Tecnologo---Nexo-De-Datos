# Estructura de la base de datos

Este documento resume el esquema PostgreSQL de `anexo_de_datos`; describe
estructura, no registros. Este repositorio público no incluye respaldos ni
dumps de base de datos. Para iniciar una base local, proporciona un archivo
custom-format verificado que contenga solo el esquema, como se explica en
[`docs/postgresql-migration.md`](./postgresql-migration.md).

## Convenciones

- Todas las tablas pertenecen al esquema `public`.
- Las columnas `id_*` principales son enteros autogenerados mediante
  secuencias PostgreSQL.
- `NOT NULL` se indica con **NN**. Las demás columnas permiten `NULL`, salvo
  que tengan un valor predeterminado indicado.
- `PK` es clave primaria, `UK` es restricción única y `FK` es clave foránea.
- Las columnas `created_at` y `updated_at` se almacenan como
  `timestamp without time zone`.
- Los tipos `*_enum` son tipos enumerados PostgreSQL definidos en el dump.

## Tablas y columnas

### Seguridad y usuarios

#### `roles`

Catálogo de roles del sistema.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_rol` | integer | PK |
| `nombre_rol` | varchar(50) | NN, UK |
| `descripcion` | varchar(255) | |
| `permisos` | jsonb | |
| `created_at`, `updated_at` | timestamp | |

#### `permisos`

Permisos asignados a cada rol.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_permiso` | integer | PK |
| `id_rol` | integer | NN, FK -> `roles.id_rol` |
| `nombre_permiso` | varchar(100) | NN |
| `descripcion` | varchar(255) | |
| `modulo`, `accion` | varchar(50) | |
| `permitido` | boolean | |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_rol`, `nombre_permiso`).

#### `usuarios`

Usuarios autenticables, incluidos docentes y personal administrativo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_usuario` | integer | PK |
| `documento` | varchar(20) | NN, UK |
| `nombre`, `apellido` | varchar(100) | NN |
| `correo` | varchar(100) | NN, UK |
| `contrasena_hash` | varchar(255) | NN |
| `id_rol` | integer | NN, FK -> `roles.id_rol` |
| `is_activo` | boolean | |
| `ultimo_acceso` | timestamp | |
| `created_at`, `updated_at` | timestamp | |

### Estructura académica

#### `niveles`

Niveles educativos.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_nivel` | integer | PK |
| `nombre_nivel` | varchar(50) | NN, UK |
| `descripcion` | varchar(255) | |
| `created_at`, `updated_at` | timestamp | |

#### `grados`

Grados asociados a un nivel.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_grado` | integer | PK |
| `numero_grado` | integer | NN, UK |
| `id_nivel` | integer | NN, FK -> `niveles.id_nivel` |
| `nombre_grado` | varchar(255) | |
| `created_at`, `updated_at` | timestamp | |

#### `grupos`

Grupos o cursos pertenecientes a un grado.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_grupo` | integer | PK |
| `codigo_grupo` | varchar(20) | NN, UK |
| `id_grado` | integer | NN, FK -> `grados.id_grado` |
| `capacidad_maxima` | integer | Predeterminado: 40 |
| `created_at`, `updated_at` | timestamp | |

#### `materias`

Catálogo de asignaturas.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_materia` | integer | PK |
| `nombre_materia` | varchar(100) | NN, UK |
| `codigo_materia` | varchar(20) | |
| `intensidad_horaria` | integer | |
| `descripcion` | varchar(255) | |
| `created_at`, `updated_at` | timestamp | |

#### `asignaciones_docente`

Relaciona un usuario docente con una materia, grado y grupo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_asignacion` | integer | PK |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `id_grado` | integer | NN, FK -> `grados.id_grado` |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `año_lectivo` | integer | Predeterminado: 2025 |
| `estado` | estado_asignacion_enum | Predeterminado: `Activa` |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_usuario`, `id_materia`, `id_grado`, `id_grupo`).

#### `horarios`

Horario de una asignación docente para un grupo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_horario` | integer | PK |
| `id_asignacion` | integer | NN, FK -> `asignaciones_docente.id_asignacion` |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `dia_semana` | dia_semana_enum | NN |
| `hora_inicio`, `hora_fin` | time | NN |
| `numero_bloque` | integer | |
| `aula` | varchar(50) | |
| `observaciones` | varchar(255) | |
| `created_at`, `updated_at` | timestamp | |

### Estudiantes

#### `estudiantes`

Información básica y de contacto de los estudiantes.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_estudiante` | integer | PK |
| `documento` | varchar(20) | NN, UK |
| `nombre`, `apellido` | varchar(100) | NN |
| `fecha_nacimiento` | date | |
| `genero` | genero_estudiante_enum | |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `acudiente_nombre` | varchar(100) | |
| `acudiente_telefono` | varchar(20) | |
| `correo` | varchar(255) | UK |
| `direccion` | varchar(255) | |
| `estado` | estado_estudiante_enum | Predeterminado: `Activo` |
| `created_at`, `updated_at` | timestamp | |

### Periodos y calificaciones

#### `periodos`

Periodos académicos del año lectivo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_periodo` | integer | PK |
| `numero_periodo` | integer | NN, UK |
| `nombre_periodo` | varchar(50) | |
| `fecha_inicio`, `fecha_fin` | date | NN |
| `estado` | estado_periodo_enum | |
| `porcentaje` | numeric(5,2) | |
| `created_at`, `updated_at` | timestamp | |

#### `actividades`

Actividades evaluables creadas por un usuario.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_actividad` | integer | PK |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `nombre_actividad` | varchar(150) | NN |
| `descripcion` | text | |
| `tipo_actividad` | tipo_actividad_enum | Predeterminado: `Tarea` |
| `fecha_creacion`, `fecha_vencimiento` | timestamp | |
| `puntaje_maximo`, `ponderacion` | numeric(5,2) | Predeterminados: 100.00 y 10.00 |
| `estado` | estado_actividad_enum | Predeterminado: `Abierta` |
| `created_at`, `updated_at` | timestamp | |

#### `actividades_periodo`

Asocia actividades con periodos.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_actividad_periodo` | integer | PK |
| `id_actividad` | integer | NN, FK -> `actividades.id_actividad` |
| `id_periodo` | integer | NN, FK -> `periodos.id_periodo` |
| `created_at` | timestamp | |

UK: (`id_actividad`, `id_periodo`).

#### `notas`

Calificaciones de estudiantes en actividades y materias.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_nota` | integer | PK |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `id_actividad` | integer | NN, FK -> `actividades.id_actividad` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `id_periodo` | integer | NN, FK -> `periodos.id_periodo` |
| `puntaje_obtenido`, `porcentaje` | numeric(5,2) | |
| `calificacion` | varchar(20) | |
| `observaciones` | varchar(255) | |
| `fecha_calificacion` | timestamp | |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_estudiante`, `id_actividad`).

#### `boletin_puestos`

Puesto y promedio de un estudiante en un grupo y periodo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_boletin_puesto` | integer | PK |
| `id_estudiante`, `id_grupo` | integer | NN |
| `id_periodo` | integer | |
| `es_definitiva` | boolean | Predeterminado: false |
| `promedio` | numeric(5,2) | |
| `total_fallas` | integer | Predeterminado: 0 |
| `puesto` | integer | |
| `fecha_generado` | timestamp | Predeterminado: CURRENT_TIMESTAMP |

UK: (`id_estudiante`, `id_grupo`, `id_periodo`, `es_definitiva`).

### Asistencia

#### `asistencia`

Registro de asistencia de un estudiante por fecha y periodo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_asistencia` | integer | PK |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `id_periodo` | integer | NN, FK -> `periodos.id_periodo` |
| `fecha_asistencia` | date | NN |
| `tipo_registro` | tipo_registro_asistencia_enum | Predeterminado: `Día` |
| `hora_inicio`, `hora_fin` | time | |
| `estado` | estado_asistencia_enum | Predeterminado: `Presente` |
| `observaciones` | varchar(255) | |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_estudiante`, `fecha_asistencia`).

#### `plantillas_docente`

Plantillas de criterios creadas por docentes.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_plantilla` | integer | PK |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `nombre_plantilla` | varchar(100) | NN |
| `descripcion` | varchar(255) | |
| `criterios_count` | integer | |
| `ruta_archivo` | varchar(500) | |
| `tamaño_archivo` | integer | |
| `id_materia` | integer | FK -> `materias.id_materia` |
| `id_periodo` | integer | FK -> `periodos.id_periodo` |
| `created_at`, `updated_at` | timestamp | |

#### `criterios_plantilla`

Criterios y pesos de una plantilla docente.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_criterio` | integer | PK |
| `id_plantilla` | integer | NN, FK -> `plantillas_docente.id_plantilla` |
| `nombre_criterio` | varchar(150) | NN |
| `descripcion` | varchar(255) | |
| `peso_porcentaje` | numeric(5,2) | Predeterminado: 0.00 |
| `orden` | integer | Predeterminado: 1 |
| `created_at`, `updated_at` | timestamp | |

#### `asistencias_diarias`

Cabecera de asistencia tomada en una clase.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_asistencia_diaria` | integer | PK |
| `id_plantilla` | integer | NN, FK -> `plantillas_docente.id_plantilla` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `id_docente` | integer | NN, FK -> `usuarios.id_usuario` |
| `id_grupo` | integer | NN, FK -> `grupos.id_grupo` |
| `fecha_registro` | date | NN |
| `hora_clase` | time | |
| `estado` | estado_asistencia_diaria_enum | Predeterminado: `activa` |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_plantilla`, `id_materia`, `fecha_registro`).

#### `detalle_asistencia`

Detalle de asistencia por estudiante en una asistencia diaria.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_detalle_asistencia` | integer | PK |
| `id_asistencia_diaria` | integer | NN, FK -> `asistencias_diarias.id_asistencia_diaria` |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `asistio` | asistio_detalle_enum | Predeterminado: `no_registrado` |
| `justificante_id` | integer | FK -> `justificantes_ausencia.id_justificante` |
| `comentario` | text | |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_asistencia_diaria`, `id_estudiante`).

#### `asistencias_por_periodo`

Totales consolidados de asistencia por estudiante, materia y periodo.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_asistencia_periodo` | integer | PK |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `id_periodo` | integer | NN, FK -> `periodos.id_periodo` |
| `total_presencias`, `total_ausencias`, `total_tardios`, `total_no_registrados`, `total_clases_programadas` | integer | Predeterminado: 0 |
| `porcentaje_asistencia` | numeric(5,2) | Predeterminado: 0.00 |
| `estado_asistencia` | estado_asistencia_periodo_enum | Predeterminado: `regular` |
| `created_at`, `updated_at` | timestamp | |

UK: (`id_estudiante`, `id_materia`, `id_periodo`).

#### `justificantes_ausencia`

Documentos y aprobación de ausencias.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_justificante` | integer | PK |
| `id_asistencia` | integer | NN, FK -> `asistencia.id_asistencia` |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `tipo_justificante` | tipo_justificante_enum | Predeterminado: `Otro` |
| `archivo_path` | varchar(255) | |
| `descripcion` | text | |
| `aprobado` | boolean | Predeterminado: false |
| `aprobado_por` | integer | FK -> `usuarios.id_usuario` |
| `fecha_aprobacion` | timestamp | |
| `fecha_documento` | date | |
| `created_at`, `updated_at` | timestamp | |

#### `auditoria_asistencias`

Historial de cambios en asistencias diarias.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_auditoria` | integer | PK |
| `id_asistencia_diaria` | integer | NN, FK -> `asistencias_diarias.id_asistencia_diaria` |
| `id_docente_registrador` | integer | NN, FK -> `usuarios.id_usuario` |
| `accion` | accion_auditoria_enum | Predeterminado: `creada` |
| `cambios_realizados` | jsonb | |
| `ip_address` | varchar(45) | |
| `user_agent` | varchar(255) | |
| `fecha_accion` | timestamp | Predeterminado: CURRENT_TIMESTAMP |

#### `reportes_inasistencias`

Resumen de inasistencias y acciones tomadas.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_reporte_inasistencia` | integer | PK |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `id_materia` | integer | NN, FK -> `materias.id_materia` |
| `id_periodo` | integer | NN, FK -> `periodos.id_periodo` |
| `total_inasistencias`, `inasistencias_sin_justificar`, `inasistencias_justificadas` | integer | NN |
| `porcentaje_inasistencia` | numeric(5,2) | |
| `es_critica` | boolean | |
| `estado_reporte` | estado_reporte_inasistencia_enum | |
| `acciones_tomadas` | text | |
| `fecha_reporte`, `updated_at` | timestamp | |

### Comunicaciones y seguimiento

#### `comunicados_rectoria`

Comunicados publicados por usuarios autorizados.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_comunicado` | integer | PK |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `titulo` | varchar(150) | NN |
| `contenido` | text | NN |
| `tipo_comunicado` | tipo_comunicado_enum | Predeterminado: `Información` |
| `audiencia` | audiencia_comunicado_enum | Predeterminado: `Todos` |
| `prioridad` | prioridad_comunicado_enum | Predeterminado: `Media` |
| `fecha_publicacion` | timestamp | Predeterminado: CURRENT_TIMESTAMP |
| `activo` | boolean | Predeterminado: true |
| `created_at`, `updated_at` | timestamp | |

#### `observador`

Registro de observaciones y casos de convivencia por estudiante.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_observacion` | integer | PK |
| `id_estudiante` | integer | NN, FK -> `estudiantes.id_estudiante` |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `tipo_observacion` | tipo_observacion_enum | |
| `descripcion` | text | NN |
| `fecha_observacion` | timestamp | |
| `categoria` | varchar(50) | |
| `compromiso`, `medidas_inmediatas`, `seguimiento` | text | |
| `protocolo_tipo` | protocolo_tipo_enum | |
| `estado_caso` | estado_caso_enum | NN |
| `fecha_seguimiento`, `fecha_remision` | date | |
| `entidad_remitida` | varchar(120) | |
| `numero_radicado` | varchar(80) | |
| `acudiente_notificado` | boolean | NN |
| `fecha_notificacion` | timestamp | |
| `descargos_estudiante` | text | |
| `created_at`, `updated_at` | timestamp | |

#### `documentos_secretaria`

Documentos administrativos asociados a usuarios.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_documento` | integer | PK |
| `id_usuario` | integer | NN, FK -> `usuarios.id_usuario` |
| `tipo_documento` | tipo_documento_enum | Predeterminado: `Otro` |
| `titulo_documento` | varchar(150) | NN |
| `descripcion` | text | |
| `archivo_path` | varchar(255) | |
| `fecha_documento` | date | |
| `estado` | estado_documento_enum | Predeterminado: `Borrador` |
| `created_at`, `updated_at` | timestamp | |

#### `log_registro`

Auditoría de acciones realizadas sobre registros.

| Columna | Tipo | Reglas |
|---|---|---|
| `id_log` | integer | PK |
| `id_usuario` | integer | FK -> `usuarios.id_usuario` |
| `tipo_accion` | tipo_accion_log_enum | |
| `tabla_afectada` | varchar(50) | |
| `registro_id` | integer | |
| `descripcion` | text | |
| `ip_address` | varchar(45) | |
| `user_agent` | varchar(255) | |
| `timestamp_accion`, `created_at` | timestamp | |

## Relaciones principales

```text
niveles 1 ──< grados 1 ──< grupos 1 ──< estudiantes
roles 1 ──< usuarios
usuarios + materias + grados + grupos ──< asignaciones_docente
asignaciones_docente 1 ──< horarios
usuarios + grupos + materias ──< actividades
actividades >──< periodos mediante actividades_periodo
estudiantes + actividades + materias + periodos ──< notas
estudiantes + materias + periodos ──< asistencias_por_periodo
plantillas_docente 1 ──< criterios_plantilla
plantillas_docente 1 ──< asistencias_diarias 1 ──< detalle_asistencia
estudiantes + materias + periodos ──< reportes_inasistencias
usuarios 1 ──< comunicados_rectoria, documentos_secretaria, observador, log_registro
```

Las reglas `ON DELETE` están definidas en el dump. En general, las tablas
dependientes de contenido transaccional usan `CASCADE`, mientras que las
asignaciones y calificaciones protegen sus registros principales con
`RESTRICT`; las referencias de auditoría usan `SET NULL` cuando corresponde.

## Tipos enumerados

El esquema define enumeraciones para estados y categorías de actividades,
asistencia, estudiantes, periodos, reportes, documentos, observaciones,
comunicados y auditoría. Para conocer los valores exactos de una instalación,
ejecuta:

```sql
SELECT typname, enumlabel
FROM pg_type
JOIN pg_enum ON pg_enum.enumtypid = pg_type.oid
WHERE typnamespace = 'public'::regnamespace
ORDER BY typname, enumsortorder;
```

## Auditoría de eliminación de estudiantes

El trigger `trg_estudiantes_before_delete`, definido en
[`scripts/database/trigger_delete_estudiante.sql`](../scripts/database/trigger_delete_estudiante.sql),
registra la eliminación en `log_registro` antes de borrar el estudiante.
También registra los conteos de sus relaciones en asistencia, justificantes,
reportes, observador y notas. El script de inicio restaura un dump local de
solo esquema; el trigger debe estar incluido en ese dump o instalarse mediante
el script SQL indicado.

## Consultar la estructura en una instancia activa

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_type = 'BASE TABLE'
ORDER BY table_name;

SELECT table_name, column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;
```
