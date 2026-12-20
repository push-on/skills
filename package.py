"""Build only the four reviewed skill folders."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
skills = root / 'skills'
downloads = root / 'docs' / 'downloads'
downloads.mkdir(parents=True, exist_ok=True)
names = ['video-edit-pipeline', 'siraj-video', 'hl-onerail-hyperframes', 'article-highlights']
allowed = {'.md', '.txt', '.js', '.py', '.json', '.woff2', '.html', '.yaml', '.svg'}

with ZipFile(downloads/'skills.zip', 'w', ZIP_DEFLATED) as bundle:
    for name in names:
        assert (skills/name/'SKILL.md').is_file()
        with ZipFile(downloads/(name+'.zip'), 'w', ZIP_DEFLATED) as archive:
            for file in sorted((skills/name).rglob('*')):
                path = file.relative_to(skills)
                if any(x.startswith('.') or x in ['__pycache__', 'node_modules'] for x in path.parts):
                    continue
                if file.is_symlink():
                    raise ValueError(path)
                if file.is_file():
                    if file.suffix not in allowed:
                        raise ValueError(path)
                    for output in (archive, bundle):
                        output.write(file, path.as_posix())
