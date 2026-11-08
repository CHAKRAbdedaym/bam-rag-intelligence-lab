"""Copie uniquement le modèle public dans le workspace, jamais les jetons HF."""
from pathlib import Path
import shutil
source=Path.home()/'.cache/huggingface/hub/models--intfloat--multilingual-e5-base'
target=Path('data/models/huggingface/hub/models--intfloat--multilingual-e5-base')
shutil.copytree(source,target,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.incomplete'))
print('Cache public E5 copié pour les conteneurs ; aucun fichier de compte copié.')
