"""Bundle the skill folder (and the repository licences) into the package.

In a repository checkout they live next to mcp/, so both the sdist and a direct wheel
build copy them from there. A wheel built from the sdist finds them already inside the
package directory, where the sdist put them.
"""

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

BUNDLE = {
    "ux-ui-studio": "skill",
    "LICENSE": "LICENSE",
    "THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md",
}


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version, build_data):
        repo = Path(self.root).parent
        package = Path(self.root) / "src" / "ux_ui_studio_mcp"
        for source, target in BUNDLE.items():
            path = repo / source
            if not path.exists():
                if not (package / target).exists():
                    raise FileNotFoundError(f"Cannot bundle {source}: not found at {path} or {package / target}")
                continue  # building from an sdist that already holds it
            if self.target_name == "wheel":
                build_data["force_include"][str(path)] = f"ux_ui_studio_mcp/{target}"
            else:
                build_data["force_include"][str(path)] = f"src/ux_ui_studio_mcp/{target}"
