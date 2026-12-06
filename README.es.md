# CENTAURUS Open

[English](README.md) · [Habilidades](docs/SKILLS.md) · [Seguridad](SECURITY.md) · [Cambios](CHANGELOG.md)

CENTAURUS Open permite compartir instrucciones de habilidades entre asistentes de programación. Podés clasificar una tarea en español o inglés, consultar habilidades desde un cliente MCP y ejecutar flujos con dependencias en un modelo local de Ollama. Requiere Python 3.10 o posterior y usa su biblioteca estándar en tiempo de ejecución.

## Inicio rápido

Desde el código fuente:

```sh
python -m centaurus route "auditoría de seguridad"
python -m centaurus prompt "revisá el diseño de esta API" --provider codex
python -m centaurus workflow examples/review.json
python -m centaurus benchmark
```

Para instalar el comando `centaurus` en un entorno virtual:

```sh
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# En Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install .
centaurus audit
```

La instalación usa setuptools. Si ya está disponible y trabajás sin conexión, usá `python -m pip install --no-build-isolation --no-deps .` o instalá una rueda compilada con `--no-deps`.

## Claude Code, Codex y Gemini CLI

Reemplazá `RUTA_EJECUTABLE` por la ruta absoluta a `centaurus` en el entorno virtual. Ejecutá el comando para tu cliente:

| Cliente | Registro MCP | Carpeta de habilidades del proyecto |
| --- | --- | --- |
| Claude Code | `claude mcp add --transport stdio centaurus -- RUTA_EJECUTABLE mcp` | `.claude/skills` |
| Codex | `codex mcp add centaurus -- RUTA_EJECUTABLE mcp` | `.agents/skills` |
| Gemini CLI | `gemini mcp add centaurus RUTA_EJECUTABLE mcp` | `.gemini/skills` |

Usá comillas si la ruta tiene espacios. Pedile al cliente llamar a `route_task` con “auditoría de seguridad” y buscá `security-review` en la respuesta. El servidor ofrece `list_skills` y `route_task` por stdio. Cada cliente administra su autenticación y facturación.

Para usar habilidades nativas, ejecutá `centaurus export-skills ./habilidades-exportadas` y copiá las carpetas que elijas a la ubicación correspondiente. El destino de exportación debe ser nuevo.

## Ollama y flujos de trabajo

```sh
centaurus ollama "diseñá pruebas para importar un CSV" --model qwen2.5:0.5b
centaurus workflow examples/review.json --model qwen2.5:0.5b --max-calls 3
```

Usá un modelo instalado en tu servidor de confianza en `127.0.0.1:11434`. Con `--port` podés indicar otro puerto local. Ejecutá Ollama con `OLLAMA_NO_CLOUD=1`. CENTAURUS verifica la presencia de los pesos locales, envía texto, limita la salida y rechaza respuestas con llamadas a herramientas.

Cada paso declara `id`, `task` y, si corresponde, `needs`. El modo predeterminado devuelve los prompts en orden de dependencia. Con `--model` ejecuta cada paso, pasa resultados previos como datos JSON y se detiene ante el primer error. Reutiliza solicitudes idénticas dentro de una ejecución. Usá `--no-reuse` para obtener respuestas independientes. El presupuesto de llamadas debe alcanzar antes de deduplicar.

## Catálogo local de habilidades

Usá el formato JSON de [examples/skills.json](examples/skills.json) para agregar instrucciones propias:

```sh
centaurus --catalog examples/skills.json route "redondeo bancario"
```

El catálogo adicional se aplica al comando actual. Conserva los IDs incluidos y se mantiene fuera del servidor MCP y la exportación nativa.

## Memoria y pruebas

```sh
centaurus memory --db local/tareas.sqlite3 put demo preferencia "Resúmenes breves"
centaurus memory --db local/tareas.sqlite3 get demo preferencia
centaurus memory --db local/tareas.sqlite3 delete demo preferencia
python -W error::ResourceWarning -m unittest discover -s tests -v
```

Guardá la base SQLite, que usa texto plano, en una carpeta privada. La memoria requiere operaciones explícitas y separa entradas por espacio de nombres dentro de la base. El servidor MCP y los flujos quedan fuera de ese acceso.

Consultá [pruebas y estado de integración](docs/VERIFICATION.md), [procedencia y licencias](docs/PROVENANCE.md) y la [licencia MIT](LICENSE).
