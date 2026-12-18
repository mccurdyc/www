#!/usr/bin/env python3
"""Create or update a Hugo photo post from a synced image directory."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

PHOTOS_ROOT = Path("/mnt/photos")
IMAGE_EXTENSIONS = (
    ".avif",
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
)


def run(cmd, **kwargs):
    """Run a subprocess and return its completed process."""
    return subprocess.run(cmd, check=True, text=True, **kwargs)


def _natural_sort_key(path):
    """Return a sort key that orders embedded numbers numerically."""
    basename = Path(path).stem
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", basename)
    ]


def list_images(dir_path):
    """Return sorted site-relative image paths from the local photo archive."""
    images = [
        path
        for path in (PHOTOS_ROOT / dir_path).iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    ]
    return [
        f"/images/{path.relative_to(PHOTOS_ROOT).as_posix()}"
        for path in sorted(images, key=_natural_sort_key)
    ]


def create_post(post_name):
    """Create the photo post via Hugo if it does not already exist."""
    post_path = Path(f"content/photos/{post_name}.md")
    if not post_path.exists():
        run([
            "hugo", "new", "content", "--kind", "photos",
            f"photos/{post_name}.md",
        ])
    return post_path


def update_frontmatter(post_path, last_image):
    """Set the featured image only when it is still the archetype placeholder."""
    content = post_path.read_text()
    if re.search(r'^image: "/images/"$', content, flags=re.MULTILINE):
        content = re.sub(
            r'^image: "/images/"$',
            f'image: "{last_image}"',
            content,
            flags=re.MULTILINE,
            count=1,
        )
        post_path.write_text(content)


def build_gallery(image_paths):
    """Build the Hugo gallery shortcode block."""
    lines = ["{{< gallery >}}"]
    for path in image_paths:
        lines.append(f'\t{{{{< figure src="{path}" >}}}}')
    lines.extend(["{{< /gallery >}}", "{{< load-photoswipe >}}"])
    return "\n".join(lines) + "\n"


def replace_or_append_gallery(post_path, gallery):
    """Replace an existing gallery block or append one to the post."""
    content = post_path.read_text()
    pattern = r'\n\{\{< gallery >\}\}.*?\{\{< load-photoswipe >\}\}\n?'
    new_content, count = re.subn(pattern, "\n" + gallery, content, flags=re.DOTALL)
    if count == 0:
        new_content = content.rstrip() + "\n\n" + gallery
    post_path.write_text(new_content)


def main():
    parser = argparse.ArgumentParser(
        description="Create or update a photo post from synced images.",
    )
    parser.add_argument(
        "dir",
        help="Photo directory under /mnt/photos (e.g., '2026/06-bonaire')",
    )
    args = parser.parse_args()

    dir_path = args.dir
    post_name = dir_path.replace("/", "-")

    image_paths = list_images(dir_path)
    if not image_paths:
        print(f"error: no images found for {dir_path}", file=sys.stderr)
        sys.exit(1)

    post_path = create_post(post_name)

    update_frontmatter(post_path, image_paths[-1])
    replace_or_append_gallery(post_path, build_gallery(image_paths))


if __name__ == "__main__":
    main()
