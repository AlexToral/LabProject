# Módulo de IA (etapa opcional)

Esta carpeta está reservada para la etapa 5 del roadmap: segmentación experimental de la vena subclavia con U-Net (PyTorch).

**La etapa es opcional y está condicionada a datos.** No debe comenzar hasta que exista un conjunto de imágenes suficiente, anonimizado, calibrado, anotado por especialistas y con autorización documentada para su uso (ver issue E5-01).

- `notebooks/` — exploración y experimentos.
- `src/` — código reproducible de preprocesamiento, entrenamiento y evaluación.

Las imágenes, máscaras y pesos de modelos no se guardan en Git.

## Descargar el dataset desde Cloudflare R2

El dataset vive en un bucket privado de Cloudflare R2. Para descargarlo a `data/` (carpeta ignorada por Git):

1. En Cloudflare → R2 → *Manage API tokens*, crear un token con permiso **Object Read only** limitado al bucket del dataset.
2. Completar en `.env` las variables `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` y, si aplica, `R2_PREFIX` (ver `.env.example`).
3. Instalar dependencias y ejecutar:

   ```bash
   pip install -r ml/requirements.txt
   python ml/src/download_dataset.py --dry-run   # ver qué se descargaría
   python ml/src/download_dataset.py
   ```

Volver a ejecutar el script solo descarga los objetos nuevos o modificados. Al terminar, `data/MANIFEST.csv` lista cada archivo con su tamaño y ETag, para saber qué versión del dataset se usó en cada experimento.

Pruebas: `python -m pytest ml/tests`.
