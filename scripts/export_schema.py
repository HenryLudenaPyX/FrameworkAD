# scripts/export_schema.py
from pathlib import Path
from middleware.pipeline import MiddlewarePipeline

# Export from Pydantic models to JSON Schema: python -m scripts.export_schema
def main() -> None:
    output = Path("schemas/common_schema.v1.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    MiddlewarePipeline.export_json_schema(output_path=output)
    print(f"JSON Schema exportado correctamente en: {output}")

if __name__ == "__main__":
    main()