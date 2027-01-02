# DatuGune — CLAUDE.md

> Contexto del proyecto para agentes de IA (Claude Code y Proyecto de Claude).
> Es la **fuente de verdad** del alcance, la arquitectura y las convenciones.
> Este archivo es **público** (repo de GitHub): no añadir rutas locales, datos personales ni información interna.

## 1. Qué es

**DatuGune** — *datu sozioekonomikoak, toki bakarrean*.
Aplicación web que reúne en un solo sitio datos socioeconómicos oficiales de **Eurostat** e **INE** y los ofrece de forma sencilla:
- gráficos y tablas para las consultas habituales;
- un **chatbot RAG Text-to-SQL** para preguntas en lenguaje natural.

**Público:** estudiantes de Económicas y Empresariales (en el futuro, cualquier ciudadano).
**Valor:** menos pasos hasta el dato, nombres comprensibles en lugar de códigos técnicos (p. ej. `prc_hicp_manr`), un único punto de acceso para UE27, España y comunidades autónomas, y preguntas libres sin un endpoint por caso.

**Contexto:** proyecto del ciclo superior de DAW. **Nada de sobreingeniería.**
**Hito:** MVP («MVPa prest»).

## 2. Casos de uso (MVP)

Reglas de negocio (NA-01…NA-14): [docs/negozio-arauak.md](docs/negozio-arauak.md). Casos de uso (EK-01…EK-20): [docs/erabilera-kasuak.md](docs/erabilera-kasuak.md).

**Estudiante (app2):**
- Iniciar y cerrar sesión (solo estudiantes activos; no hay registro).
- Panel de inicio con cuatro tarjetas: tasa de paro, inflación anual, paro juvenil y precio de la vivienda (variación anual), con el último dato de Euskadi, España y la UE.
- Explorador: indicador + zonas + periodo → gráfico y tabla, con descarga de la tabla en CSV.
- Comparar zonas (p. ej. inflación de Euskadi frente a España y la media de la UE).
- Comparar dos indicadores en un mismo gráfico con **dos ejes verticales**, cada uno con su propia selección de zonas (cualquier combinación de indicadores y zonas; la única condición es la misma frecuencia).
- Ficha de zona (vista propia del menú): último valor de cada indicador de la zona, agrupado por concepto (el total primero y las variantes de edad o sexo sangradas debajo), con su periodo, unidad y fuente.
- Transformaciones: variación interanual (%), variación respecto al periodo anterior, base 100 (solo en indicadores de nivel: BPG, población e índices; no en tasas) e inflación acumulada desde el inicio del periodo (solo en índices). Cada indicador del gráfico tiene su propia transformación, elegida entre las permitidas para él.
- Chat con el chatbot.
- Catálogo de indicadores (fuente y última actualización).
- Página «Datuei buruz»: texto fijo, sin API, que explica las dudas habituales sobre los datos (KPI y KPIH, BJA y paro de Eurostat, qué es «kalkulatua»). No hay avisos por combinación de indicadores en el gráfico.

**Estudiante (app móvil, Android):** las mismas funciones que app2, incluido el explorador con gráfico y tabla. La sesión se mantiene al volver a abrir la app. Sin conexión: avisa, desactiva las consultas nuevas y muestra la última consulta del explorador (filtros, datos y fecha) y el historial del chat, guardados en el dispositivo. Al cerrar sesión se borra el token, pero no los datos guardados; los datos se guardan con el id del usuario y, si inicia sesión otro estudiante, se borran los del anterior.

**Administrador (app1):**
- Gestionar usuarios (estudiantes), el catálogo de indicadores y las zonas. Solo el administrador da de alta a los estudiantes. Los estudiantes se desactivan con `is_active` (Django y DRF rechazan el acceso de un usuario inactivo); borrarlos es algo excepcional y borra también sus consultas del chat. El administrador cambia las contraseñas; el estudiante no puede cambiarla ni recuperarla.
- **Panel de control** propio (`/kontrol-panela/`, solo `is_staff`, enlazado con el admin en los dos sentidos): estado de la última importación, botones de actualización incremental («Eguneratu orain», desactivado si `Balioa` está vacía) y de carga completa («Kargatu datu guztiak», con confirmación y un texto que explica que añade y actualiza, pero no borra) y últimas consultas del chat, con el SQL generado.
- **Chat de prueba** en el Panel de control: el administrador hace preguntas al chatbot y ve, además de la respuesta, el SQL generado, el resultado y el tiempo de respuesta. Usa el mismo servicio RAG que la API, sin pasar por app2, y se registra en `TxatKontsulta`.
- Historial de importaciones.

## 3. Arquitectura

Dos aplicaciones en **Docker Compose**:

- **app1 — Django** (monolítica, MVC/MVT): modelos, capa de servicios, admin de Django, Panel de control propio, REST API (DRF), importación de datos y RAG. Servida con **Apache + mod_wsgi**.
- **app2 — React** (web, responsive): frontend de los estudiantes. **No accede a la base de datos**: solo usa la REST API de app1. Servida por **Apache**, que entrega la versión compilada de React y pasa `/api/` a app1 con `mod_proxy`.
- **MySQL**.
- **Tarea programada** (cron del servidor, mensual) que ejecuta el comando `eguneratu_datuak` en modo incremental dentro de app1. En desarrollo no se programa.
- **Servicios externos:** Eurostat API (JSON-stat, sin clave), INE API (JSON, sin clave) y Groq (LLM).

**Seguridad de la separación:** el estudiante solo llega a app2 y, a través de ella, a `/api/`. El admin y el Panel de control de app1 **no se publican hacia fuera**: se restringen en la configuración de Apache (solo desde el servidor). Desde fuera solo existen los endpoints de la API, protegidos con token y rol.

**Producción:** app1 y app2 pueden ir en servidores distintos. El Apache de app2 sigue pasando `/api/` a app1, por HTTPS, y app1 solo acepta peticiones del servidor de app2. El navegador y la app móvil solo conocen la URL de app2.

**Escalabilidad:** como la API funciona con tokens, cualquier cliente (web o móvil) puede consumirla sin cambiar app1.

**App móvil (React Native + Expo):** otro cliente de la misma REST API, a través de la misma URL pública de `/api/`. No cambia app1. Guarda en el dispositivo la última consulta del explorador y el historial del chat para usarlos sin conexión (AsyncStorage y SQLite) y el token en almacenamiento seguro (SecureStore). Sigue la misma estructura que app2 (vista, hooks y módulo de API, con los mismos nombres); el código se copia y se adapta, no se comparte (sin monorepo).

**Variante de despliegue:** existe una variante con app1 en una red local detrás de un firewall. Se documenta aparte y no condiciona esta arquitectura.

**Transformaciones en la API:** cuando se pide una transformación, la API usa los periodos anteriores al rango que necesite (p. ej. para la variación interanual); app2 solo pide el rango que muestra.

**Endpoints de la API** (`/api/`): `POST saioa-hasi/` (devuelve el token), `GET katalogoa/`, `GET lurraldeak/`, `GET lurraldeak/<kodea>/fitxa/`, `GET hasiera/` (tarjetas de inicio) y `GET balioak/`, con `adierazlea`, `lurraldeak` (de 1 a 8), `hasiera_aldia`, `amaiera_aldia` y `eraldaketa` (`urte_artekoa`, `aurrekoarekiko`, `oinarria100` o `metatua`), y `POST txat/`, con `galdera` (devuelve `erantzuna`; 429 si se supera el límite diario). Todos piden el token de un usuario activo, también válido para el administrador, salvo `saioa-hasi/` y `osasuna/`. La última actualización de un indicador es la fecha de la última importación correcta de su fuente.

**Carpetas de app1:** una sola app de Django (`datuak`), con la estructura de [docs/arkitektura.md](docs/arkitektura.md); cada carpeta se crea cuando hace falta.

### Patrones (los justificados, ninguno más)

- **MVC/MVT** de Django.
- **Capa de servicios:** la lógica no va en las vistas ni en el admin; ambos llaman a los mismos servicios.
- **Interfaz (contrato) + adaptadores por fuente:** interfaz `DatuIturria`, con los adaptadores `EurostatIturria` e `IneIturria`. Cada adaptador convierte su formato a un formato común.
- **Inyección de dependencias sencilla:** el servicio de importación recibe la fuente como parámetro, así que se puede probar sin red con una fuente falsa.
- **Reutilizar lo que trae el framework** («no reinventar la rueda»): usuarios, autenticación, tokens, admin, validación y protección contra XSS y SQLi vienen de Django y DRF; el tiempo de desarrollo va a la lógica de negocio y al diseño.
- **Descartados a propósito:** Repository, Unit of Work, factorías y singletons. Django ya trae el ORM y `transaction.atomic`.

## 4. Datos

### Indicadores (MVP)

| Indicador | Fuente | Nivel | Frecuencia |
|---|---|---|---|
| BPG (PIB) | Eurostat | país (UE27) y región NUTS2 | anual |
| Población | Eurostat | país y región | anual |
| Tasa de paro | Eurostat | país (UE27) y región | anual |
| Paro juvenil (<25) | Eurostat | país (UE27) y región | anual |
| Deuda pública (% del BPG) | Eurostat | país (UE27) | anual |
| Inflación IPCA (KPIH) | Eurostat | país (UE27) | mensual |
| Inflación IPC (KPI) | INE | España y regiones (CCAA) | mensual |
| Tasa de paro EPA (BJA) | INE | España y regiones (CCAA) | trimestral |
| Precio de la vivienda (índice) | INE | España y regiones (CCAA) | trimestral |
| Precio de la vivienda (índice) | Eurostat | país (UE27, sin datos de Grecia) | trimestral |

- **Calculados:** **BPG por habitante** = BPG / población, y **tasa de paro EPA anual** = media de los cuatro trimestres, solo con años completos. Se calculan y guardan en app1 al final de la transacción de su fuente, a partir de `Balioa`, y se etiquetan como «kalkulatua».
- **Regiones:** solo las de España. Las NUTS2 de Eurostat coinciden con las CCAA.
- **Periodo:** carga inicial de 20 años. Los códigos de los datasets y sus filtros están en el catálogo inicial (fixture `hasierako_katalogoa`), que se carga con `loaddata`; después se editan en el admin.
- **Inflación:** del IPC y del IPCA se guarda **solo el índice**. Las tasas (mensual, anual y acumulada) se calculan en app1 al consultar. Acumulada = índice final / índice inicial − 1.
- **Filtros (MVP):** apuntan a los totales, sin desglose por edad ni sexo, salvo que el propio indicador lo defina (p. ej. paro juvenil).

### Modelo

Diagrama E-R, entidades y relaciones: [docs/datu-eredua.md](docs/datu-eredua.md).

- `Kontzeptua`, `Adierazlea`, `Lurraldea` y `Balioa`: las tablas principales. `Kontzeptua` agrupa los indicadores que miden lo mismo (p. ej. la tasa de paro de Eurostat, el paro juvenil y la EPA trimestral y anual); solo agrupa, no limita las comparaciones.
- El periodo (`aldia`) es texto: `2026` (anual), `2026-Q4` (trimestral) o `2026-11` (mensual). La frecuencia está en `Adierazlea`; no hay columna de fecha.
- `Adierazlea` guarda la fuente (FK a `Iturria`), el código del dataset, la unidad, la frecuencia y **los filtros que definen la serie** (dimensiones de Eurostat o, en el INE, el Id del valor de cada variable, p. ej. `{"Sexo": 454}`) en un **campo JSON**: "un indicador nuevo = una fila nueva".
- `Adierazlea.adina` y `Adierazlea.sexua`: población de la serie (Guztira por defecto). Cada combinación es un indicador. Son etiquetas propias, iguales para todas las fuentes; los códigos de cada fuente siguen en el JSON.
- Indicadores calculados: `Adierazlea.kalkulua` (nulo si se descarga; si no, el nombre de la función) y la tabla `AdierazleJatorria` (`kalkulatua_id`, `jatorria_id`), que enlaza cada calculado con sus orígenes. La importación tiene dos fases: 1) descarga de las fuentes; 2) cálculo y guardado de los calculados, con una función por cálculo que recibe sus orígenes por código. Un calculado solo sale de indicadores descargados.
- `Adierazlea.mota`: tipo de indicador, que decide qué transformaciones admite. `maila` (BPG, población, BPG por habitante): interanual, respecto al periodo anterior y base 100. `indizea` (KPI, KPIH, precio de la vivienda): las de `maila`, más la acumulada. `tasa` (paro, deuda en % del BPG): interanual y respecto al periodo anterior, en puntos; sin base 100. La API valida la combinación y responde 400 si no está permitida; app2 solo ofrece las permitidas.
- `Iturria`: las fuentes (Eurostat, INE) con su enlace, su licencia y el texto con el que se citan; el catálogo y los créditos las muestran desde aquí.
- `Inportazioa`: historial de importaciones (fecha, fuente, modo —incremental o completo—, estado, número de filas).
- `TxatKontsulta`: registro del chat (usuario, fecha, pregunta, SQL generado, resultado, tiempo de respuesta). La fecha ordena las últimas consultas en el Panel de control.
- `Ezarpenak`: ajustes de app1 que cambia el administrador en el admin. Una sola fila, con una columna por ajuste (`txat_eguneko_muga`).
- **Usuarios:** se usan el usuario de Django (`auth_user`) y el token de DRF, sin modelo propio. En el diseño se llaman `Erabiltzailea` y `Token`, y la FK es `erabiltzailea_id` (en el token de DRF, `user_id`). Campos usados: `username` (el email del estudiante; no hay campo email aparte), `password` (hash), `is_staff` (administrador, app1; el resto, estudiantes) e `is_active` (desactivar). El administrador es la cuenta de superusuario (`is_staff` + `is_superuser`). En el MVP no hace falta una gestión de roles propia.
- **Tokens:** se crean en el primer inicio de sesión (`obtain_auth_token`) y se reutilizan; no caducan. Sin logout en el servidor: al cerrar sesión, el cliente borra el token. Cuando el administrador cambia una contraseña, se borra el token del estudiante.
- Vista SQL **`rag_datuak`**: plana, la única que ve el chatbot; se crea en una migración. Columnas: `adierazlea`, `unitatea`, `maiztasuna`, `lurraldea`, `lurralde_mota`, `aldia`, `balioa`, `urte_arteko_aldaketa_pct` (variación interanual calculada por la vista, buscando el mismo periodo del año anterior; nula en tasas y si falta ese dato) e `iturria`.
  - **Indicadores:** BPG, Biztanleria, BPG biztanleko, Langabezia-tasa, Gazteen langabezia-tasa, KPI indizea, Inflazio-tasa (KPI) e Inflazio-tasa (KPIH).
  - **Tasas de inflación:** derivadas del índice. Con `aldia` anual, la tasa de diciembre; con `aldia` mensual, la interanual de ese mes.
  - **Langabezia-tasa:** un solo nombre; el periodo decide la fuente (anual, Eurostat; trimestral, BJA del INE).

### Importación

- Se descargan los datos **filtrados por zona y periodo**, nunca datasets enteros.
- Comando `eguneratu_datuak`, en dos modos:
  - **Incremental** (cron mensual o botón «Eguneratu orain»): vuelve a descargar el año actual y los tres anteriores, solo de los indicadores que ya tienen valores. Los que no tienen se saltan con un aviso, así que los primeros valores de un indicador llegan siempre por una carga completa.
  - **Carga completa** (manual, desde el Panel de control o con `--osoa`): 20 años. Añade y actualiza, no borra. Necesaria tras la instalación, al añadir un indicador o una zona y al cambiar el dataset o los filtros de un indicador.
- **Cada importación va en una transacción por fuente (si una falla, las demás se guardan) y es idempotente**: restricción única (indicador + zona + periodo) y upsert (`INSERT … ON DUPLICATE KEY UPDATE` en MySQL). **Nunca se vacía `Balioa`**.
- Cada importación se registra en `Inportazioa`.
- **Tarea con más riesgo:** el adaptador de Eurostat (aplanar JSON-stat).

## 5. RAG Text-to-SQL

- **Stack:** Django + SQLAlchemy (`create_engine` desde una URL de entorno) + LlamaIndex (`SQLDatabase`, `NLSQLTableQueryEngine`) + Groq (`openai/gpt-oss-120b`) + `MockEmbedding(embed_dim=1)`.
- **Sin** bases vectoriales, embeddings reales ni LLMs locales (Ollama).
- La respuesta se basa solo en el resultado del SQL, y siempre en el idioma de la interfaz (euskera en el MVP).

### Configuración del LLM (medida en pruebas)

- `reasoning_effort="low"`.
- **Lo que se puede decidir con código no se le explica al modelo:** antes de la llamada, Python sustituye en la pregunta (euskera, castellano e inglés) los meses, las zonas, los indicadores y el tipo de zona por los valores exactos de la vista, y decide si toca KPI o KPIH, la frecuencia y el año (`rag_galdera.py`). «La media de la UE» es la zona `EB27`, no un `AVG`. Lo que Python no reconoce (p. ej. una errata) se deja tal cual: no hay corrector.
- **Prompt propio** que pide solo el SQL. El prompt por defecto de LlamaIndex hace que el modelo invente un resultado y una respuesta, y eso gasta tokens.
- **`EZ_DAGO` solo cuando hace falta:** si Python reconoce el indicador, el prompt no ofrece esa salida, porque el modelo la usaba de más. Sexo, deuda, vivienda e inflación acumulada fuera de España los responde Python, sin llamar a Groq.
- **Python revisa el SQL antes de ejecutarlo** (una sola consulta, nombres, años y frecuencia, y que no divida tasas de inflación). Si la revisión o MySQL fallan, se le pide al modelo una corrección, una sola vez.
- **Fórmulas fijas, calculadas en la vista** (variación interanual, tasa de inflación): el modelo lee el valor, no lo calcula. El único cálculo que hace es el cambio entre dos fechas (p. ej. la inflación acumulada, a partir del índice). Con años sueltos, la acumulada va de enero del primero a diciembre del último.
- **Ejemplos de SQL en el contexto**, pocos, para los tipos de pregunta en los que el modelo falla (inflación acumulada, comparaciones, rankings, crecimiento, series). Usan zonas y fechas distintas de las preguntas de prueba.
- **Nombres sin ambigüedad:** un solo nombre por concepto en la vista; lo que distingue el dato anual del mensual es el formato de `aldia`.
- **El contexto se pasa con `context_query_kwargs`.** `NLSQLTableQueryEngine` no tiene parámetro `context_str`: si se pasa, lo ignora sin dar error.
- **Sin `LIMIT` de filas:** ahorra poco y corta la serie sin avisar. Las series traen `aldia` y `ORDER BY aldia`.
- **La respuesta la escribe siempre Python**, sin segunda llamada al LLM (al resumir, el modelo daba mínimos falsos), con el periodo en el idioma de la interfaz (p. ej. «2024ko urria») y la fuente. Hasta 12 filas, o si son todas del mismo periodo, se escriben todas; en series más largas, el primer valor, el último, el mínimo y el máximo, y se remite al Explorador; con más de 300 filas, solo se remite al Explorador.
- Si el indicador no está en la vista, remite al catálogo de indicadores de DatuGune, nunca a herramientas externas.

### Seguridad

1. `include_tables=["rag_datuak"]`: lista blanca **programática**, no por prompt.
2. **Usuario de base de datos de solo lectura** (`SELECT` y `SHOW VIEW` solo sobre la vista) con su propia URL de conexión (`RAG_DB_URL`). Se crea a mano, una vez por instalación (README).
3. Los errores **no** se devuelven al cliente (para no filtrar el esquema); se registran en el servidor. No devolver `str(e)`.
4. Longitud máxima de la pregunta (300 caracteres) y límite de preguntas por estudiante y día (5 por defecto, editable en `Ezarpenak`): throttling de DRF que cuenta las de hoy en `TxatKontsulta`. El administrador no tiene límite.
5. El SQL **no** se muestra al estudiante: se guarda en `TxatKontsulta` y se ve en el Panel de control (últimas consultas y chat de prueba).

### Cuota de Groq

- **Plan gratuito:** 100 peticiones al día, 200K tokens al día y 8K por minuto (medido el 30/12/2026; Groq los cambia, y los vigentes están en su consola). Manda el límite de peticiones: una por pregunta, o dos si hay que corregir el SQL.
- Las preguntas del chat de prueba del Panel de control cuentan en la misma cuota.
- La vista `rag_datuak` incluye pocos indicadores para que el prompt sea corto. Los gráficos pueden tener más. Si preguntan por un indicador que no está en la vista, el chatbot remite al menú de indicadores.
- **Desarrollo:** modo simulado del LLM (`RAG_MODO=mock`, con una subclase de `MockLLM` que devuelve un SQL fijo). **Las pruebas automáticas y los agentes de IA nunca llaman a Groq.** Las pruebas reales las hace el autor, a mano.

## 6. Tecnologías

- **Backend:** Python, Django y Django REST Framework (TokenAuthentication, `permission_classes`, throttling). `requests` para las APIs externas.
- **RAG:** LlamaIndex, Groq y SQLAlchemy.
- **Frontend:**
  - React (web, responsive), React-Bootstrap, `fetch` y promesas.
  - Chart.js con `react-chartjs-2` (incluidos los gráficos de dos ejes).
  - `react-i18next`: el MVP solo en euskera, pero todos los textos de la interfaz con `t()` desde el principio.
  - Rutas con `react-router` 7 (modo declarativo). Sin sesión, solo se ve la página de inicio de sesión.
  - Las llamadas a la API van en un **módulo separado** de los componentes (`api/`): `client.js` es el único sitio con `fetch`, añade el token y convierte los fallos en `ApiErrorea`, con el código HTTP.
  - **Token en `sessionStorage`:** la sesión se mantiene al recargar y se borra al cerrar la pestaña (los tokens no caducan). Si la API responde 401, el cliente borra el token y vuelve al inicio de sesión.
  - Tests del módulo de API con Vitest, sin red (`npm test`).
  - Las **transformaciones** (variación interanual, variación respecto al periodo anterior, base 100 e inflación acumulada) se calculan en **app1** y la API las devuelve ya hechas. app2 solo pide, recibe y muestra los datos: no transforma los datos, solo reorganiza la lista plana que devuelve la API en una estructura indexada por indicador, zona y periodo, para el gráfico y la tabla. Así la lógica no se duplica en la app móvil.
- **Base de datos:** MySQL.
- **Despliegue:** Docker Compose, Apache + mod_wsgi (app1), Apache + `mod_proxy` (app2). HTTPS con certificado autofirmado (`mod_ssl`): opcional en el Apache de app2; en producción, también en app1 para el tramo app2 → app1.
- **Móvil:** React Native con Expo (Android): AsyncStorage, expo-sqlite y expo-secure-store. La forma de probarla está pendiente.
- **Calidad:** GitHub Actions, con dos workflows: `tests.yml` (tests en cada push a `develop` y `main` y en cada pull request; los push a las ramas de issue no lo lanzan) y `sonar.yml` (SonarCloud: análisis, cobertura y Quality Gate, en las PR hacia `main` y en cada push a `main`, que solo ocurren al cerrar un hito: app1, app2 web y app móvil; también bajo demanda con `workflow_dispatch`, solo sobre `main`, porque el plan Free no analiza otras ramas). La Gate espera al resultado (`sonar.qualitygate.wait=true`) y `main` está protegida: si la Gate falla, no se puede hacer el merge. El análisis automático de SonarCloud está desactivado. Los secretos (`SONAR_TOKEN`) van en GitHub Secrets. Plan Free: se usa la Quality Gate «Sonar way»; para la cobertura se excluyen migraciones, settings, admin y vistas JSX. Tests con `TestCase` de Django y `factory_boy` (con Faker), solo en `requirements-dev.txt`.
- **Metodología:** Git, GitHub, GitHub Projects (Kanban), GitHub Actions y diagrama de Gantt.

## 7. Diseño de interfaces

- **app1, admin:** el estilo de Django, sin cambios.
- **app1, Panel de control:** estilo propio, minimalista y distinto del admin: tarjetas blancas sobre gris claro y acento azul, con HTML y CSS propios, sin framework. Importaciones y chat de prueba lado a lado, y las últimas consultas debajo; en pantalla estrecha, una columna.
  - **Modo claro y oscuro:** la primera vez sigue al navegador o al sistema; un botón cambia entre automático, claro y oscuro, y la elección se guarda en `localStorage`. Se reutiliza `admin/js/theme.js` de Django, así que vale a la vez para el admin y el panel. Es un archivo interno del admin: revisarlo al subir de versión de Django.
  - Las importaciones se ejecutan en la misma petición (tardan segundos), sin cola de tareas.
- **app2:** aspecto moderno y profesional, sin recargar. **Guía de estilo** sencilla: colores, tipografía y logo.
- **Componentes React-Bootstrap previstos:** barra de navegación responsive, tarjetas para los indicadores clave y desplegables para elegir zonas. El resto, según haga falta.
- **Explorador:** arriba, una tarjeta (Card) por indicador, con concepto, variante, transformación y su selección de zonas. La segunda aparece con el botón «+ Bigarren adierazlea» y solo ofrece indicadores de la misma frecuencia, sin el que ya está elegido en la primera. Una tercera tarjeta reúne los ajustes del gráfico (periodo, tipo de gráfico, un eje o dos). Debajo, los indicadores clave, el gráfico y la tabla. Responsive: tres tarjetas por fila, luego dos y, en pantalla estrecha, una.
- **Diagramas de maquetación por bloques** (ancho y móvil) y **HTML semántico**.
- **Documentación final:** sección de diseño (guía de estilo, componentes, maquetación) y créditos/licencias (logo propio, iconos y fuentes libres, citar Eurostat e INE).

## 8. Fuera del MVP

- Rol de profesor.
- Interfaz en varios idiomas (eu/es/en).
- Más indicadores en el chat.
- Diferencia de inflación entre dos territorios: antes hay que analizar cómo encaja en el Explorador, donde cada línea es un solo territorio.
- Integración con otros sistemas a través de la API.
- Alertas y otras exportaciones de datos (en el MVP solo el CSV del Explorador).

**Descartados:** Laravel, Nginx/Gunicorn, Figma, patrones de más.

## 9. Convenciones

- **Idiomas:**
  - Nombres de código en **euskera** (con sufijos técnicos en inglés, como `IturriaService`), comentarios en euskera.
  - Commits, PRs, issues y `docs/` en euskera.
  - Este archivo y los prompts a los agentes, en **castellano**.
- **Prioridad:** la simplicidad que se pueda explicar está por encima del "purismo"; buenas prácticas (SRP, DI, DRY) sin abstracciones sin un beneficio claro.
- **Git:** el desarrollo va en `develop`. Una rama y una PR por issue hacia `develop` (*Squash and merge*; el issue se cierra a mano y la rama se borra). Si un issue sigue en otro PC, commit de trabajo en su rama + push; el squash lo quita del historial de `develop`. Al cerrar un hito, PR `develop` → `main` (*Create a merge commit*, nunca squash), que lanza SonarCloud. El autor hace los commits y los merges.
- **Sin atribución a IA** en commits ni PRs (nada de `Co-Authored-By` ni pies del tipo "Generated with…").
- **Git y GitHub con visto bueno:** los agentes pueden ayudar con la gestión de git y GitHub (commits, push, PRs, issues), pero antes de ejecutar cualquier operación proponen lo que van a hacer (comandos, mensaje de commit en euskera, título y descripción de la PR) y esperan el visto bueno explícito del autor.
- **Cambios en este archivo:** si `CLAUDE.md` tiene cambios sin commitear, se incluyen en el commit del issue en curso, junto al resto de cambios de la rama. No se mencionan en el mensaje de commit, en los tags, ni en el título o la descripción de la PR: el autor ya los ha aprobado durante el trabajo.

## 10. Reglas para agentes de IA

1. **No leer, listar ni mostrar ficheros de secretos** (`.env`, `tokena.env`, `entorno.env`, `credentials.json`). Las variables se consumen con `os.getenv` / `python-dotenv`.
2. **No llamar a Groq.** Usar siempre el modo simulado del LLM.
3. **Antes de escribir código**, valorar el prompt recibido: qué detalles faltan, contradicciones o riesgos. Esperar el visto bueno si hay dudas.
4. **Una sesión por issue.** No adelantar trabajo de otros issues.
5. **No añadir dependencias ni patrones** fuera de lo descrito aquí sin preguntar (sobre todo: nada de bases vectoriales, Ollama ni embeddings reales).
6. **Este archivo es público:** al modificarlo, nada de rutas locales, datos personales ni información interna.
7. **Cada decisión vive solo en su sección:** si algo cambia, se reescribe esa sección. No hay registro de cambios aparte.
8. **Git y GitHub solo con visto bueno** y sin atribución a IA (ver sección 9).
9. **En el modelo de datos, no omitir las entidades del framework** que intervienen en un caso de uso (usuario, token): se documentan con los campos que usa el proyecto.
