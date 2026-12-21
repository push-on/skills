"""Build the public ZIPs, including the complete editing workflow."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
skills = root / 'skills'
downloads = root / 'docs' / 'downloads'
downloads.mkdir(parents=True, exist_ok=True)
workflow = ['edit-video', 'edit-rough-cut', 'edit-color-grade', 'edit-storyboard',
            'edit-broll', 'edit-motion-graphics', 'edit-sound']
names = workflow + ['siraj-video', 'hl-onerail-hyperframes', 'article-highlights']
allowed = {'.md', '.txt', '.js', '.py', '.json', '.woff2', '.html', '.yaml', '.svg', '.css'}

def package(label, folders):
    with ZipFile(downloads/(label+'.zip'), 'w', ZIP_DEFLATED) as archive:
        for name in folders:
            assert (skills/name/'SKILL.md').is_file()
            for file in sorted((skills/name).rglob('*')):
                path = file.relative_to(skills)
                if any(x.startswith('.') or x in ['__pycache__', 'node_modules'] for x in path.parts):
                    continue
                if file.is_symlink():
                    raise ValueError(path)
                if file.is_file():
                    if file.suffix not in allowed:
                        raise ValueError(path)
                    archive.write(file, path.as_posix())

package('skills', names)
package('edit-video', workflow)
package('edit-video-only', ['edit-video'])
for name in names[1:]:
    package(name, [name])
