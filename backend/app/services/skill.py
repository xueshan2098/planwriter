import re
import yaml
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.skill import Skill
from app.core.config import settings

# Claude Code SKILL.md frontmatter pattern: starts with ---, ends with ---
_FRONTMATTER_RE = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.DOTALL)

# GitHub URL patterns
_GITHUB_RE = re.compile(r'^https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?(?:/tree/([^/]+)/(.+))?/?$')


def _parse_claude_skill_md(filepath: Path) -> dict:
    """Parse a Claude Code SKILL.md file, returning (meta, prompt_content)."""
    text = filepath.read_text(encoding="utf-8")
    m = _FRONTMATTER_RE.match(text)
    if not m:
        raise ValueError(f"{filepath.name} 缺少 YAML frontmatter（--- 包裹的元数据）")
    meta = yaml.safe_load(m.group(1)) or {}
    # Extract allowed-tools as tools_config
    tools = [t for t in (meta.get("allowed-tools") or []) if isinstance(t, str)]
    prompt = text[m.end():].strip()
    return {
        "name": meta.get("name", ""),
        "version": "1.0.0",
        "description": meta.get("description", ""),
        "author": meta.get("author", ""),
        "tools": tools,
        "config_schema": {},
        "prompt": prompt,
    }


def _is_url(path: str) -> bool:
    return path.startswith("http://") or path.startswith("https://")


def _clone_and_resolve(url: str) -> tuple[Path, Path]:
    """
    Clone a remote Git repo into a temp directory. Returns (temp_dir, pkg_root).
    Caller is responsible for cleaning up temp_dir.
    """
    m = _GITHUB_RE.match(url.rstrip("/"))
    if m:
        owner, repo, branch, subdir = m.groups()
        clone_url = f"https://github.com/{owner}/{repo}.git"
    else:
        # Generic Git URL — use as-is
        clone_url = url
        branch = None
        subdir = None

    tmp = Path(tempfile.mkdtemp(prefix="skill_"))

    cmd = ["git", "clone", "--depth", "1"]
    if branch:
        cmd += ["-b", branch]
    cmd += [clone_url, str(tmp)]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise ValueError(f"Git clone 失败: {result.stderr.strip()}")

    pkg_root = tmp / subdir if subdir else tmp
    if not pkg_root.exists():
        shutil.rmtree(tmp, ignore_errors=True)
        raise ValueError(f"Skill 子目录不存在: {subdir}")

    return tmp, pkg_root


class SkillService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_installed(self) -> list[Skill]:
        result = await self.db.execute(select(Skill))
        return list(result.scalars().all())

    async def install(self, package_path: str) -> Skill:
        tmp_dir = None
        try:
            # ── Remote URL: clone to temp ──
            if _is_url(package_path):
                tmp_dir, pkg = _clone_and_resolve(package_path)
            else:
                pkg = Path(package_path)
                if not pkg.exists():
                    raise ValueError("Skill 包不存在")

            # ── Parse metadata ──
            meta_file = pkg / "skill.yaml"
            if meta_file.exists():
                with open(meta_file, encoding="utf-8") as f:
                    meta = yaml.safe_load(f)
                prompt = ""
                prompt_file = pkg / "prompt.md"
                if prompt_file.exists():
                    prompt = prompt_file.read_text(encoding="utf-8")
                tools = meta.get("tools", [])
                config_schema = meta.get("config_schema", {})
            else:
                claude_md = pkg / "SKILL.md"
                if not claude_md.exists():
                    raise ValueError("缺少 skill.yaml 或 SKILL.md，无法识别 Skill 包格式")
                parsed = _parse_claude_skill_md(claude_md)
                meta = parsed
                prompt = parsed["prompt"]
                tools = parsed["tools"]
                config_schema = parsed["config_schema"]

            name = meta["name"]
            if not name:
                raise ValueError("Skill 名称不能为空")

            existing = await self.db.execute(select(Skill).where(Skill.name == name))
            if existing.scalar_one_or_none():
                raise ValueError(f"Skill '{name}' 已安装")

            skill = Skill(
                name=name, version=meta.get("version", "1.0.0"),
                description=meta.get("description", ""), author=meta.get("author", ""),
                prompt_content=prompt, tools_config=tools,
                config_schema=config_schema,
            )
            self.db.add(skill)
            await self.db.commit()

            # ── Copy to managed skills dir ──
            dest = settings.SKILLS_DIR / name
            if pkg.resolve() != dest.resolve():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(pkg, dest)
            return skill

        finally:
            if tmp_dir is not None:
                shutil.rmtree(tmp_dir, ignore_errors=True)

    async def uninstall(self, skill_id: str):
        skill = await self.db.get(Skill, skill_id)
        if skill:
            dest = settings.SKILLS_DIR / skill.name
            if dest.exists():
                shutil.rmtree(dest)
            await self.db.delete(skill)
            await self.db.commit()

    async def configure(self, skill_id: str, config: dict) -> Skill:
        skill = await self.db.get(Skill, skill_id)
        if not skill:
            raise ValueError("Skill 不存在")
        skill.user_config = config
        await self.db.commit()
        return skill

    async def toggle(self, skill_id: str) -> Skill:
        skill = await self.db.get(Skill, skill_id)
        if not skill:
            raise ValueError("Skill 不存在")
        skill.enabled = not skill.enabled
        await self.db.commit()
        return skill

    async def get_active(self) -> list[Skill]:
        result = await self.db.execute(select(Skill).where(Skill.enabled == True))
        return list(result.scalars().all())
