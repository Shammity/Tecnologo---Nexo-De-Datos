# Datos sintéticos para desarrollo local

`scripts/database/seed_local_dev.py` crea un administrador local y registros
académicos ficticios para probar la aplicación. Solo admite el host local y la
base `anexo_de_datos`; también se niega a insertar datos si encuentra registros
existentes en tablas de la aplicación. No borra ni reemplaza filas.

El generador crea roles compatibles con la aplicación (incluido Profesor con
ID 4), 11 grados, 44 grupos, 66 docentes de prueba, 2.000 estudiantes,
asignaciones y horarios sin cruces, cuatro periodos, actividades y notas,
asistencia, resúmenes, reportes de inasistencia, observaciones y comunicados.
Los datos ficticios usan el dominio reservado `example.test`.

## Preparar el entorno

`scripts/setup_python_venv.ps1` crea `.env` desde `.env.example` si todavía no
existe; nunca sobrescribe un `.env` local existente. Completa estas variables
en `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_USER=docstry_app
DB_PASSWORD=<contraseña del PostgreSQL local>
DB_NAME=anexo_de_datos
DEV_SEED_ADMIN_EMAIL=<correo que usarás para iniciar sesión como administrador>
DEV_SEED_PASSWORD=<contraseña para las cuentas sintéticas locales>
```

`DEV_SEED_PASSWORD` se guarda únicamente como hash BCrypt en las cuentas; el
archivo `.env` está excluido de Git. Si se usa `123456` para pruebas, limitarlo
a esta base local y cambiarlo antes de cualquier despliegue. El generador no
envía credenciales por correo.

## Ejecutar

Primero revisa el destino y el plan sin modificar la base:

```powershell
.\.venv\Scripts\python.exe .\scripts\database\seed_local_dev.py
```

Para poblar una base local vacía:

```powershell
.\.venv\Scripts\python.exe .\scripts\database\seed_local_dev.py --apply
```

También se puede pedir a `scripts/start_postgres.ps1` que aplique el seed local
después de preparar el esquema:

```powershell
.\scripts\start_postgres.ps1 -SeedDevelopmentData
```

La marca `_local_dev_seed_runs` hace que una segunda ejecución no duplique los
registros. No uses estas cuentas ni datos sintéticos en producción.
