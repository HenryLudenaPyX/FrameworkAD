# Integración de nuevos componentes 

## Middleware — Guía para Integrar Nuevos Colectores

### Cómo agregar tu herramienta (4 pasos)

1. **Crea tu colector** en `middleware/collectors/<herramienta>.py` heredando de `BaseCollector` y decorado con `@CollectorRegistry.register`.
   - Define `name = "<herramienta>"`.
   - Implementa `extract(target, options)` (soporta `options={"mock": True}` para pruebas sin red).
   - Implementa `map_to_common(target, raw_data)` devolviendo un `dict` compatible con `schemas/common_schema.v1.json`.
2. **No necesitas registrar imports:** el paquete descubre tu archivo automáticamente.
3. **Agrega tus fixtures y tests** en `tests/fixtures/<herramienta>/` y `tests/unit/test_<herramienta>_collector.py`.
4. **Valida antes de hacer PR:**
   ```bash
   pytest -v
   ```
    - Si agregaste o modificaste campos en middleware/schemas/, ejecuta `python3 scripts/export_schema.py` antes del commit.

---

### Checklist final antes de publicar (`git push`)

1. **Exporta el JSON Schema actualizado:** `python3 scripts/export_schema.py` (verifica que `schemas/common_schema.v1.json` se incluya en el commit).
2. **Asegura el `.gitignore`:** incluye `.venv/`, `__pycache__/`, `.pytest_cache/` y archivos temporales de pruebas locales (como `run_live_lab.py` si tiene IPs de tu lab).
3. **Corre la suite completa:** `pytest -v` — todos los tests de NetExec y de contrato JSON Schema deben pasar en verde.
4. **Sube a `main` (o rama base `dev`)** y crea ramas separadas por integrante (`feat/collector-ldap-impacket`, `feat/collector-certipy-coercer`, `feat/collector-nmap`).

---

### Recomendaciones
#### Single Source of Truth
- NUNCA modificar el archivo .json del esquema a mano. Los únicos modelos en `middleware/schemas/` son la fuente de la verdad, el JSON solo es el resultado
#### Modificación `entities.py`
- En caso de modificar el script `entities.py` verificar que todo se ejecute correctamente usando `pytest tests/unit/test_json_schema_contract.py`

---

### Recomendaciones de Entorno
#### Puerto 445 en Windows cerrado
- Si al hacer un escaneo a un cliente (ej. Windows 11) no responde es posible que el Firewall bloquee el puerto 445, para desbloquearlo, usar el siguiente comando en una consola PowerShell con privilegios de Administrador.

``` PowerShell
Enable-NetFirewallRule -DisplayGroup "File and Printer Sharing"
```

---

### Resumen

| Comando | Descripción |
| --------|-------------|
| `python3 scripts/export_schema.py` | Crea `schemas/common_schema.v1.json` con todas sus reglas estrictas (HostEntity, UserEntity, ServiceEntity, CertTemplateEntity, StructuralRelation, additionalProperties: false, tipos, rangos de puertos, etc.) |
| `pytest /tests/unit/<nombre_test>` | Ejecutar algún test unitario para comprobar que la herramienta funciona previo a ejecutarla en un entorno Ejemplo: `pytest /test/unit/test_json_schema_contract.py`| 
| `python3 run_live_lab.py` | Ejecutar la herramienta |

---

### Temporal
#### Ejecución de la herramienta
- Crear un script llamado `test_live_lab.py` en la RAÍZ del proyecto con el siguiente contenido:

``` python
from middleware.pipeline import MiddlewarePipeline
import middleware.collectors.netexec

pipeline = MiddlewarePipeline()

payload = pipeline.run_collector(
    collector_name="netexec",
    target="<dominio del entorno AD>", # Ejemplo: 192.168.0.0/24
)

print(payload.model_dump_json(indent=2))
```

- Luego ejecutar `python3 run_live_lab.py` en la raíz del proyecto igualmente para ejecutar la herramienta (todavía no hay Orquestador por eso el método manual y temporal)