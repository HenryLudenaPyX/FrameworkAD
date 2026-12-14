# middleware/collectors/__init__.py
# Este archivo se encarga de importar automáticamente todos los colectores en la carpeta `collectors` para que puedan ser registrados y utilizados en la aplicación.
# de esta manera cualquier integrante que agregue un nuevo colector en la carpeta `collectors` no tendrá que preocuparse por importarlo manualmente, 
# ya que este archivo se encargará de hacerlo automáticamente.
import importlib
import pkgutil
from pathlib import Path


def autodiscover_collectors() -> None:
    """Importa automáticamente todos los colectores en esta carpeta para registrarlos."""
    package_dir = Path(__file__).resolve().parent
    for module_info in pkgutil.iter_modules([str(package_dir)]):
        if module_info.name == "base" or module_info.name.startswith("_"):
            continue
        importlib.import_module(f"{__name__}.{module_info.name}")


autodiscover_collectors()