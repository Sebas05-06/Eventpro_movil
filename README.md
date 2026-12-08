# EventPro Móvil

Aplicación móvil en Flet para gestionar eventos, recintos y cotizaciones de EventPro. No tiene base de datos local: consume la API REST v1 que está en producción (Laravel con Sanctum).

Proyecto de la asignatura Fundamentos de Aplicaciones Móviles.

## Requisitos

- Python 3.10 o superior
- Git

## Instalación

```powershell
git clone https://github.com/Sebas05-06/eventpro-movil.git
cd eventpro-movil
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell bloquea la activación del entorno virtual, ejecuta una sola vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a activarlo.

## URL de la API

La URL se define en un solo lugar: la variable `API_BASE_URL` de `config.py`. Por defecto apunta a producción:

```python
API_BASE_URL = "https://www.practica.website/api/v1"
```

Para probar contra una API local, cambia esa variable a `http://localhost:8000/api/v1`.

## Ejecución

```powershell
flet run main.py
```

La primera vez descarga componentes y puede tardar unos minutos. Se abre una ventana con la pantalla de inicio de sesión.

La API de producción se aloja en un plan gratuito que se suspende por inactividad: la primera petición puede tardar hasta un minuto.

## Usuarios de prueba

El administrador y el cliente de prueba se entregan por separado junto con el trabajo. Las credenciales no se incluyen en el repositorio.

## Estructura

```text
main.py                       arranque, menú lateral y navegación por rol
config.py                     URL base de la API y ajustes generales
models.py                     modelos de datos (usuario, evento, recinto, cotización)
validators.py                 validaciones de formularios
services/
  api_client.py               cliente HTTP central: URL base, cabeceras y token
  auth_service.py             inicio y cierre de sesión
  resumen_service.py          indicadores del dashboard
  eventos_service.py          CRUD de eventos
  recintos_service.py         CRUD de recintos
  cotizaciones_service.py     CRUD de cotizaciones
  ubicaciones_service.py      departamentos y ciudades
ui/
  components.py               controles personalizados, tema, paleta e íconos
  screens/
    login.py                  inicio de sesión
    dashboard.py              indicadores y gráficos
    eventos.py                gestión de eventos
    recintos.py               gestión de recintos
    historial.py              tabla de eventos con filtros
    cotizaciones.py           cotizaciones y regla de negocio
    ubicaciones.py            departamentos y ciudades de Colombia
```

## Funciones

- Inicio de sesión contra `POST /login` con token persistente en el dispositivo; el cierre de sesión revoca el token en la API.
- Menú lateral distinto para cada rol: el administrador ve seis módulos y el cliente cuatro.
- CRUD de eventos, recintos y cotizaciones con formularios validados y diálogo de confirmación antes de crear, editar o eliminar.
- El Dropdown de recintos del formulario de eventos se llena con los datos de la API.
- Fechas elegidas con DatePicker; los campos numéricos rechazan texto y los de texto validan largo y caracteres especiales.
- Historial de eventos con tabla ordenable, filtros por texto, estado, tipo y fechas, y paginación.
- Dashboard con indicadores del endpoint de resumen, gráfico circular, de barras y de línea, y últimos registros.
- Regla de negocio: el cliente solo modifica sus cotizaciones pendientes, con aviso visual; un recinto no puede estar en dos eventos con fechas que se crucen y el error 422 de la API se muestra en el formulario.
- Departamentos y ciudades de Colombia, consumidos a través del endpoint `/departamentos` de la API.
- Tema claro y oscuro, con paleta e íconos consistentes.
- Indicadores de carga en login, listas, formularios y gráficos.

## Tecnologías

- Flet 1.1.4 y flet-charts 1.1.4
- httpx
- API: Laravel y Sanctum, desplegada en Render
